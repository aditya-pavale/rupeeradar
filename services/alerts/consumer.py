"""Alerts service: consumes the Redis 'alerts' stream and logs/stores high-risk transactions."""
import os, time
import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379"), decode_responses=True, socket_timeout=30)
last = "$"
print("alerts consumer started", flush=True)
while True:
    for _, msgs in r.xread({"alerts": last}, block=5000, count=50) or []:
        for mid, f in msgs:
            last = mid
            print(f"ALERT user={f['user']} amount={f['amount']} risk={f['risk']}", flush=True)
            r.incr("alerts:count")
