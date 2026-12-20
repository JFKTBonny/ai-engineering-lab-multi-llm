"""Provider selection and the OpenAI-compatible adapter, with the SDK faked."""

from types import SimpleNamespace

import pytest

from src import providers

# Saved at import, before conftest's no_real_llm guard replaces it.
make_client = providers.make_client


@pytest.fixture
def clean_env(monkeypatch):
    for name in ("LLM_PROVIDER", "LLM_MODEL", "GROQ_API_KEY", "GEMINI_API_KEY",
                 "ANTHROPIC_API_KEY", "OLLAMA_BASE_URL"):
        monkeypatch.delenv(name, raising=False)


def test_default_provider_is_local_ollama_and_needs_no_key(clean_env):
    assert providers.get_provider().name == "ollama"
    assert providers.missing_key() is None


@pytest.mark.parametrize("name,key", [("groq", "GROQ_API_KEY"), ("gemini", "GEMINI_API_KEY"),
                                      ("anthropic", "ANTHROPIC_API_KEY")])
def test_hosted_providers_report_their_missing_key(clean_env, monkeypatch, name, key):
    monkeypatch.setenv("LLM_PROVIDER", name.upper())   # case-insensitive
    assert providers.missing_key() == key
    monkeypatch.setenv(key, "k")
    assert providers.missing_key() is None


def test_unknown_provider_is_a_clear_error(clean_env, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nope")
    with pytest.raises(providers.ProviderError, match="ollama, groq, gemini, anthropic"):
        providers.get_provider()


def test_model_resolution_order(clean_env, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    assert providers.resolve_model() == providers.PROVIDERS["groq"].default_model
    monkeypatch.setenv("LLM_MODEL", "generic")
    assert providers.resolve_model(None, "PROJECT_MODEL") == "generic"
    monkeypatch.setenv("PROJECT_MODEL", "specific")
    assert providers.resolve_model(None, "PROJECT_MODEL") == "specific"
    assert providers.resolve_model("explicit", "PROJECT_MODEL") == "explicit"


class FakeOpenAI:
    """Stands in for openai.OpenAI; records the constructor and every request."""

    instances = []

    def __init__(self, **kwargs):
        self.init = kwargs
        self.calls = []
        self.finish_reason = "stop"
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        FakeOpenAI.instances.append(self)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        msg = SimpleNamespace(content='{"ok": true}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason=self.finish_reason)])


@pytest.fixture
def fake_openai(monkeypatch):
    import openai
    FakeOpenAI.instances.clear()
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    return FakeOpenAI


def _call(client, **kw):
    return client.messages.create(model="m", max_tokens=100, system="SYS",
                                  messages=[{"role": "user", "content": "hi"}], **kw)


def test_ollama_adapter_speaks_openai_and_returns_the_anthropic_shape(clean_env, fake_openai):
    resp = _call(make_client(), json=True)
    fake = fake_openai.instances[0]
    assert fake.init["base_url"] == "http://localhost:11434/v1"
    call = fake.calls[0]
    assert call["messages"][0] == {"role": "system", "content": "SYS"}
    assert call["response_format"] == {"type": "json_object"}
    assert call["max_tokens"] == 100 and "reasoning_effort" not in call
    assert resp.content[0].type == "text" and resp.content[0].text == '{"ok": true}'
    assert resp.stop_reason == "end_turn"


def test_base_url_can_be_overridden(clean_env, monkeypatch, fake_openai):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://gpu-box:11434/v1")
    make_client()
    assert fake_openai.instances[0].init["base_url"] == "http://gpu-box:11434/v1"


def test_reasoning_providers_get_a_bigger_budget_and_the_key(clean_env, monkeypatch, fake_openai):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    _call(make_client())
    fake = fake_openai.instances[0]
    assert fake.init["api_key"] == "gsk-test" and "groq.com" in fake.init["base_url"]
    assert fake.calls[0]["max_tokens"] == 4096
    assert fake.calls[0]["reasoning_effort"] == "low"
    assert "response_format" not in fake.calls[0]


def test_length_finish_reason_maps_to_max_tokens(clean_env, fake_openai):
    client = make_client()
    fake_openai.instances[0].finish_reason = "length"
    assert _call(client).stop_reason == "max_tokens"
