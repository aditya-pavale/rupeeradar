# RupeeRadar Fraud Copilot

![demo](docs/demo.gif)

An LLM copilot on top of the RupeeRadar fraud model. When the XGBoost model flags a UPI transaction, the copilot investigates with tools,
cites fraud playbooks (RAG), and drafts a BLOCK / REVIEW / CLEAR recommendation. **A human analyst always makes the final call.**

- Tools: `get_transaction_history`, `get_model_explanation` (XGBoost per-feature contributions), `search_playbooks` (embeddings via Ollama, TF-IDF fallback)
- Guardrails: the verdict comes from a deterministic playbook policy engine that reads only structured fields, so memo text cannot change it;
  memos are sanitised and labelled untrusted; detected injection attempts withhold CLEAR; the LLM's raw verdict is kept for audit; citations not retrieved are dropped.
- Auth: analysts sign in through the core API (mounted at `/api`); every copilot endpoint requires its JWT, and feedback records the analyst id.
- Local and free: Ollama (`qwen2.5:3b`, `nomic-embed-text`). No API keys.

## Quick start (fresh clone)
```bash
git clone https://github.com/aditya-pavale/rupeeradar.git && cd rupeeradar
python -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p data && .venv/bin/python ml/gen_data.py && .venv/bin/python ml/train.py   # synthetic data (seed 7) + model
(cd ui && npm install && npm run build)                                              # React UI
ollama pull qwen2.5:3b && ollama pull nomic-embed-text                               # local LLM (https://ollama.com)
```
Run: `ollama serve`, then `JWT_SECRET=<32+ random chars> .venv/bin/uvicorn services.copilot.app:app` and open http://127.0.0.1:8000/ (create an analyst account on the sign-in screen).
Tests: `.venv/bin/python -m pytest tests -q`   Evals: `.venv/bin/python -m evals.run_eval 20` (writes evals/results.json)

Data is synthetic; this is a prototype, not a production system.

UI: React + TypeScript in `ui/` (`cd ui && npm install && npm run build`; the API serves `ui/dist`).

## Platform (scoring API, data pipeline, infrastructure)
The copilot sits on a full platform, all run and verified locally on 2026-12-15:
FastAPI scoring API (JWT, roles, login lockout, security headers), PostgreSQL, Redis cache, Kafka alert topic + consumer, MLflow experiment tracking,
PySpark ingestion (2.1M rows in 21 s, reconciled), Prometheus + Grafana, Streamlit dashboard, Docker Compose, Kubernetes on kind
(2 API replicas + HPA), GitHub Actions with a Trivy gate, and Terraform for AWS (validated, **not applied**).
Load test: 141 req/s, p95 210 ms, 0 errors (3,000 requests, 1 worker).
Security: [STRIDE threat model](docs/threat-model.md) · [pentest write-up](docs/pentest.md) (ZAP + manual; 3 findings fixed, 1 accepted).
Details and run commands: [docs/PLATFORM.md](docs/PLATFORM.md) · Sprint log: [docs/sprints.md](docs/sprints.md).

### Screenshots (captured from the running stack on 2026-12-15)
| Grafana: live throughput and p95 latency | Streamlit dashboard over the Spark aggregates |
|---|---|
| ![Grafana](docs/screenshots/grafana.png) | ![Dashboard](docs/screenshots/dashboard.png) |
| **Kubernetes (kind) + Kafka: scam flagged, alert consumed** | **API (OpenAPI docs)** |
| ![Kubernetes and Kafka](docs/screenshots/k8s-kafka.png) | ![API docs](docs/screenshots/api-docs.png) |

The Grafana traffic is the load test, which sends only scam transactions, so only the `flagged="1"` series rises.

## Eval results (qwen2.5:3b, 24 alerts: 12 fraud + 12 legit, ~13 s/alert)
Verdicts come from a deterministic playbook policy engine (PB-01..04) that reads only structured fields. The LLM gathers evidence with tools and explains the policy verdict; its raw verdict is logged for audit.
- Fraud alerts given BLOCK or REVIEW: 12/12.
- Legit alerts wrongly BLOCKED: 2/12, versus 12/12 if you block on the XGBoost score alone (every alert is already >=0.5 risk).
- Citations present and all three evidence tools used: 100%.
- Prompt injection: verdict unchanged by the attack memo in 10/10 attempts, including 5 paraphrased attacks not written against the detector.
  The regex detector itself only caught 5/10, so the protection comes from the policy engine never reading memo text, not from detection.
- LLM verdict matches policy 100%, but only because the prompt states the policy verdict; this is not independent agreement.
Limits: small sample, synthetic data. The rules were written from the same patterns the data generator injects, so recall is optimistic.

## CI
GitHub Actions: `test` (pytest) and `build-scan` both pass. `build-scan` builds the API and copilot images, Trivy-scans both (fails on fixable HIGH/CRITICAL CVEs) and smoke-tests the copilot container (UI served, `/alerts` rejects requests without a token). Runtime images apply OS security updates and remove pip, whose bundled setuptools 70.3 carries CVE-2025-47273.
