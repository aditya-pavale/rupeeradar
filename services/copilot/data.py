"""Alerts + transaction history from the RupeeRadar model and data."""
import os, pathlib
import joblib, numpy as np, pandas as pd, xgboost as xgb
from ml.train import FEATURES, prep

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODEL = joblib.load(os.environ.get("MODEL_PATH", ROOT / "ml/model.joblib"))
BOOSTER = MODEL.get_booster()
MEMOS = {"food": ["lunch", "swiggy order", "dinner split"], "transport": ["cab ride", "metro recharge"],
         "groceries": ["monthly groceries", "veggies"], "bills": ["electricity bill", "wifi bill"],
         "shopping": ["new shoes", "gift"], "subscriptions": ["ott renewal"], "transfer": ["rent", "thanks bro", "loan return"],
         "other": ["misc"]}


def memo_for(i: int, category: str) -> str:
    opts = MEMOS[category]; return opts[i % len(opts)]


class Store:
    def __init__(self, path=None, n_alerts=200):
        self.df = pd.read_parquet(path or ROOT / "data/transactions.parquet")
        self.df["memo"] = [memo_for(i, c) for i, c in zip(self.df.index, self.df.category)]
        cut = self.df["ts"].quantile(0.8)
        te = self.df[self.df.ts > cut]
        te = te.assign(risk=MODEL.predict_proba(prep(te))[:, 1])
        self.alerts = te[te.risk >= 0.5].head(n_alerts)

    def alert_list(self, n=50):
        return [{"alert_id": int(i), "user_id": int(r.user_id), "amount": float(r.amount), "risk": round(float(r.risk), 4), "ts": str(r.ts)}
                for i, r in self.alerts.head(n).iterrows()]

    def txn(self, alert_id: int):
        return self.df.loc[alert_id]

    def history(self, user_id: int, before_ts, limit=10):
        h = self.df[(self.df.user_id == user_id) & (self.df.ts < before_ts)].tail(limit)
        return [{"ts": str(r.ts), "amount": float(r.amount), "category": r.category, "hour": int(r.hour),
                 "new_payee": int(r.new_payee), "memo": r.memo} for _, r in h.iterrows()]

    def explain(self, alert_id: int, top=4):
        row = self.df.loc[[alert_id]]
        X = prep(row)
        c = BOOSTER.predict(xgb.DMatrix(X), pred_contribs=True)[0][:-1]
        order = np.argsort(-np.abs(c))[:top]
        return [{"feature": FEATURES[j], "value": float(X.iloc[0, j]), "contribution": round(float(c[j]), 3)} for j in order]
