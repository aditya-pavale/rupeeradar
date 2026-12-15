import os, tempfile
os.environ.update(JWT_SECRET="test-secret-test-secret-test-secret!", DATABASE_URL="sqlite:///" + tempfile.mkdtemp() + "/t.db", MODEL_PATH="ml/model.joblib")
from fastapi.testclient import TestClient
from services.api.main import app, engine, User, token_for
from sqlalchemy.orm import Session

c = TestClient(app)
SCAM = dict(amount=9500, category="transfer", hour=3, new_payee=1, collect_request=1, txn_last_hour=8, amount_vs_user_median=14)
NORMAL = dict(amount=220, category="food", hour=13, new_payee=0, collect_request=0, txn_last_hour=0, amount_vs_user_median=0.9)


def auth(name="alice"):
    c.post("/signup", json={"username": name, "password": "correct-horse-1"})
    t = c.post("/login", data={"username": name, "password": "correct-horse-1"}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}


def test_requires_token():
    assert c.post("/score", json=SCAM).status_code in (401, 403)

def test_flags_scam_not_normal():
    h = auth()
    assert c.post("/score", json=SCAM, headers=h).json()["flagged"] is True
    assert c.post("/score", json=NORMAL, headers=h).json()["flagged"] is False

def test_bad_login_and_validation():
    assert c.post("/login", data={"username": "nobody", "password": "x"}).status_code == 401
    assert c.post("/score", json={**NORMAL, "amount": -5}, headers=auth()).status_code == 422

def test_user_cannot_reach_admin():
    assert c.get("/admin/stats", headers=auth("bob")).status_code == 403

def test_admin_can():
    with Session(engine) as db:
        u = User(username="root", pw_hash="x", role="admin"); db.add(u); db.commit(); tok = token_for(u)
    assert c.get("/admin/stats", headers={"Authorization": f"Bearer {tok}"}).status_code == 200


def test_login_lockout_and_headers():
    c.post("/signup", json={"username": "carol", "password": "correct-horse-1"})
    codes = [c.post("/login", data={"username": "carol", "password": f"bad{i}"}).status_code for i in range(7)]
    assert codes[:5] == [401] * 5 and codes[5:] == [429, 429]
    r = c.get("/healthz")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cross-origin-resource-policy"] == "same-origin"


def test_flagged_txn_is_published_to_kafka():
    from services.api import main
    sent = []
    class FakeProducer:
        def send(self, topic, value): sent.append((topic, value))
    main.alerts.producer = FakeProducer()
    try:
        h = auth("dave")
        c.post("/score", json=SCAM, headers=h); c.post("/score", json=NORMAL, headers=h)
    finally:
        main.alerts.producer = None
    assert len(sent) == 1 and sent[0][0] == "alerts" and sent[0][1]["risk"] > 0.5


def test_scorer_and_throttle_units():
    from services.api.core import FraudScorer, LoginThrottle
    s = FraudScorer("ml/model.joblib", 0.5)
    assert s.score(SCAM)[1] is True and s.score(NORMAL)[1] is False
    t = LoginThrottle(max_fails=2)
    t.register_failure("k"); assert not t.locked("k"); t.register_failure("k"); assert t.locked("k")
