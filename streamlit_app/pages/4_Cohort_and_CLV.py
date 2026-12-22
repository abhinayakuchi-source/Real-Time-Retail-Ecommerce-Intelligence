"""Page 4: Cohort retention and customer lifetime value."""
import pandas as pd
import plotly.express as px
import streamlit as st

from app_common import (
    Q_COHORT, Q_RFM, Q_SPAN, decimal, footer, integer, load, money, page_setup, pct,
    require_rows,
)
from src.analytics.clv import simple_projected_clv

page_setup("Cohort Retention and CLV")
cohort = load(Q_COHORT, hint="analytics.v_cohort_retention is missing. "
                             "Run scripts/run_customer_analytics.py.")
require_rows(cohort, "No cohort data yet.")

st.subheader("Retention by cohort (customers grouped by first purchase month)")
pivot = cohort.pivot(index="cohort_month", columns="month_index", values="retention_pct")
max_idx = st.slider("Months since first purchase to show", 3, int(pivot.columns.max()), 12)
view = pivot.loc[:, [c for c in pivot.columns if c <= max_idx]].copy()
view.index = [str(i)[:7] for i in view.index]
fig = px.imshow(view, aspect="auto", color_continuous_scale="Blues",
                labels={"x": "Months since first purchase", "y": "Cohort", "color": "% active"})
st.plotly_chart(fig, width="stretch")
st.caption("Blank cells are months that have not happened yet for that cohort or in which no "
           "cohort member purchased. Month 0 is always 100%. Later cohorts have less history, so "
           "compare cohorts cautiously.")
sizes = cohort[cohort["month_index"] == 0][["cohort_month", "cohort_size"]]
with st.expander("Cohort sizes"):
    st.dataframe(sizes, width="stretch")

st.subheader("Customer lifetime value")
rfm = load(Q_RFM, hint="Run scripts/run_customer_analytics.py.")
span = load(Q_SPAN).iloc[0]
require_rows(rfm, "No scored customers.")
days = (pd.to_datetime(span["d1"]) - pd.to_datetime(span["d0"])).days + 1
c = st.columns(3)
c[0].metric("Observed revenue per customer (mean)", money(rfm["monetary"].mean()))
c[1].metric("Observed revenue per customer (median)", money(rfm["monetary"].median()))
c[2].metric("Customers with 2+ orders", pct(100 * (rfm["frequency"] > 1).mean(), 2))
st.caption("Observed figures are data from the loaded orders.")

years = st.slider("ASSUMED customer lifetime (years)", 0.5, 5.0, 2.0, 0.5)
proj = simple_projected_clv(float(rfm["monetary"].sum()), int(rfm["frequency"].sum()),
                            len(rfm), int(days), years)
p = st.columns(3)
p[0].metric("Average order value", money(proj["avg_order_value"]))
p[1].metric("Orders per customer per year", decimal(proj["orders_per_customer_per_year"], 3))
p[2].metric(f"Projected CLV ({years:g} yr assumption)", money(proj["projected_clv"]))
st.warning("Projected CLV = average order value x orders per customer per year x the assumed "
           "lifetime. The lifetime is an assumption you set above, not a finding from the data. "
           "When most customers order only once, the projection is highly uncertain.")
footer()