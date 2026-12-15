# RupeeRadar: secure UPI fraud-detection platform

```mermaid
flowchart LR
  C[Client] -->|JWT| API[FastAPI scoring API<br/>XGBoost]
  API --> PG[(PostgreSQL)]
  API --> RD[(Redis<br/>recent window + login throttle)]
  API -->|flagged txns| KF[[Kafka topic: alerts]] --> AL[Alerts consumer]
  API -->|/metrics| PR[Prometheus] --> GR[Grafana]
  SP[PySpark job] --> AG[(Parquet aggregates)] --> DB[Streamlit dashboard]
  TR[Training script] -->|params, metrics, model| ML[(MLflow tracking)]
```

**All model metrics use synthetic data with injected scam patterns. They are not real-world performance.**

| Measured | Result |
|---|---|
| Detector (time-based split, 40,000 test rows) | ROC-AUC 0.9998 · precision 0.88 · recall 0.98 · F1 0.925 |
| PySpark ingest + aggregate, 2.1M rows, local[*] on a 12-core laptop | 21 s wall clock; output reconciles (2,100,000 txns, 2,000 users) |
| API load test (3,000 `/score` calls, concurrency 20, 1 uvicorn worker, Compose) | 141 req/s · p50 144 ms · p95 210 ms · p99 250 ms · 0 errors |
| Tests | 8 API tests (auth, RBAC, validation, lockout, headers, Kafka publish, domain classes) |
| Messaging | Kafka (KRaft, single broker): flagged txn → `alerts` topic → consumer, verified in Compose and on Kubernetes (lag 0) |
| Experiment tracking | MLflow: every training run logs hyperparameters, metrics and the model file (`mlflow ui --backend-store-uri sqlite:///mlflow.db`) |
| Pentest | ZAP: 118 passes, 2 warnings, both fixed; 1 manual finding fixed; 1 accepted (see `docs/pentest.md`) |
| Container scan | Trivy: no fixable HIGH/CRITICAL CVEs in the API image (OS upgrades applied, pip removed from runtime) |

## Run it
```
cp .env.example .env   # set DB_PASSWORD, JWT_SECRET, GRAFANA_PASSWORD
python ml/gen_data.py && python ml/train.py
docker compose up -d --build      # API :8000, Prometheus :9090, Grafana :3000, dashboard :8501
kind create cluster --name rr --config k8s/kind.yaml && kubectl apply -f k8s/app.yaml   # create secret rr-secrets first
cd infra && terraform init && terraform plan   # AWS: not applied
```
Not done: AWS deployment, TLS, Burp Suite testing, model signing. See `docs/threat-model.md`.
