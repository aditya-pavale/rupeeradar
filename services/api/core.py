"""Domain classes for the scoring API: model, login throttle, recent-window cache, alert publisher."""
import json
import time

import joblib
import pandas as pd

from ml.train import prep


class FraudScorer:
    """Wraps the trained XGBoost model behind a single score() call."""

    def __init__(self, model_path: str, threshold: float):
        self.model = joblib.load(model_path)
        self.threshold = threshold

    def score(self, features: dict) -> tuple[float, bool]:
        risk = float(self.model.predict_proba(prep(pd.DataFrame([features])))[:, 1][0])
        return risk, risk >= self.threshold


class LoginThrottle:
    """Locks a user+IP key after max_fails failed logins. Uses Redis when available, else process memory."""

    def __init__(self, redis_client=None, max_fails: int = 5, lock_seconds: int = 900):
        self.r, self.max_fails, self.lock_seconds = redis_client, max_fails, lock_seconds
        self._mem: dict[str, tuple[int, float]] = {}

    def _count(self, key: str) -> int:
        if self.r:
            return int(self.r.get(f"fail:{key}") or 0)
        n, until = self._mem.get(key, (0, 0))
        return n if until > time.time() else 0

    def locked(self, key: str) -> bool:
        return self._count(key) >= self.max_fails

    def register_failure(self, key: str) -> None:
        if self.r:
            self.r.incr(f"fail:{key}"); self.r.expire(f"fail:{key}", self.lock_seconds)
        else:
            self._mem[key] = (self._count(key) + 1, time.time() + self.lock_seconds)


class RecentCache:
    """Last 50 scored transactions per user in Redis (1 h TTL). No-op without Redis."""

    def __init__(self, redis_client=None, size: int = 50, ttl: int = 3600):
        self.r, self.size, self.ttl = redis_client, size, ttl

    def push(self, user: str, item: dict) -> None:
        if self.r:
            key = f"recent:{user}"
            self.r.lpush(key, json.dumps(item)); self.r.ltrim(key, 0, self.size - 1); self.r.expire(key, self.ttl)

    def get(self, user: str, n: int = 20) -> list[dict]:
        return [json.loads(x) for x in self.r.lrange(f"recent:{user}", 0, n - 1)] if self.r else []


class AlertPublisher:
    """Publishes flagged transactions to the Kafka 'alerts' topic. Disabled when no bootstrap server is set."""

    TOPIC = "alerts"

    def __init__(self, bootstrap: str | None):
        self.bootstrap = bootstrap
        self.producer = None  # created on first use so the API can start before Kafka is ready

    def publish(self, event: dict) -> None:
        if not self.bootstrap and self.producer is None:
            return
        if self.producer is None:
            from kafka import KafkaProducer
            self.producer = KafkaProducer(bootstrap_servers=self.bootstrap, acks=1,
                                          value_serializer=lambda v: json.dumps(v).encode())
        self.producer.send(self.TOPIC, event)
