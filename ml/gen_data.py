"""Synthetic UPI transactions with injected scam patterns (no real user data)."""
import os
import sys
import numpy as np
import pandas as pd

CATS = ["food", "transport", "groceries", "bills", "shopping", "subscriptions", "transfer", "other"]
CAT_MEAN = dict(zip(CATS, [250, 120, 600, 1500, 1800, 400, 2000, 500]))


def generate(n_users=2000, n_txn=200_000, fraud_rate=0.02, seed=7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    user = rng.integers(0, n_users, n_txn)
    ts = pd.Timestamp("2026-01-01") + pd.to_timedelta(rng.integers(0, 180 * 86400, n_txn), unit="s")
    cat = rng.choice(CATS, n_txn, p=[.25, .15, .15, .08, .12, .05, .15, .05])
    base = np.array([CAT_MEAN[c] for c in cat])
    amount = rng.lognormal(np.log(base), 0.6)
    hour = ts.hour.to_numpy()
    # normal people mostly transact 8-23h
    shift = rng.random(n_txn) < 0.85
    hour = np.where(shift, np.clip(rng.normal(15, 4, n_txn), 7, 23).astype(int), hour)
    new_payee = (rng.random(n_txn) < 0.12).astype(int)
    collect = (rng.random(n_txn) < 0.02).astype(int)
    velocity = rng.poisson(0.4, n_txn)

    is_fraud = rng.random(n_txn) < fraud_rate
    k = is_fraud.sum()
    kind = rng.integers(0, 3, k)  # 0 collect-scam, 1 night large new payee, 2 velocity burst
    idx = np.flatnonzero(is_fraud)
    for j, i in enumerate(idx):
        if kind[j] == 0:
            collect[i], new_payee[i] = 1, int(rng.random() < .8); amount[i] = rng.lognormal(np.log(4000), .6)
        elif kind[j] == 1:
            hour[i] = rng.choice([0, 1, 2, 3, 4, 5]); new_payee[i] = 1; amount[i] = rng.lognormal(np.log(9000), .7)
        else:
            velocity[i] = rng.poisson(6) + 3; amount[i] = rng.lognormal(np.log(900), .5); new_payee[i] = int(rng.random() < .6)
    df = pd.DataFrame(dict(user_id=user, ts=ts, category=cat, amount=amount.round(2), hour=hour,
                           new_payee=new_payee, collect_request=collect, txn_last_hour=velocity,
                           is_fraud=is_fraud.astype(int)))
    avg = df.groupby("user_id")["amount"].transform("median")
    df["amount_vs_user_median"] = (df["amount"] / avg).round(3)
    return df.sort_values("ts").reset_index(drop=True)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000
    out = sys.argv[2] if len(sys.argv) > 2 else "data/transactions.parquet"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    generate(n_txn=n).to_parquet(out)
    print(f"wrote {n} rows -> {out}")
