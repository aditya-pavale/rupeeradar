import json, os, time
from datetime import datetime, timedelta, timezone

import jwt
import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordRequestForm
from passlib.hash import bcrypt
from prometheus_client import Counter, Histogram, make_asgi_app
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ml.train import prep  # noqa: E402

SECRET = os.environ.get("JWT_SECRET")
if not SECRET:
    raise RuntimeError("JWT_SECRET must be set")
ALGO, TTL_MIN = "HS256", 30
THRESHOLD = float(os.environ.get("FRAUD_THRESHOLD", "0.5"))
MODEL = joblib.load(os.environ.get("MODEL_PATH", "ml/model.joblib"))
engine = create_engine(os.environ.get("DATABASE_URL", "sqlite:///rupeeradar.db"))

try:
    import redis
    R = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True) if os.environ.get("REDIS_URL") else None
except ImportError:
    R = None


class Base(DeclarativeBase): pass


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, index=True)
    pw_hash = Column(String)
    role = Column(String, default="user")  # user | admin


class Scored(Base):
    __tablename__ = "scored"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    amount = Column(Float)
    risk = Column(Float)
    flagged = Column(Integer)
    at = Column(DateTime(timezone=True))


for _attempt in range(30):  # wait for the database on cold start instead of crashing
    try:
        Base.metadata.create_all(engine); break
    except Exception:
        if _attempt == 29: raise
        time.sleep(2)

SCORES = Counter("rr_scored_total", "Transactions scored", ["flagged"])
LATENCY = Histogram("rr_score_seconds", "Scoring latency")
app = FastAPI(title="RupeeRadar API")
app.mount("/metrics", make_asgi_app())
bearer = HTTPBearer()

MAX_FAILS, LOCK_SECONDS = 5, 900
_fails: dict[str, tuple[int, float]] = {}  # fallback when Redis is not configured


def _fail_count(key: str) -> int:
    if R:
        return int(R.get(f"fail:{key}") or 0)
    n, until = _fails.get(key, (0, 0))
    return n if until > time.time() else 0


def _register_fail(key: str):
    if R:
        R.incr(f"fail:{key}"); R.expire(f"fail:{key}", LOCK_SECONDS)
    else:
        _fails[key] = (_fail_count(key) + 1, time.time() + LOCK_SECONDS)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.update({
        "X-Content-Type-Options": "nosniff",
        "Cross-Origin-Resource-Policy": "same-origin",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
        "Cache-Control": "no-store",
    })
    return resp


class Txn(BaseModel):
    amount: float = Field(gt=0, lt=1e7)
    category: str = Field(pattern="^(food|transport|groceries|bills|shopping|subscriptions|transfer|other)$")
    hour: int = Field(ge=0, le=23)
    new_payee: int = Field(ge=0, le=1)
    collect_request: int = Field(ge=0, le=1)
    txn_last_hour: int = Field(ge=0, le=500)
    amount_vs_user_median: float = Field(gt=0, lt=1e5)


class Signup(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern="^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=72)


def token_for(u: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=TTL_MIN)
    return jwt.encode({"sub": str(u.id), "role": u.role, "exp": exp}, SECRET, ALGO)


def current(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    try:
        return jwt.decode(cred.credentials, SECRET, algorithms=[ALGO])
    except jwt.PyJWTError:
        raise HTTPException(401, "invalid or expired token")


def admin(c: dict = Depends(current)) -> dict:
    if c["role"] != "admin":
        raise HTTPException(403, "admin only")
    return c


@app.post("/signup", status_code=201)
def signup(s: Signup):
    with Session(engine) as db:
        if db.scalar(select(User).where(User.username == s.username)):
            raise HTTPException(409, "username taken")
        db.add(User(username=s.username, pw_hash=bcrypt.hash(s.password), role="user")); db.commit()
    return {"ok": True}


@app.post("/login")
def login(request: Request, f: OAuth2PasswordRequestForm = Depends()):
    key = f"{f.username}:{request.client.host if request.client else '?'}"
    if _fail_count(key) >= MAX_FAILS:
        raise HTTPException(429, "too many failed attempts, try again later")
    with Session(engine) as db:
        u = db.scalar(select(User).where(User.username == f.username))
        if not u or not bcrypt.verify(f.password, u.pw_hash):
            _register_fail(key)
            raise HTTPException(401, "bad credentials")  # same message for both cases
        return {"access_token": token_for(u), "token_type": "bearer"}


@app.post("/score")
def score(t: Txn, c: dict = Depends(current)):
    t0 = time.perf_counter()
    risk = float(MODEL.predict_proba(prep(pd.DataFrame([t.model_dump()])))[:, 1][0])
    flagged = int(risk >= THRESHOLD)
    with Session(engine) as db:
        db.add(Scored(user_id=int(c["sub"]), amount=t.amount, risk=risk, flagged=flagged, at=datetime.now(timezone.utc))); db.commit()
    if R:
        key = f"recent:{c['sub']}"
        R.lpush(key, json.dumps({"amount": t.amount, "risk": round(risk, 4), "flagged": flagged})); R.ltrim(key, 0, 49); R.expire(key, 3600)
        if flagged:
            R.xadd("alerts", {"user": c["sub"], "amount": t.amount, "risk": round(risk, 4)}, maxlen=10000)
    SCORES.labels(str(flagged)).inc(); LATENCY.observe(time.perf_counter() - t0)
    return {"risk": round(risk, 4), "flagged": bool(flagged)}


@app.get("/recent")
def recent(c: dict = Depends(current)):
    if R and (rows := R.lrange(f"recent:{c['sub']}", 0, 19)):
        return {"source": "cache", "items": [json.loads(r) for r in rows]}
    with Session(engine) as db:
        rows = db.scalars(select(Scored).where(Scored.user_id == int(c["sub"])).order_by(Scored.id.desc()).limit(20)).all()
    return {"source": "db", "items": [{"amount": r.amount, "risk": round(r.risk, 4), "flagged": r.flagged} for r in rows]}


@app.get("/admin/stats")
def stats(_: dict = Depends(admin)):
    with Session(engine) as db:
        rows = db.scalars(select(Scored)).all()
    return {"total": len(rows), "flagged": sum(r.flagged for r in rows)}


@app.get("/healthz")
def health(): return {"ok": True}
