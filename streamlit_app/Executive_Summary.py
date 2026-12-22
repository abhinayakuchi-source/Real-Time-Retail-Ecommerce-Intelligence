"""Page 1: Executive Summary (entry point).

Run from the project root:  streamlit run streamlit_app/Executive_Summary.py
"""
import plotly.express as px
import streamlit as st

from app_common import (
    Q_ETL, Q_KPIS, Q_MONTHLY, Q_STATUS, footer, integer, load, money, page_setup, pct,
    decimal, require_rows,
)

page_setup("Executive Summary")
kpi_df = load(Q_KPIS)
require_rows(kpi_df, "No KPI data. Run scripts/run_core.py and scripts/run_analytics.py.")
k = kpi_df.iloc[0]

row1 = st.columns(4)
row1[0].metric("KPI orders", integer(k["kpi_orders"]))
row1[1].metric("Items revenue", money(k["items_revenue"]))
row1[2].metric("Average order value", money(k["avg_order_value"]))
row1[3].metric("Unique customers", integer(k["unique_customers"]))
row2 = st.columns(4)
row2[0].metric("Freight (separate)", money(k["freight_total"]))
row2[1].metric("Avg review score", decimal(k["avg_review_score"]))
row2[2].metric("On-time delivery", pct(k["on_time_delivery_pct"]))
row2[3].metric("All orders (any status)", integer(k["total_orders"]))
st.caption(f"Order dates in the data: {k['first_order_date']} to {k['last_order_date']}.")

monthly = load(Q_MONTHLY)
require_rows(monthly, "No monthly data yet.")
left, right = st.columns(2)
left.plotly_chart(px.line(monthly, x="month_start", y="items_revenue", markers=True,
                          title="Items revenue per month (BRL)",
                          labels={"month_start": "Month", "items_revenue": "BRL"}),
                  width="stretch")
right.plotly_chart(px.bar(monthly, x="month_start", y="orders", title="KPI orders per month",
                          labels={"month_start": "Month", "orders": "Orders"}),
                   width="stretch")

status = load(Q_STATUS)
st.plotly_chart(px.bar(status, x="order_status", y="orders", color="is_kpi_order",
                       title="Orders by status (is_kpi_order = counted in KPIs)",
                       labels={"order_status": "Status", "orders": "Orders"}),
                width="stretch")

with st.expander("Definitions used on every page"):
    st.markdown(
        "- **KPI order**: status is not `canceled` or `unavailable`.\n"
        "- **Revenue**: sum of item `price`. Freight and payments are never added to it.\n"
        "- **Average order value**: revenue / KPI orders that have at least one item.\n"
        "- **Customer**: `customer_unique_id` (not `customer_id`).\n"
        "- **On time**: delivered date <= estimated date, compared by calendar day.")

with st.expander("Pipeline status (ops.etl_runs, latest runs)"):
    st.dataframe(load(Q_ETL, hint="ops.etl_runs not available yet."), width="stretch")
footer()