"""Which LLM answers: a local Ollama model (default), Groq, Gemini or Anthropic.

Pick one with environment variables (or a .env file):

    LLM_PROVIDER      ollama | groq | gemini | anthropic   (default: ollama)
    LLM_MODEL         model name; each provider has its own default (below)
    GROQ_API_KEY      needed for groq      (https://console.groq.com/keys)
    GEMINI_API_KEY    needed for gemini    (https://aistudio.google.com/apikey)
    ANTHROPIC_API_KEY needed for anthropic (https://console.anthropic.com)
    OLLAMA_BASE_URL   where Ollama listens (default http://localhost:11434/v1)

Groq, Gemini and Ollama all speak the OpenAI Chat Completions API, so one
`openai` client pointed at a different base_url talks to all three. That
is the whole trick: switching provider is a URL, a key and a model name.

The client returned by make_client() has the small surface the rest of
this project already uses:

    client.messages.create(model=..., max_tokens=..., system=..., messages=[...])
        -> response with .content (text blocks) and .stop_reason

so the pipeline, its validation and its tests do not care which provider
is behind it (the adapter pattern). Pass json=True to ask the provider
for a JSON object; the reply is still validated by our own code.
"""

import os
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Optional


@dataclass(frozen=True)
class Provider:
    name: str
    default_model: str
    key_env: Optional[str]           # None: no API key needed (local Ollama)
    base_url: Optional[str] = None   # None: native Anthropic SDK, not OpenAI-compatible
    # Reasoning models spend output tokens "thinking" before they answer.
    # A small max_tokens would then cut the answer off, so raise the floor.
    min_output_tokens: int = 0
    reasoning_effort: Optional[str] = None


PROVIDERS = {
    "ollama": Provider("ollama", "llama3.2", None, "http://localhost:11434/v1"),
    "groq": Provider("groq", "openai/gpt-oss-120b", "GROQ_API_KEY",
                     "https://api.groq.com/openai/v1",
                     min_output_tokens=4096, reasoning_effort="low"),
    "gemini": Provider("gemini", "gemini-flash-latest", "GEMINI_API_KEY",
                       "https://generativelanguage.googleapis.com/v1beta/openai/",
                       min_output_tokens=4096, reasoning_effort="low"),
    "anthropic": Provider("anthropic", "claude-sonnet-5-5", "ANTHROPIC_API_KEY"),
}
DEFAULT_PROVIDER = "ollama"


class ProviderError(ValueError):
    """LLM_PROVIDER names a provider this project does not know."""


def get_provider(name: Optional[str] = None) -> Provider:
    """Argument, then LLM_PROVIDER, then the default. Read at call time so
    values loaded from .env after import are honoured."""
    key = (name or os.environ.get("LLM_PROVIDER") or DEFAULT_PROVIDER).strip().lower()
    if key not in PROVIDERS:
        raise ProviderError(f"unknown LLM_PROVIDER {key!r}; choose one of: {', '.join(PROVIDERS)}")
    return PROVIDERS[key]


def resolve_model(explicit: Optional[str] = None, *env_names: str,
                  provider: Optional[str] = None) -> str:
    """Explicit argument, then each env var in env_names, then LLM_MODEL,
    then the provider's default model."""
    for value in (explicit, *(os.environ.get(n) for n in env_names), os.environ.get("LLM_MODEL")):
        if value:
            return value
    return get_provider(provider).default_model


def missing_key(provider: Optional[str] = None) -> Optional[str]:
    """Name of the API-key variable the provider needs but is not set, else None."""
    p = get_provider(provider)
    if p.key_env and not os.environ.get(p.key_env):
        return p.key_env
    return None


def base_url(p: Provider) -> Optional[str]:
    """<NAME>_BASE_URL overrides the default, e.g. OLLAMA_BASE_URL=http://gpu-box:11434/v1."""
    return os.environ.get(f"{p.name.upper()}_BASE_URL") or p.base_url


class _OpenAICompatible:
    """Groq, Gemini and Ollama through the OpenAI SDK."""

    def __init__(self, p: Provider, timeout: float):
        from openai import OpenAI   # imported here: only needed for these providers

        self._p = p
        # Ollama ignores the key, but the SDK insists on having one.
        api_key = os.environ.get(p.key_env, "") if p.key_env else "ollama"
        self._client = OpenAI(base_url=base_url(p), api_key=api_key, timeout=timeout)
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, *, model, max_tokens, system, messages, json=False):
        extra = {}
        if self._p.reasoning_effort:
            extra["reasoning_effort"] = self._p.reasoning_effort
        if json:
            extra["response_format"] = {"type": "json_object"}
        resp = self._client.chat.completions.create(
            model=model,
            max_tokens=max(max_tokens, self._p.min_output_tokens),
            # OpenAI style: the system prompt is the first message.
            messages=[{"role": "system", "content": system}, *messages],
            **extra,
        )
        choice = resp.choices[0]
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=choice.message.content or "")],
            # "length" is OpenAI's name for what Anthropic calls "max_tokens".
            stop_reason="max_tokens" if choice.finish_reason == "length" else "end_turn",
        )


class _Anthropic:
    """The native Anthropic SDK already has the shape we use; drop `json`."""

    def __init__(self, timeout: float):
        from anthropic import Anthropic

        self._client = Anthropic(timeout=timeout)   # reads ANTHROPIC_API_KEY
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, *, json=False, **kwargs):
        return self._client.messages.create(**kwargs)


def make_client(provider: Optional[str] = None, timeout: float = 60.0):
    """Build a client for the configured provider."""
    p = get_provider(provider)
    if p.base_url is None:
        return _Anthropic(timeout)
    return _OpenAICompatible(p, timeout)
