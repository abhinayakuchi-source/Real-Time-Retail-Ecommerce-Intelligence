from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.analytics.clv import observed_clv_by, simple_projected_clv
from src.analytics.rfm import build_rfm, frequency_score, kmeans_clusters, quintile_score
from src.common.db import DatabaseError, connection_scope, dispose_engines

SQL = (Path(__file__).resolve().parents[1] / "sql" / "analytics" / "040_cohorts.sql").read_text(
    encoding="utf-8")


def _customers(n=100):
    rng = np.random.default_rng(1)
    return pd.DataFrame({
        "customer_unique_id": [f"c{i}" for i in range(n)],
        "orders": rng.choice([1, 1, 1, 2, 3], n),
        "last_purchase": pd.Timestamp("2020-01-01") + pd.to_timedelta(rng.integers(0, 300, n), "D"),
        "items_revenue": rng.uniform(10, 500, n),
    })


def test_quintile_scores_cover_1_to_5_and_direction():
    s = pd.Series(np.arange(100))
    high = quintile_score(s, higher_is_better=True)
    low = quintile_score(s, higher_is_better=False)
    assert set(high) == {1, 2, 3, 4, 5}
    assert high.iloc[-1] == 5 and low.iloc[-1] == 1


def test_frequency_score_rule():
    assert frequency_score(pd.Series([1, 2, 3, 9])).tolist() == [1, 2, 3, 3]


def test_build_rfm_excludes_zero_revenue_and_assigns_segments():
    df = _customers()
    df.loc[0, "items_revenue"] = 0
    out = build_rfm(df, snapshot=pd.Timestamp("2021-01-01"))
    assert len(out) == 99 and "c0" not in set(out["customer_unique_id"])
    assert out["rfm_segment"].notna().all() and out["recency_days"].min() >= 0


def test_build_rfm_rejects_duplicate_customers():
    df = _customers()
    df.loc[1, "customer_unique_id"] = "c0"
    with pytest.raises(ValueError):
        build_rfm(df)


def test_kmeans_returns_a_label_per_customer():
    rfm = build_rfm(_customers(200), snapshot=pd.Timestamp("2021-01-01"))
    labels, table = kmeans_clusters(rfm, k_range=range(2, 4), sample_size=100)
    assert len(labels) == len(rfm) and len(table) == 2


def test_observed_clv_shares_sum_to_100():
    rfm = build_rfm(_customers(), snapshot=pd.Timestamp("2021-01-01"))
    out = observed_clv_by(rfm, "rfm_segment")
    assert out["share_of_revenue_pct"].sum() == pytest.approx(100, abs=0.1)


def test_projected_clv_formula_and_validation():
    r = simple_projected_clv(1000.0, 10, 5, 365, 2.0)
    assert r["avg_order_value"] == 100.0
    assert r["projected_clv"] == pytest.approx(100 * (10 / 5) / (365 / 365.25) * 2, rel=1e-6)
    with pytest.raises(ValueError):
        simple_projected_clv(1000.0, 10, 5, 365, 0)


def test_cohort_sql_uses_core_kpi_orders_and_unique_customer():
    assert "core.fact_orders" in SQL and "is_kpi_order" in SQL
    assert "customer_unique_id" in SQL and "raw." not in SQL


@pytest.mark.integration
def test_cohort_month_zero_is_100_percent():
    try:
        with connection_scope() as conn:
            exists = conn.execute(text(
                "SELECT count(*) FROM information_schema.views "
                "WHERE table_schema = 'analytics' AND table_name = 'v_cohort_retention'"
            )).scalar_one()
            if not exists:
                pytest.skip("View not built yet; run scripts/run_customer_analytics.py")
            bad = conn.execute(text(
                "SELECT count(*) FROM analytics.v_cohort_retention "
                "WHERE month_index = 0 AND retention_pct <> 100")).scalar_one()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    assert bad == 0