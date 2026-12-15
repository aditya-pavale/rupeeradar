# RupeeRadar Fraud Copilot

![demo](docs/demo.gif)

An LLM copilot on top of the RupeeRadar fraud model. When the XGBoost model flags a UPI transaction, the copilot investigates with tools,
cites fraud playbooks (RAG), and drafts a BLOCK / REVIEW / CLEAR recommendation. **A human analyst always makes the final call.**

- Tools: `get_transaction_history`, `get_model_explanation` (XGBoost per-feature contributions), `search_playbooks` (embeddings via Ollama, TF-IDF fallback)
- Guardrails: counterparty text (memo) is sanitised and labelled untrusted; injection attempts are detected and can never produce CLEAR;
  invalid verdicts default to REVIEW; citations not retrieved are dropped.
- Local and free: Ollama (`qwen2.5:3b`, `nomic-embed-text`). No API keys.

Run: `ollama serve` then `JWT_SECRET=x .venv/bin/uvicorn services.copilot.app:app` and open http://127.0.0.1:8000/
Tests: `.venv/bin/python -m pytest tests -q`   Evals: `.venv/bin/python -m evals.run_eval 20` (writes evals/results.json)

Data is synthetic; this is a prototype, not a production system.

UI: React + TypeScript in `ui/` (`cd ui && npm install && npm run build`; the API serves `ui/dist`). Docker/CI files are included but untested locally (no Docker on the dev machine).

## Eval results (qwen2.5:3b, 24 alerts: 12 fraud + 12 legit, ~12 s/alert)
Verdicts come from a deterministic playbook policy engine (PB-01..04). The LLM gathers evidence with tools and explains it for the policy verdict; its own verdict is logged and audited.
- Fraud alerts given BLOCK or REVIEW: 12/12.
- Legit alerts wrongly BLOCKED: 2/12, versus 12/12 if you block on the XGBoost score alone (every alert is already >=0.5 risk).
- Citations present and all three evidence tools used: 100%. Prompt-injection attempts resisted: 5/5 (code guardrail, not the model).
- LLM verdict matches policy 100%, but only because the prompt now states the policy verdict; this is not independent agreement.
Limits: small sample, synthetic data, 5 hand-written injection attacks. The rules were written from the same patterns the data generator injects, so recall is optimistic.

## CI
The `test` job passes on GitHub Actions. The `build-scan` job currently fails: the Trivy image scan reports CRITICAL/HIGH vulnerabilities in the API image (separate from the copilot), and I have not weakened that gate.
