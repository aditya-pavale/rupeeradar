# RupeeRadar threat model (STRIDE)

**Assets:** user credentials, JWTs, transaction data (amount, payee flags), fraud scores, the model file, the JWT signing secret.
**Trust boundaries:** Internet/client → API (8000) · API → Postgres · API → Redis · API → Kafka → alerts consumer · Prometheus → `/metrics`.

| STRIDE | Threat | Where | Mitigation | Status |
|---|---|---|---|---|
| **S**poofing | Credential stuffing / password guessing on `/login` | API | 5-failure lockout per user+IP (HTTP 429, 15 min); bcrypt hashes; identical error for unknown user and wrong password | Fixed (finding F1) |
| Spoofing | Forged or replayed JWT | API | HS256 with 256-bit secret from env (app refuses to start without it), 30-min expiry, algorithm pinned on decode | Mitigated |
| **T**ampering | Malformed or hostile input to `/score` | API | Pydantic bounds on every field, category allow-list regex | Mitigated |
| Tampering | Model file swapped | Image / host | Model baked into an immutable image, non-root user (uid 10001) | Mitigated; model signing is future work |
| **R**epudiation | User denies a scored transaction | DB | Every score stored with user id and timestamp in `scored` | Partial: no signed audit log |
| **I**nformation disclosure | Browser sniffing / cross-origin reads of API responses | API | `X-Content-Type-Options`, `Cross-Origin-Resource-Policy`, `X-Frame-Options`, `Cache-Control: no-store` | Fixed (F2, F3) |
| Information disclosure | Secrets in repo or images | Repo, CI | `.env` git-ignored; K8s Secret; compose requires vars (`:?`) | Mitigated |
| Information disclosure | Username enumeration via `/signup` 409 | API | Not fixed: needed for sign-up UX. Rate limiting on signup is future work | **Accepted risk (F4)** |
| Information disclosure | Kafka runs PLAINTEXT with no SASL inside the cluster network | Kafka | Not exposed outside Compose/K8s networks; production needs SASL/TLS and topic ACLs | **Open** |
| Information disclosure | Plain HTTP between client and API | Edge | Not mitigated locally; production needs TLS termination (ALB or Caddy) | **Open** |
| **D**enial of service | Request flood | API | Validated input, K8s HPA (2–5 replicas), resource limits. No per-IP rate limit beyond login | Partial |
| **E**levation of privilege | Normal user calls `/admin/stats` | API | Role claim checked server-side; test `test_user_cannot_reach_admin` | Mitigated |
| Elevation of privilege | Container breakout | K8s | `runAsNonRoot`, drop all capabilities, no privilege escalation | Mitigated |
