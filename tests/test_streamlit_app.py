"""Smoke tests for the Streamlit app. Data below is SYNTHETIC and only checks that pages run."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "streamlit_app"
for p in (str(ROOT), str(APP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from streamlit.testing.v1 import AppTest  # noqa: E402

import app_common  # noqa: E402
from src.common.db import DatabaseError  # noqa: E402

PAGES = ["Executive_Summary.py"] + sorted(
    f"pages/{p.name}" for p in (APP_DIR / "pages").glob("*.py"))
MONTHS = pd.date_range("2020-01-01", periods=12, freq="MS")
RNG = np.random.default_rng(0)


def _frames():
    rfm = pd.DataFrame({
        "recency_days": RNG.integers(1, 400, 300), "frequency": RNG.choice([1, 1, 1, 2, 3], 300),
        "monetary": RNG.uniform(20, 500, 300), "r_score": RNG.integers(1, 6, 300),
        "f_score": RNG.integers(1, 4, 300), "m_score": RNG.integers(1, 6, 300),
        "rfm_segment": RNG.choice(app_common.SEGMENT_ORDER, 300),
        "kmeans_cluster": RNG.integers(0, 3, 300), "snapshot_date": pd.Timestamp("2021-01-01").date()})
    cohort = pd.DataFrame([{"cohort_month": MONTHS[i].date(), "month_index": j,
                            "retention_pct": 100.0 if j == 0 else 3.0, "cohort_size": 100,
                            "active_customers": 100 if j == 0 else 3}
                           for i in range(6) for j in range(0, 6 - i)])
    n = 400
    deliv = pd.DataFrame({"delivery_delay_days": RNG.integers(-10, 12, n),
                          "delivery_days": RNG.uniform(3, 30, n),
                          "review_score": RNG.integers(1, 6, n).astype(float),
                          "customer_state": RNG.choice(["SP", "RJ", "MG"], n)})
    fc = pd.DataFrame({"month_start": list(MONTHS) + list(pd.date_range("2021-01-01", periods=3, freq="MS")),
                       "value": RNG.uniform(1e4, 2e4, 15),
                       "lower_95": [np.nan] * 12 + [1e4] * 3, "upper_95": [np.nan] * 12 + [2e4] * 3,
                       "kind": ["actual"] * 12 + ["forecast"] * 3,
                       "model": [""] * 12 + ["ARIMA(0,1,1)"] * 3, "metric": "items_revenue",
                       "generated_at": pd.Timestamp("2021-01-05")})
    days = pd.date_range("2020-01-01", periods=60)
    an = pd.DataFrame({"order_date": days, "orders": RNG.integers(50, 150, 60).astype(float),
                       "revenue": RNG.uniform(5e3, 9e3, 60), "robust_z_orders": RNG.normal(0, 1, 60),
                       "is_anomaly_orders": [i == 10 for i in range(60)], "direction_orders": [""] * 60,
                       "robust_z_revenue": RNG.normal(0, 1, 60),
                       "is_anomaly_revenue": [False] * 60, "direction_revenue": [""] * 60})
    live_recent = pd.DataFrame({"order_id": ["SIM-a-00001", "SIM-a-00002"],
                                "customer_unique_id": ["c1", "c2"],
                                "order_purchase_timestamp": pd.Timestamp("2030-01-01", tz="UTC"),
                                "items_count": [1, 2], "items_revenue": [10.0, 20.0],
                                "freight_total": [1.0, 2.0], "payment_type": ["credit_card", "boleto"],
                                "payment_value": [11.0, 22.0], "batch_id": ["a", "a"],
                                "generated_at": pd.Timestamp("2030-01-01", tz="UTC")})
    return {
        "v_executive_kpis": pd.DataFrame([{
            "total_orders": 1000, "kpi_orders": 980, "unique_customers": 900,
            "items_revenue": 123456.78, "freight_total": 9999.5, "avg_order_value": 125.5,
            "avg_review_score": 4.1, "on_time_delivery_pct": 92.3,
            "first_order_date": "2020-01-01", "last_order_date": "2020-12-31"}]),
        "v_monthly_sales": pd.DataFrame({"month_start": MONTHS, "year_month": [m.strftime("%Y-%m") for m in MONTHS],
                                         "orders": RNG.integers(50, 100, 12), "unique_customers": 40,
                                         "items_revenue": RNG.uniform(1e4, 2e4, 12),
                                         "freight_total": 1000.0, "avg_order_value": 120.0}),
        "v_order_status_summary": pd.DataFrame({"order_status": ["delivered", "canceled"],
                                                "is_kpi_order": [True, False], "orders": [950, 30],
                                                "pct_of_orders": [95.0, 3.0]}),
        "v_sales_by_category": pd.DataFrame({"product_category": [f"cat{i}" for i in range(30)],
                                             "orders": 10, "items_sold": 12,
                                             "items_revenue": RNG.uniform(100, 5000, 30),
                                             "freight_total": 50.0, "avg_item_price": 30.0}),
        "v_sales_by_state": pd.DataFrame({"customer_state": ["SP", "RJ"], "orders": [5, 4],
                                          "unique_customers": [5, 4], "items_revenue": [500.0, 400.0],
                                          "freight_total": [50.0, 40.0]}),
        "v_payment_mix": pd.DataFrame({"payment_type": ["credit_card", "boleto"], "payment_rows": [5, 3],
                                       "orders": [5, 3], "payment_value": [500.0, 300.0],
                                       "avg_installments": [3.0, 1.0]}),
        "ops.etl_runs": pd.DataFrame({"pipeline_name": ["run_core"], "status": ["success"],
                                      "finished_at": [pd.Timestamp("2021-01-01")], "rows_read": [1],
                                      "rows_written": [1]}),
        "analytics.customer_rfm": rfm,
        "v_cohort_retention": cohort,
        "v_customer_orders": pd.DataFrame({"d0": [pd.Timestamp("2020-01-01")], "d1": [pd.Timestamp("2020-12-31")]}),
        "o.delivery_delay_days": deliv,
        "v_delivery_monthly": pd.DataFrame({"year_month": [m.strftime("%Y-%m") for m in MONTHS],
                                            "delivered_orders": 50, "avg_delivery_days": 12.0,
                                            "avg_delay_days": -5.0, "on_time_pct": 92.0}),
        "sales_forecast": fc, "daily_anomalies": an,
        "AS first_at": pd.DataFrame([{"orders": 2, "revenue": 30.0, "batches": 1,
                                      "first_at": pd.Timestamp("2030-01-01"), "last_at": pd.Timestamp("2030-01-01")}]),
        "GROUP BY batch_id": pd.DataFrame({"batch_id": ["a"], "generated_at": [pd.Timestamp("2030-01-01")],
                                           "orders": [2], "revenue": [30.0]}),
        "GROUP BY payment_type": pd.DataFrame({"payment_type": ["credit_card"], "orders": [2]}),
        "sim.orders_simulated": live_recent,
    }


MARKER_ORDER = ["AS first_at", "GROUP BY batch_id", "GROUP BY payment_type", "v_executive_kpis",
                "v_monthly_sales", "v_order_status_summary", "v_sales_by_category",
                "v_sales_by_state", "v_payment_mix", "ops.etl_runs", "analytics.customer_rfm",
                "v_cohort_retention", "v_customer_orders", "o.delivery_delay_days",
                "v_delivery_monthly", "sales_forecast", "daily_anomalies", "sim.orders_simulated"]


def _router(frames):
    def fake(query, params=None, settings=None):
        for marker in MARKER_ORDER:
            if marker in query:
                return frames[marker].copy()
        raise AssertionError(f"Unrouted query: {query[:80]}")
    return fake


@pytest.fixture(autouse=True)
def _fresh_cache():
    import streamlit as st
    st.cache_data.clear()
    original = app_common.read_sql
    yield
    app_common.read_sql = original
    st.cache_data.clear()


def _run(page):
    at = AppTest.from_file(str(APP_DIR / page), default_timeout=60)
    at.run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_every_page_runs_without_exceptions(page):
    app_common.read_sql = _router(_frames())
    at = _run(page)
    assert not at.exception, [e.value for e in at.exception]


def test_seven_pages_exist():
    assert len(PAGES) == 7


def test_live_page_is_labeled_simulated_and_shows_orders():
    app_common.read_sql = _router(_frames())
    at = _run("pages/7_Live_Transaction_Monitor.py")
    assert any("SIMULATED" in e.value for e in at.error)
    assert not at.exception


def test_live_page_handles_no_simulated_rows():
    frames = _frames()
    frames["AS first_at"] = frames["AS first_at"].assign(orders=0)
    app_common.read_sql = _router(frames)
    at = _run("pages/7_Live_Transaction_Monitor.py")
    assert not at.exception
    assert any("No simulated orders" in i.value for i in at.info)


def test_database_failure_shows_message_not_traceback():
    def boom(query, params=None, settings=None):
        raise DatabaseError("relation does not exist")
    app_common.read_sql = boom
    at = _run("Executive_Summary.py")
    assert not at.exception
    assert any("Could not load data" in e.value for e in at.error)


def test_formatters():
    assert app_common.money(1234.5) == "R$ 1,234.50"
    assert app_common.pct(93.456) == "93.5%"
    assert app_common.integer(None) == "n/a" and app_common.decimal(float("nan")) == "n/a"


def test_segment_order_matches_rfm_module():
    pytest.importorskip("sklearn")
    from src.analytics.rfm import SEGMENT_ORDER
    assert app_common.SEGMENT_ORDER == SEGMENT_ORDER