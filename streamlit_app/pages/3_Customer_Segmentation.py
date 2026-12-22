"""Page 3: Customer Segmentation (RFM and K-Means)."""
import plotly.express as px
import streamlit as st

from app_common import (
    Q_RFM, SEGMENT_ORDER, decimal, footer, integer, load, money, page_setup, pct,
    require_rows,
)
from src.analytics.clv import observed_clv_by

page_setup("Customer Segmentation (RFM)")
rfm = load(Q_RFM, hint="analytics.customer_rfm is missing. Run scripts/run_customer_analytics.py.")
require_rows(rfm, "customer_rfm is empty. Run scripts/run_customer_analytics.py.")

c = st.columns(4)
c[0].metric("Customers scored", integer(len(rfm)))
c[1].metric("Snapshot date", str(rfm["snapshot_date"].iloc[0]))
c[2].metric("Customers with 2+ orders", pct(100 * (rfm["frequency"] > 1).mean(), 2))
c[3].metric("Mean observed revenue / customer", money(rfm["monetary"].mean()))
st.caption("Observed revenue is data. The snapshot date is the day after the latest purchase "
           "in the data. This page ignores any date filter.")

seg = observed_clv_by(rfm, "rfm_segment")
seg = seg.reindex([s for s in SEGMENT_ORDER if s in seg.index]).reset_index()
left, right = st.columns(2)
left.plotly_chart(px.bar(seg, x="rfm_segment", y="customers", title="Customers per segment"),
                  width="stretch")
right.plotly_chart(px.bar(seg, x="rfm_segment", y="share_of_revenue_pct",
                          title="Share of observed revenue per segment (%)"),
                   width="stretch")
st.dataframe(seg, width="stretch")

st.subheader("K-Means clusters (log-scaled R, F, M; k chosen by silhouette)")
cluster = rfm.groupby("kmeans_cluster").agg(
    customers=("recency_days", "size"), mean_recency_days=("recency_days", "mean"),
    mean_frequency=("frequency", "mean"), mean_monetary=("monetary", "mean")).round(2)
st.dataframe(cluster.reset_index(), width="stretch")

sample = rfm.sample(min(5000, len(rfm)), random_state=0)
st.plotly_chart(px.scatter(sample, x="recency_days", y="monetary", color="rfm_segment",
                           log_y=True, opacity=0.5,
                           title=f"Recency vs observed revenue (random sample of {len(sample):,})",
                           labels={"recency_days": "Days since last purchase",
                                   "monetary": "Observed revenue (BRL, log scale)"}),
                width="stretch")
with st.expander("How segments are defined"):
    st.markdown(
        "- **R and M scores (1-5)**: rank-based quintiles; ties are broken by row order.\n"
        "- **F score**: 1 for one order, 2 for two, 3 for three or more (quintiles do not work "
        "when most customers have a single order).\n"
        "- **Segments** are rule-based combinations of R, F and M scores. K-Means clusters are "
        "shown separately and are not the same thing.")
footer()