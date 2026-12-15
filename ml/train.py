import json, sys
import joblib, pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_fscore_support, roc_auc_score
from xgboost import XGBClassifier

FEATURES = ["amount", "hour", "new_payee", "collect_request", "txn_last_hour", "amount_vs_user_median", "cat_code"]
CATS = ["food", "transport", "groceries", "bills", "shopping", "subscriptions", "transfer", "other"]


def prep(df):
    df = df.copy(); df["cat_code"] = df["category"].map({c: i for i, c in enumerate(CATS)}); return df[FEATURES]


if __name__ == "__main__":
    df = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else "data/transactions.parquet")
    cut = df["ts"].quantile(0.8)  # time-based split, no leakage
    tr, te = df[df.ts <= cut], df[df.ts > cut]
    spw = (tr.is_fraud == 0).sum() / tr.is_fraud.sum()
    m = XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.08, subsample=.9, scale_pos_weight=spw, eval_metric="aucpr", n_jobs=8)
    m.fit(prep(tr), tr.is_fraud)
    p = m.predict_proba(prep(te))[:, 1]
    pr, rc, f1, _ = precision_recall_fscore_support(te.is_fraud, p > .5, average="binary")
    metrics = dict(roc_auc=roc_auc_score(te.is_fraud, p), pr_auc=average_precision_score(te.is_fraud, p),
                   precision=pr, recall=rc, f1=f1, test_rows=len(te), test_fraud=int(te.is_fraud.sum()))
    joblib.dump(m, "ml/model.joblib"); json.dump(metrics, open("ml/metrics.json", "w"), indent=2)
    print(json.dumps(metrics, indent=2))
