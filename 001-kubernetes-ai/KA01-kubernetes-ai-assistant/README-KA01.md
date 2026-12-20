# KA01 — Kubernetes AI Assistant

Give an LLM controlled, read-only access to `kubectl` output and let it
correlate pod status, events and logs into ranked troubleshooting
hypotheses — evidence and interpretation kept clearly separate.

<a href="https://techworldwithsahana.substack.com/p/llm-kubernetes-debugger-crashloopbackoff">
  <img src="https://img.shields.io/badge/📖%20READ%20THE%20ARTICLE-KA01-F5EEDC?style=for-the-badge&labelColor=12372A" />
</a>

Understand the concepts behind this build: *Your Pod Keeps Crashing. What If an LLM Could Read the Logs Before You Do?*

![KA01 architecture](../images/KA01-architecture.png)

## What this is

A CLI tool. You give it a pod, it gives you a structured investigation.

```
$ python -m src.cli investigate checkout-api-7d9f8b6c5-xk2mz -n payments
```

- **Input:** pod name + namespace
- **Processing (deterministic):** three read-only Kubernetes API calls,
  field extraction, log truncation, secret redaction
- **AI (one call):** ranked hypotheses with cited evidence, returned as
  validated JSON
- **Output:** a report that visually separates observed facts from
  model interpretation

No agent. No tool calling. No RAG. No writes to the cluster.

## Project layout

```
KA01-kubernetes-ai-assistant/
├── src/
│   ├── collector.py    # Kubernetes API calls (read-only)
│   ├── context.py      # field extraction, redaction, truncation
│   ├── redactor.py     # regex secret/PII redaction (logs + events)
│   ├── analyzer.py     # LLM call, schema validation
│   ├── grounding.py    # evidence-citation check (anti-hallucination)
│   └── cli.py           # entry point
├── tests/               # pytest, no cluster or API key needed
├── examples/            # saved evidence bundles for offline testing
│   ├── oomkilled.json
│   ├── imagepullbackoff.json
│   └── probe-failure.json
├── requirements.txt
└── .env.example
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # add -r requirements-dev.txt to run tests
cp .env.example .env   # pick LLM_PROVIDER (default: local Ollama)
```

Requires a valid kubeconfig context pointing at the cluster you want to
investigate (`kubectl config current-context` to check).

## Choosing an LLM provider

The model call goes through `src/providers.py`. Pick the provider with
`LLM_PROVIDER` in `.env` (or the environment):

| `LLM_PROVIDER` | Key | Default model | Notes |
| -------------- | --- | ------------- | ----- |
| `ollama` (default) | none | `llama3.2` | runs on your machine, free, nothing leaves it |
| `groq` | `GROQ_API_KEY` | `openai/gpt-oss-120b` | hosted, very fast, free tier |
| `gemini` | `GEMINI_API_KEY` | `gemini-flash-latest` | hosted, free tier |
| `anthropic` | `ANTHROPIC_API_KEY` | `claude-sonnet-5-5` | hosted |

```
# Local, no key: install Ollama from https://ollama.com, then
ollama pull llama3.2            # once; `ollama serve` if it is not already running

# Or a hosted provider
echo 'LLM_PROVIDER=groq'        >> .env
echo 'GROQ_API_KEY=gsk_...'     >> .env
```

`LLM_MODEL` overrides the default model (for example `LLM_MODEL=qwen2.5:7b`
for Ollama). `OLLAMA_BASE_URL` points at an Ollama on another host.

Groq, Gemini and Ollama all accept the OpenAI Chat Completions API, so one
`openai` client with a different `base_url` talks to all three. The rest
of the code never knows which provider answered: the validation and
grounding checks treat every model the same way. Small local models get
the JSON wrong more often than hosted ones. When they do, the reply is
rejected and you get the fallback, never a half-parsed answer.

Why these defaults (checked December 2026; providers retire models often,
so check the lists below if a default model stops working):

- Groq retired `llama-3.3-70b-versatile` on 16 August 2026 and recommends
  `openai/gpt-oss-120b` instead.
- Gemini's numbered model names change often; `gemini-flash-latest` follows
  the current Flash model. Gemini accepts OpenAI-style requests at
  `https://generativelanguage.googleapis.com/v1beta/openai/`.

Sources:
- [Groq: model deprecations](https://console.groq.com/docs/deprecations)
- [Groq: supported models](https://console.groq.com/docs/models)
- [Gemini API: OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai)

## Usage

```bash
python -m src.cli investigate <pod-name> -n <namespace>

# also save the evidence bundle to disk
python -m src.cli investigate <pod-name> -n <namespace> --save-evidence ./evidence.json

# inside the cluster (uses in-cluster ServiceAccount instead of local kubeconfig)
python -m src.cli investigate <pod-name> -n <namespace> --in-cluster
```

## Testing without a live cluster

The `examples/` folder contains saved evidence bundles from three real
failure modes (OOMKilled, ImagePullBackOff, failed liveness probe).
Use these to iterate on the prompt in `analyzer.py` without needing a
cluster or burning API calls against live data:

```python
import json
from src.analyzer import call_llm, verify_evidence_grounding

evidence = json.load(open("examples/oomkilled.json"))
analysis = call_llm(evidence)
analysis = verify_evidence_grounding(analysis, evidence)
print(analysis.summary)
```

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests build real `kubernetes` client objects and fake the model, so
they need neither a cluster nor an API key.

## Required RBAC (in-cluster deployment)

This tool should never run with more access than it needs:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: k8s-assist-reader
rules:
  - apiGroups: [""]
    resources: ["pods", "events"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["pods/log"]
    verbs: ["get"]
```

No `create`, `update`, `patch` or `delete` — by construction, not by
prompt instruction.

## Known limitations

- Single-pod, single-container scope. For multi-container pods the tool
  picks the container that has crashed / is waiting / restarted most
  (so a crash-looping sidecar is found), but it does not correlate
  across containers. Doesn't (yet) look at Deployment/ReplicaSet
  history or sibling pods.
- No caching — repeated investigations of the same pod re-call the
  model. See "How This Could Evolve" in the newsletter for the
  production-hardening path.
- Redaction is regex-based (`redactor.py`): passwords/tokens/secrets in
  `key=value` and JSON form, bearer tokens, JWTs, URL credentials, AWS
  keys, private keys, emails. It is a safety net, not a guarantee —
  extend the patterns for your own naming conventions and review the
  evidence (`--save-evidence`) before pointing this at anything real.
- The grounding check is a heuristic: it catches invented log lines and
  values, not wrong reasoning from real evidence. Unverified citations
  are flagged in the report, never silently dropped.
- The model is chosen by `LLM_PROVIDER` (default: local Ollama `llama3.2`);
  override it with `LLM_MODEL`. See "Choosing an LLM provider" above.

---

## ⭐ Support

If you found this repository useful:

<a href="https://github.com/JFKTBonny/ai-engineering-lab-multi-llm">
  <img src="https://img.shields.io/github/stars/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&logoColor=white&label=STAR%20THIS%20REPO" />
</a>
<a href="https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/fork">
  <img src="https://img.shields.io/github/forks/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&label=FORK" />
</a>

---
