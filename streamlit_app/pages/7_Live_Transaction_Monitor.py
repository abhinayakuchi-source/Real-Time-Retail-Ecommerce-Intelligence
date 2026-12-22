"""Page 7: Live transaction monitor. SIMULATED data only (schema sim)."""
from datetime import datetime

import plotly.express as px
import streamlit as st

from app_common import (
    Q_LIVE_BATCHES, Q_LIVE_PAYMENT, Q_LIVE_RECENT, Q_LIVE_TOTALS, footer, integer, load, money,
    page_setup,
)

page_setup("Live Transaction Monitor (SIMULATED)")
st.error("SIMULATED DATA. These orders are synthetic. Product, seller, price and freight values "
         "are copied from real Olist item rows; order IDs, timestamps and combinations are "
         "generated. They are stored in the sim schema and excluded from every other page.")

auto = st.sidebar.checkbox("Auto-refresh", value=True)
every = st.sidebar.slider("Refresh every (seconds)", 2, 30, 5)
recent_n = st.sidebar.slider("Recent orders to show", 10, 200, 25)
st.sidebar.button("Refresh now")
st.sidebar.caption("Start the generator in a second terminal:\n\n"
                   "`python scripts/run_simulator.py --batches 200 --interval 3`")

HINT = "Run scripts/run_ddl.py to create the sim tables, then scripts/run_simulator.py."
_fragment = getattr(st, "fragment", None)


def _monitor() -> None:
    totals = load(Q_LIVE_TOTALS, cached=False, hint=HINT).iloc[0]
    if int(totals["orders"]) == 0:
        st.info("No simulated orders yet. Run: python scripts/run_simulator.py "
                "--batches 200 --interval 3")
        return
    c = st.columns(4)
    c[0].metric("Simulated orders", integer(totals["orders"]))
    c[1].metric("Simulated revenue", money(totals["revenue"]))
    c[2].metric("Batches", integer(totals["batches"]))
    c[3].metric("Last batch at", str(totals["last_at"])[:19])

    batches = load(Q_LIVE_BATCHES, cached=False, hint=HINT)
    left, right = st.columns(2)
    left.plotly_chart(px.bar(batches.sort_values("generated_at"), x="generated_at", y="orders",
                             title="Orders per batch (SIMULATED, latest 30)"),
                      width="stretch")
    pay = load(Q_LIVE_PAYMENT, cached=False, hint=HINT)
    right.plotly_chart(px.bar(pay, x="payment_type", y="orders",
                              title="Payment types (SIMULATED)"), width="stretch")

    st.subheader("Most recent simulated orders")
    st.dataframe(load(Q_LIVE_RECENT, {"n": recent_n}, cached=False, hint=HINT),
                 width="stretch")
    st.caption(f"Refreshed at {datetime.now():%H:%M:%S}. All rows have is_simulated = TRUE.")


if _fragment is not None:
    _fragment(run_every=every if auto else None)(_monitor)()
else:
    _monitor()
footer()