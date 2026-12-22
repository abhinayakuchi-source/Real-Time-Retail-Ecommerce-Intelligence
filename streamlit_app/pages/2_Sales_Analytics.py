"""Page 2: Sales Analytics."""
import plotly.express as px
import streamlit as st

from app_common import (
    Q_CATEGORY, Q_MONTHLY, Q_PAYMENT, Q_STATE, footer, integer, load, money, page_setup,
    require_rows,
)

page_setup("Sales Analytics")
monthly = load(Q_MONTHLY)
require_rows(monthly, "No monthly sales data. Run scripts/run_analytics.py.")

months = monthly["year_month"].tolist()
start, end = st.select_slider("Month range (applies to the monthly charts)",
                              options=months, value=(months[0], months[-1]))
view = monthly[(monthly["year_month"] >= start) & (monthly["year_month"] <= end)]
c = st.columns(3)
c[0].metric("Items revenue in range", money(view["items_revenue"].sum()))
c[1].metric("KPI orders in range", integer(view["orders"].sum()))
c[2].metric("Months shown", integer(len(view)))
st.caption("The first and last months of the data may cover only part of a month.")

left, right = st.columns(2)
left.plotly_chart(px.line(view, x="month_start", y="items_revenue", markers=True,
                          title="Items revenue (BRL)"), width="stretch")
right.plotly_chart(px.line(view, x="month_start", y="avg_order_value", markers=True,
                           title="Average order value (BRL)"), width="stretch")

st.subheader("Categories, states and payments (whole data period)")
cat = load(Q_CATEGORY)
top_n = st.slider("Top categories to show", 5, 25, 10)
top = cat.nlargest(top_n, "items_revenue").sort_values("items_revenue")
st.plotly_chart(px.bar(top, x="items_revenue", y="product_category", orientation="h",
                       title=f"Top {top_n} categories by items revenue (BRL)"),
                width="stretch")

state = load(Q_STATE).sort_values("items_revenue", ascending=False)
a, b = st.columns(2)
a.plotly_chart(px.bar(state, x="customer_state", y="items_revenue",
                      title="Items revenue by customer state (BRL)"), width="stretch")
pay = load(Q_PAYMENT)
b.plotly_chart(px.bar(pay, x="payment_type", y="payment_value",
                      title="Payment value by type (BRL, reconciliation view, not revenue)"),
               width="stretch")
footer()