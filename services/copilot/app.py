"""Copilot API + analyst UI. Run: uvicorn services.copilot.app:app"""
import json, os, pathlib, time
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .agent import Copilot
from .data import Store
from .retrieval import Retriever
from . import llm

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
def alerts(): return copilot().store.alert_list()


@app.post("/investigate/{alert_id}")
def investigate(alert_id: int):
    if alert_id not in copilot().store.alerts.index: raise HTTPException(404, "unknown alert")
    return copilot().investigate(alert_id)


@app.post("/feedback", status_code=201)
def feedback(f: Feedback):
    with FEEDBACK.open("a") as fh: fh.write(json.dumps({**f.model_dump(), "at": time.time()}) + "\n")
    return {"ok": True}


DIST = pathlib.Path(__file__).resolve().parents[2] / "ui" / "dist"
if DIST.exists():  # React build (cd ui && npm run build); falls back to the plain-HTML page
    app.mount("/", StaticFiles(directory=DIST, html=True), name="ui")
else:
    @app.get("/", response_class=HTMLResponse)
    def ui(): return (pathlib.Path(__file__).parent / "ui.html").read_text()
