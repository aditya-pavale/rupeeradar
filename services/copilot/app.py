"""Copilot API + analyst UI. Run: JWT_SECRET=... uvicorn services.copilot.app:app
Analysts sign in through the core RupeeRadar API (mounted at /api); every copilot endpoint needs its JWT."""
import json, os, pathlib, time
from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .agent import Copilot
from .data import Store
from .retrieval import Retriever
from . import llm
from services.api.main import app as core_api, current

app = FastAPI(title="RupeeRadar Fraud Copilot")
FEEDBACK = pathlib.Path(os.environ.get("FEEDBACK_LOG", "copilot_feedback.jsonl"))
_c = {}


def copilot() -> Copilot:
    if "c" not in _c:
        store = Store()
        try: ret = Retriever(embed=llm.embed)
        except Exception: ret = Retriever()
        _c["c"] = Copilot(store, ret)
    return _c["c"]


class Feedback(BaseModel):
    alert_id: int
    copilot_verdict: str = Field(pattern="^(BLOCK|REVIEW|CLEAR)$")
    analyst_verdict: str = Field(pattern="^(BLOCK|REVIEW|CLEAR)$")
    note: str = Field(default="", max_length=500)


@app.get("/alerts")
def alerts(_: dict = Depends(current)): return copilot().store.alert_list()


@app.post("/investigate/{alert_id}")
def investigate(alert_id: int, _: dict = Depends(current)):
    if alert_id not in copilot().store.alerts.index: raise HTTPException(404, "unknown alert")
    return copilot().investigate(alert_id)


@app.post("/feedback", status_code=201)
def feedback(f: Feedback, c: dict = Depends(current)):
    if f.alert_id not in copilot().store.alerts.index: raise HTTPException(404, "unknown alert")
    with FEEDBACK.open("a") as fh: fh.write(json.dumps({**f.model_dump(), "analyst": c["sub"], "at": time.time()}) + "\n")
    return {"ok": True}


app.mount("/api", core_api)  # /api/signup, /api/login
DIST = pathlib.Path(__file__).resolve().parents[2] / "ui" / "dist"
if DIST.exists():  # React build: cd ui && npm run build
    app.mount("/", StaticFiles(directory=DIST, html=True), name="ui")
