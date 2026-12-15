# RupeeRadar Fraud Copilot

![demo](docs/demo.gif)

An LLM copilot on top of the RupeeRadar fraud model. When the XGBoost model flags a UPI transaction, the copilot investigates with tools,
cites fraud playbooks (RAG), and drafts a BLOCK / REVIEW / CLEAR recommendation. **A human analyst always makes the final call.**

- Tools: `get_transaction_history`, `get_model_explanation` (XGBoost per-feature contributions), `search_playbooks` (embeddings via Ollama, TF-IDF fallback)
- Guardrails: the verdict comes from a deterministic playbook policy engine that reads only structured fields, so memo text cannot change it;
  memos are sanitised and labelled untrusted; detected injection attempts withhold CLEAR; the LLM's raw verdict is kept for audit; citations not retrieved are dropped.
- Auth: analysts sign in through the core API (mounted at `/api`); every copilot endpoint requires its JWT, and feedback records the analyst id.
- Local and free: Ollama (`qwen2.5:3b`, `nomic-embed-text`). No API keys.

Run: `ollama serve`, then `JWT_SECRET=<32+ random chars> .venv/bin/uvicorn services.copilot.app:app` and open http://127.0.0.1:8000/ (create an analyst account on the sign-in screen).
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
