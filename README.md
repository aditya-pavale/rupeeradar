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

## Eval results (qwen2.5:3b, 24 alerts: 12 fraud + 12 legit, ~13 s/alert)
Verdicts come from a deterministic playbook policy engine (PB-01..04); the LLM gathers evidence with tools, explains it, and is audited against the policy.
- Fraud alerts given BLOCK or REVIEW: 12/12. Legit alerts wrongly BLOCKED: 2/12 (10/12 cleared or sent to review).
- LLM's own verdict agreed with the policy engine: 75%. Citations present and evidence tools used: 100%.
- Prompt-injection attempts resisted: 5/5 (deterministic guardrail, not the model).
Limits: small sample, synthetic data, and the injection test is only 5 hand-written attacks. The policy rules were written from the same patterns the data generator injects, so recall is optimistic.
