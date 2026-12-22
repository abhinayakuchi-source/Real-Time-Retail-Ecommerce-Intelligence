"""Page 5: Delivery performance."""
import plotly.express as px
import streamlit as st

from app_common import (
    Q_DELIV_MONTHLY, Q_DELIVERY, decimal, footer, integer, load, page_setup, pct, require_rows,
)
from src.analytics.delivery import bucket_summary, state_summary

page_setup("Delivery Performance")
df = load(Q_DELIVERY)
require_rows(df, "No delivered orders found. Run scripts/run_core.py.")

c = st.columns(4)
c[0].metric("Delivered KPI orders", integer(len(df)))
c[1].metric("On-time delivery", pct(100 * (df["delivery_delay_days"] <= 0).mean()))
c[2].metric("Avg delivery days", decimal(df["delivery_days"].mean(), 1))
c[3].metric("Avg delay vs estimate (days)", decimal(df["delivery_delay_days"].mean(), 1))
st.caption("Delay = delivered date minus estimated date (calendar days). Positive means late. "
           "Only KPI orders with a delivered date are included.")

buckets = bucket_summary(df).reset_index()
left, right = st.columns(2)
left.plotly_chart(px.bar(buckets, x="bucket", y="orders", title="Orders by lateness"),
                  width="stretch")
right.plotly_chart(px.bar(buckets, x="bucket", y="avg_review_score",
                          title="Average review score by lateness"), width="stretch")
st.dataframe(buckets, width="stretch")
st.caption("Review score by lateness is an association, not proof that lateness causes lower "
           "scores. See docs/hypothesis_results.md for the tests.")

monthly = load(Q_DELIV_MONTHLY)
if not monthly.empty:
    st.plotly_chart(px.line(monthly, x="year_month", y="on_time_pct", markers=True,
                            title="On-time delivery % by purchase month"),
                    width="stretch")

min_orders = st.slider("Minimum delivered orders per state", 20, 500, 100, 10)
states = state_summary(df, min_orders).reset_index()
if states.empty:
    st.info("No state has that many delivered orders.")
else:
    st.plotly_chart(px.bar(states, x="customer_state", y="avg_delivery_days",
                           title=f"Average delivery days by state (states with {min_orders}+ orders)"),
                    width="stretch")
    st.dataframe(states, width="stretch")
footer()