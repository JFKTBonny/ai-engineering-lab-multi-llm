# AI Engineering Lab

Hands-on, practical builds pairing real engineering problems with small,
focused AI-powered solutions — one problem, one small system, no forced
agents or RAG unless they genuinely earn their place.

Each folder below corresponds to a newsletter article. Code is meant to
be read alongside the article, not instead of it.

Based on [saghosh8/ai-engineering-lab](https://github.com/saghosh8/ai-engineering-lab)
by the author of the TechWorld with Sahana newsletter, extended here to run
on Ollama, Groq, Gemini or Anthropic (see [LLM providers](#llm-providers)).

[![Subscribe to TechWorld with Sahana Newsletter](https://img.shields.io/badge/Subscribe%20to%20TechWorld%20with%20Sahana%20Newsletter-1D4ED8?style=for-the-badge&labelColor=F5EEDC&color=1D4ED8)](https://techworldwithsahana.substack.com/)

## Index

| #    | Section         | Project                        | Article                                                                                                                                                                                                  | Code                                                                                                                                                  |
| ---- | --------------- | ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| KA01 | Kubernetes + AI | Kubernetes AI Assistant         | [![Read](https://img.shields.io/badge/%F0%9F%93%96%20READ-F5EEDC?style=for-the-badge&labelColor=12372A)](https://techworldwithsahana.substack.com/p/llm-kubernetes-debugger-crashloopbackoff) | [`001-kubernetes-ai/KA01-kubernetes-ai-assistant`](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/tree/main/001-kubernetes-ai/KA01-kubernetes-ai-assistant) |
| KA02 | Kubernetes + AI | Pod CrashLoop Troubleshooter    | [![Read](https://img.shields.io/badge/%F0%9F%93%96%20READ-F5EEDC?style=for-the-badge&labelColor=12372A)](https://techworldwithsahana.substack.com/p/kubernetes-ai-troubleshooter-crashloopbackoff) | [`001-kubernetes-ai/KA02-pod-crashloop-troubleshooter`](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/tree/main/001-kubernetes-ai/KA02-pod-crashloop-troubleshooter) |
| CA01 | CI/CD + AI | GitHub Actions AI Triage Bot | [![Read](https://img.shields.io/badge/%F0%9F%93%96%20READ-F5EEDC?style=for-the-badge&labelColor=12372A)](https://techworldwithsahana.substack.com/archive) | [`002-cicd-ai/CA01-github-actions-triage-bot`](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/tree/main/002-cicd-ai/CA01-github-actions-triage-bot) |
| CA02 | CI/CD + AI | AI CI/CD Failure Analyzer | [![Read](https://img.shields.io/badge/%F0%9F%93%96%20READ-F5EEDC?style=for-the-badge&labelColor=12372A)](https://techworldwithsahana.substack.com/p/build-ai-cicd-log-analyzer) | [`002-cicd-ai/CA02-ci-failure-analyzer`](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/tree/main/002-cicd-ai/CA02-ci-failure-analyzer) |

> **Note on CA01:** the CA01 article link points to the newsletter
> archive. The link this repo used before went to an unrelated post, and
> the triage-bot article (*Build an AI-Powered GitHub Actions Triage Bot:
> From Raw Logs to Root Cause*) was not found on the archive page.
>
> Sources:
> - [Newsletter archive](https://techworldwithsahana.substack.com/archive)
> - [Circuit Breaker vs. Rate Limiter (the previous, wrong link)](https://techworldwithsahana.substack.com/p/circuit-breaker-pattern-vs-rate-limiter)

More sections and projects are added as new articles are published.

## LLM providers

Every project runs on the LLM you choose, set by `LLM_PROVIDER` in its
`.env`: a local **Ollama** model (the default: free, no key, nothing
leaves your machine), **Groq**, **Gemini** or **Anthropic**. Each project's
README has a *Choosing an LLM provider* section, and `src/providers.py`
shows how one OpenAI-compatible client covers Groq, Gemini and Ollama.

## ⭐ Support

If you found this repository useful:

[![Stars](https://img.shields.io/github/stars/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&label=STAR%20THIS%20REPO)](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm)
[![Forks](https://img.shields.io/github/forks/JFKTBonny/ai-engineering-lab-multi-llm?style=for-the-badge&logo=github&label=FORK)](https://github.com/JFKTBonny/ai-engineering-lab-multi-llm/fork)
