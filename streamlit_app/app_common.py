"""Shared helpers for the Streamlit app: path setup, cached queries, formatting, labels.

Every page reads the same analytics views and core tables as SQL, Excel and Power BI,
so definitions stay consistent. Nothing here invents data.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Mapping, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, read_sql  # noqa: E402

SEGMENT_ORDER = ["repeat_active", "repeat_lapsing", "new_high_value",
                 "new_customer", "one_time_mid", "one_time_lapsed"]
SOURCE_NOTE = ("Source: Olist Brazilian E-Commerce dataset (real data). KPI orders exclude "
               "canceled and unavailable. Revenue = sum of item price; freight is separate. "
               "Simulated data appears only on the Live Transaction Monitor page.")
DEFAULT_HINT = ("Run the pipeline scripts in order (run_core.py, run_analytics.py, "
                "run_customer_analytics.py, run_forecast_anomaly.py), then reload.")

# ---------- queries (same sources as SQL, Excel and Power BI) ----------
Q_KPIS = """SELECT total_orders, kpi_orders, unique_customers, items_revenue::float8 AS items_revenue,
       freight_total::float8 AS freight_total, avg_order_value::float8 AS avg_order_value,
       avg_review_score::float8 AS avg_review_score,
       on_time_delivery_pct::float8 AS on_time_delivery_pct, first_order_date, last_order_date
FROM analytics.v_executive_kpis"""
Q_MONTHLY = """SELECT month_start, year_month, orders, unique_customers,
       items_revenue::float8 AS items_revenue, freight_total::float8 AS freight_total,
       avg_order_value::float8 AS avg_order_value
FROM analytics.v_monthly_sales ORDER BY month_start"""
Q_STATUS = """SELECT order_status, is_kpi_order, orders, pct_of_orders::float8 AS pct_of_orders
FROM analytics.v_order_status_summary ORDER BY orders DESC"""
Q_CATEGORY = """SELECT product_category, orders, items_sold, items_revenue::float8 AS items_revenue,
       freight_total::float8 AS freight_total, avg_item_price::float8 AS avg_item_price
FROM analytics.v_sales_by_category"""
Q_STATE = """SELECT customer_state, orders, unique_customers, items_revenue::float8 AS items_revenue,
       freight_total::float8 AS freight_total
FROM analytics.v_sales_by_state"""
Q_PAYMENT = """SELECT payment_type, payment_rows, orders, payment_value::float8 AS payment_value,
       avg_installments::float8 AS avg_installments
FROM analytics.v_payment_mix ORDER BY payment_value DESC"""
Q_ETL = """SELECT pipeline_name, status, finished_at, rows_read, rows_written
FROM ops.etl_runs ORDER BY run_id DESC LIMIT 8"""
Q_RFM = """SELECT recency_days, frequency, monetary::float8 AS monetary, r_score, f_score, m_score,
       rfm_segment, kmeans_cluster, snapshot_date
FROM analytics.customer_rfm"""
Q_COHORT = """SELECT cohort_month, month_index, retention_pct::float8 AS retention_pct,
       cohort_size, active_customers
FROM analytics.v_cohort_retention ORDER BY cohort_month, month_index"""
Q_SPAN = ("SELECT min(first_purchase) AS d0, max(last_purchase) AS d1 "
          "FROM analytics.v_customer_orders")
Q_DELIVERY = """SELECT o.delivery_delay_days, o.delivery_days::float8 AS delivery_days, o.review_score,
       COALESCE(c.customer_state, 'unknown') AS customer_state
FROM core.fact_orders o
LEFT JOIN core.dim_customers c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_kpi_order AND o.order_delivered_customer_date IS NOT NULL
  AND o.is_delivered_on_time IS NOT NULL"""
Q_DELIV_MONTHLY = """SELECT year_month, delivered_orders, avg_delivery_days::float8 AS avg_delivery_days,
       avg_delay_days::float8 AS avg_delay_days, on_time_pct::float8 AS on_time_pct
FROM analytics.v_delivery_monthly ORDER BY year_month"""
Q_FORECAST = """SELECT month_start, value::float8 AS value, lower_95, upper_95, kind, model, metric,
       generated_at
FROM analytics.sales_forecast ORDER BY month_start"""
Q_ANOMALY = """SELECT order_date, orders, revenue, robust_z_orders, is_anomaly_orders,
       direction_orders, robust_z_revenue, is_anomaly_revenue, direction_revenue
FROM analytics.daily_anomalies ORDER BY order_date"""
# live monitor (SIMULATED data, never cached)
Q_LIVE_TOTALS = """SELECT count(*) AS orders, COALESCE(sum(items_revenue), 0)::float8 AS revenue,
       count(DISTINCT batch_id) AS batches, min(generated_at) AS first_at, max(generated_at) AS last_at
FROM sim.orders_simulated"""
Q_LIVE_RECENT = """SELECT order_id, customer_unique_id, order_purchase_timestamp, items_count,
       items_revenue::float8 AS items_revenue, freight_total::float8 AS freight_total,
       payment_type, payment_value::float8 AS payment_value, batch_id, generated_at
FROM sim.orders_simulated ORDER BY generated_at DESC, order_id DESC LIMIT :n"""
Q_LIVE_BATCHES = """SELECT batch_id, min(generated_at) AS generated_at, count(*) AS orders,
       sum(items_revenue)::float8 AS revenue
FROM sim.orders_simulated GROUP BY batch_id ORDER BY min(generated_at) DESC LIMIT 30"""
Q_LIVE_PAYMENT = """SELECT payment_type, count(*) AS orders
FROM sim.orders_simulated GROUP BY payment_type ORDER BY orders DESC"""


# ---------- formatting ----------
def _num(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number != number else number


def money(value: Any) -> str:
    n = _num(value)
    return "n/a" if n is None else f"R$ {n:,.2f}"


def integer(value: Any) -> str:
    n = _num(value)
    return "n/a" if n is None else f"{n:,.0f}"


def decimal(value: Any, digits: int = 2) -> str:
    n = _num(value)
    return "n/a" if n is None else f"{n:,.{digits}f}"


def pct(value: Any, digits: int = 1) -> str:
    """value is already a percentage number (e.g. 93.5)."""
    n = _num(value)
    return "n/a" if n is None else f"{n:.{digits}f}%"


# ---------- page scaffolding and data access ----------
def page_setup(title: str, icon: str = ":bar_chart:") -> None:
    st.set_page_config(page_title=f"{title} | Retail Intelligence", page_icon=icon,
                       layout="wide")
    st.title(title)


def footer() -> None:
    st.divider()
    st.caption(SOURCE_NOTE)


@st.cache_data(ttl=300, show_spinner=False)
def _cached(sql: str, params: tuple) -> pd.DataFrame:
    return read_sql(sql, dict(params) if params else None)


def load(sql: str, params: Optional[Mapping[str, Any]] = None, hint: str = DEFAULT_HINT,
         cached: bool = True) -> pd.DataFrame:
    """Run a query. On failure show a friendly message and stop the page (no traceback)."""
    try:
        if cached:
            return _cached(sql, tuple(sorted((params or {}).items())))
        return read_sql(sql, dict(params) if params else None)
    except (ConfigError, DatabaseError) as exc:
        st.error(f"Could not load data: {exc}")
        st.info(hint)
        st.stop()


def require_rows(df: pd.DataFrame, message: str) -> None:
    if df.empty:
        st.warning(message)
        st.stop()