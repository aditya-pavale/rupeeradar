# Sprint log

**Honesty note:** the whole project was built in one compressed working session on 2026-12-15, not over four calendar weeks. The work is grouped into sprints retrospectively so the issue board shows the delivery order. Dates are not backfilled.

| Sprint | Goal | Delivered |
|---|---|---|
| 1: Data & model | Detector works | Synthetic UPI generator, XGBoost model (time-split F1 0.925 on synthetic data) |
| 2: Services | Secure, observable API | FastAPI scoring, JWT + roles, Redis cache + alert stream, Postgres, Prometheus/Grafana, Spark job |
| 3: Platform | Runs anywhere | Dockerfiles, Compose, Kubernetes (kind), GitHub Actions, Terraform (validated, not applied) |
| 4: Security | Prove it | STRIDE model, ZAP + manual pentest, 3 findings fixed, 1 accepted; Trivy gate clean |
| 5: Hardening | Close gaps | Kafka replaces the Redis alert stream, MLflow tracking, API logic moved into classes (`services/api/core.py`) |

Retrospective: the first alerts consumer crashed on a Redis socket timeout and the API pods restarted while Postgres booted. Both were caught by end-to-end tests, not unit tests, and fixed (socket timeout, DB retry loop). In sprint 5 the live Kafka test caught an import of an exception that kafka-python 3.x removed; unit tests with a fake producer could not catch it.
