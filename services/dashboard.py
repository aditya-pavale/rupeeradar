import os
import pandas as pd, streamlit as st

st.set_page_config(page_title="RupeeRadar", layout="wide")
st.title("RupeeRadar: spend and scam-risk overview")
d = pd.read_parquet(os.environ.get("AGG_PATH", "data/aggregates") + "/daily")
d["day"] = pd.to_datetime(d["day"])
c1, c2, c3 = st.columns(3)
c1.metric("Transactions", f"{d.txns.sum():,}"); c2.metric("Total spend (INR)", f"{d.spend.sum():,.0f}"); c3.metric("Known fraud txns", f"{d.fraud_txns.sum():,}")
st.subheader("Monthly spend by category")
m = d.assign(month=d.day.dt.to_period("M").astype(str)).pivot_table(index="month", columns="category", values="spend", aggfunc="sum")
st.bar_chart(m)
st.subheader("Fraud transactions per week")
st.line_chart(d.set_index("day").fraud_txns.resample("W").sum())
