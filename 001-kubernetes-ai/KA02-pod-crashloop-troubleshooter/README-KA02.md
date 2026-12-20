# KA02 — Pod CrashLoop Troubleshooter

Give an LLM read-only access to pod status, events and logs and let it
correlate the structured signals with the free-text log evidence into a
single, confidence-rated root-cause hypothesis — evidence and
interpretation kept clearly separate.

[![Substack](https://img.shields.io/badge/%F0%9F%93%96%20READ%20THE%20ARTICLE-KA02-F5EEDC?style=for-the-badge&labelColor=12372A)](https://techworldwithsahana.substack.com/p/kubernetes-ai-troubleshooter-crashloopbackoff)

Understand the concepts behind this build: *Your Pod Just Crashed for the Fifth Time — Here's How to Get an AI to Explain Why.*

![KA02 architecture](../images/KA02-architecture.png)

## What this is

A CLI tool. You give it a pod, it gives you a structured diagnosis.

```
$ python -m src.cli --namespace payments --pod payment-worker-7d9f8c-xk2p1
```

- **Input:** pod name + namespace
- **Processing (deterministic):** three read-only Kubernetes API calls
  (pod, events, logs), field extraction (exit code, restart count,
  reason, resource limits), log redaction
- **AI (one call):** a single hypothesis with cited evidence and a
  confidence level, returned as validated JSON
- **Output:** a report that visually separates observed facts from
  model interpretation

No agent. No tool calling. No RAG. No writes to the cluster.

## Project layout

```
KA02-pod-crashloop-troubleshooter/
├── src/
│   ├── k8s_client.py     # Kubernetes API calls (read-only)
│   ├── extractor.py      # deterministic fact extraction
│   ├── redactor.py       # secret/PII redaction
│   ├── grounding.py      # evidence-citation check (anti-hallucination)
│   ├── llm_client.py     # LLM call, prompt, schema hint
│   ├── models.py         # Pydantic schema for the diagnosis
│   ├── troubleshooter.py # pipeline orchestration
│   └── cli.py            # entry point
├── tests/                 # pytest, no cluster or API key needed
├── examples/              # sample evidence for offline testing
│   ├── sample_facts.json
│   ├── sample_logs.txt
│   └── demo.py
├── requirements.txt
└── .env.example
```

## Setup

```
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

```
python -m src.cli --namespace <namespace> --pod <pod-name>

# control how many log lines are pulled
python -m src.cli --namespace <namespace> --pod <pod-name> --tail-lines 200

# point at a specific kubeconfig
python -m src.cli --namespace <namespace> --pod <pod-name> --kubeconfig ./my-kubeconfig
```

## Testing without a live cluster

The `examples/` folder contains a saved evidence bundle (facts + logs)
from a real failure mode (database connection timeout). Use it to
iterate on the prompt in `llm_client.py` without needing a cluster:

```
python examples/demo.py
```

This still makes a real model call: it skips the Kubernetes
dependency, not the LLM one. Ollama must be running, or `LLM_PROVIDER`
and its key must be set.

## Running the tests

```
pip install -r requirements-dev.txt
pytest
```

The tests build real `kubernetes` client objects and fake the model, so
they need neither a cluster nor an API key.

## Required RBAC (real cluster usage)

This tool should never run with more access than it needs:

```
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-troubleshooter-reader
  namespace: payments
rules:
  - apiGroups: [""]
    resources: ["pods", "events"]
    verbs: ["get", "list"]
  - apiGroups: [""]
    resources: ["pods/log"]
    verbs: ["get"]
```

No `create`, `update`, `patch` or `delete` — by construction, not by
prompt instruction.

## Known limitations

- Single-pod, single-container scope. For multi-container pods the tool
  picks the container that has crashed / is waiting / restarted most
  (so a crash-looping sidecar is found). Doesn't look at
  Deployment/ReplicaSet history or sibling pods in the same failure.
- Single LLM call, no retries with alternate prompts, no multi-step
  investigation.
- Logs come from the previous (crashed) container run when one exists;
  otherwise the current run's. Which one is recorded in the facts as
  `logs_source` so the model knows what it is reading.
- Redaction is regex-based (`redactor.py`): passwords/tokens/secrets in
  `key=value` and JSON form, bearer tokens, JWTs, URL credentials, AWS
  keys, private keys, emails. It is a safety net, not a guarantee —
  extend the patterns for your own naming conventions before pointing
  this at anything real.
- Cited evidence is checked against the input (`grounding.py`);
  anything that can't be found is listed as possible hallucination. It
  is a heuristic: it catches invented lines, not faulty reasoning.
- The model is chosen by `LLM_PROVIDER` (default: local Ollama `llama3.2`);
  override it with `LLM_MODEL`. See "Choosing an LLM provider" above.
- No auto-remediation of any kind — output is advisory only, by design.

---

## ⭐ Support

If you found this repository useful:

[![Stars](https://img.shields.io/github/stars/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&label=STAR%20THIS%20REPO)](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm)
[![Forks](https://img.shields.io/github/forks/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&label=FORK)](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/fork)
