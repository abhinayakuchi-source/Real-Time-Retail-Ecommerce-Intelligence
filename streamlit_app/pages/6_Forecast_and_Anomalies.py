"""Page 6: Sales forecast (model output) and anomaly flags."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app_common import (
    Q_ANOMALY, Q_FORECAST, footer, integer, load, money, page_setup, require_rows,
)

page_setup("Forecast and Anomalies")
hint = "Run scripts/run_forecast_anomaly.py first."
fc_all = load(Q_FORECAST, hint=hint)
require_rows(fc_all, "No forecast data. Run scripts/run_forecast_anomaly.py.")

actual = fc_all[fc_all["kind"] == "actual"]
fc = fc_all[fc_all["kind"] == "forecast"]
st.subheader("Monthly items revenue: actual and MODEL FORECAST")
st.warning("The dashed line is model output, not observed data. The model was chosen by "
           "backtesting on held-out months (see the output of scripts/run_forecast_anomaly.py).")
fig = go.Figure()
fig.add_trace(go.Scatter(x=actual["month_start"], y=actual["value"], mode="lines+markers",
                         name="actual"))
if not fc.empty:
    join = actual.tail(1)
    line = fc if join.empty else pd.concat([join, fc])
    fig.add_trace(go.Scatter(x=line["month_start"], y=line["value"], mode="lines+markers",
                             name="forecast (model)", line=dict(dash="dash")))
    if fc["lower_95"].notna().all():
        fig.add_trace(go.Scatter(
            x=list(fc["month_start"]) + list(fc["month_start"])[::-1],
            y=list(fc["upper_95"]) + list(fc["lower_95"])[::-1],
            fill="toself", line=dict(width=0), opacity=0.2, name="95% interval (model)"))
fig.update_layout(yaxis_title="BRL (sum of item price)", xaxis_title="Month")
st.plotly_chart(fig, width="stretch")

if not fc.empty:
    model = str(fc["model"].iloc[0])
    st.caption(f"Model used: {model}. Generated at: {fc['generated_at'].iloc[0]}. "
               "Fewer than about 3 years of history, so yearly seasonality is not modelled.")
    if model == "naive_last_value":
        st.info("The naive baseline won the backtest, so this forecast carries little information.")
    st.dataframe(fc[["month_start", "value", "lower_95", "upper_95"]], width="stretch")

st.subheader("Daily anomalies (statistical flags)")
an = load(Q_ANOMALY, hint=hint)
require_rows(an, "No anomaly data.")
metric = st.radio("Series", ["orders", "revenue"], horizontal=True)
flag = an["is_anomaly_orders"] if metric == "orders" else an["is_anomaly_revenue"]
zcol = "robust_z_orders" if metric == "orders" else "robust_z_revenue"
dcol = "direction_orders" if metric == "orders" else "direction_revenue"
c = st.columns(2)
c[0].metric("Days analysed", integer(len(an)))
c[1].metric("Days flagged", integer(int(flag.sum())))
fig2 = px.line(an, x="order_date", y=metric, title=f"Daily {metric} (KPI orders)")
flagged = an[flag.astype(bool)]
fig2.add_trace(go.Scatter(x=flagged["order_date"], y=flagged[metric], mode="markers",
                          marker=dict(color="red", size=8), name="flagged"))
st.plotly_chart(fig2, width="stretch")
st.caption("A flag means the day differs from the previous 28 days by a robust z-score "
           "threshold. It is not an explanation: check each date before assigning a cause.")
if not flagged.empty:
    st.dataframe(flagged[["order_date", metric, zcol, dcol]], width="stretch")
footer()