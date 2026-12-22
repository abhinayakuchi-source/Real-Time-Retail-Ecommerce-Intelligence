import re
from pathlib import Path

import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.common.db import DatabaseError, connection_scope, dispose_engines

SQL = (Path(__file__).resolve().parents[1] / "sql" / "analytics" / "030_views.sql").read_text(
    encoding="utf-8")
VIEWS = re.findall(r"CREATE VIEW analytics\.(\w+) AS", SQL)


def test_view_count():
    assert len(VIEWS) == 13


def test_each_view_is_dropped_before_creation():
    for view in VIEWS:
        assert f"DROP VIEW IF EXISTS analytics.{view};" in SQL, view


def test_views_read_core_not_raw_or_staging():
    assert "raw." not in SQL and "staging." not in SQL


def test_revenue_never_adds_payments_to_items():
    assert "payment_value + " not in SQL and "+ payment_total" not in SQL


@pytest.mark.integration
def test_views_exist_and_revenue_matches_core():
    try:
        with connection_scope() as conn:
            found = {r[0] for r in conn.execute(text(
                "SELECT table_name FROM information_schema.views "
                "WHERE table_schema = 'analytics'"))}
            if not found:
                pytest.skip("Views not built yet; run scripts/run_analytics.py")
            kpi = conn.execute(text(
                "SELECT items_revenue FROM analytics.v_executive_kpis")).scalar_one()
            monthly = conn.execute(text(
                "SELECT COALESCE(sum(items_revenue), 0) FROM analytics.v_monthly_sales"
            )).scalar_one()
            direct = conn.execute(text(
                "SELECT COALESCE(sum(items_revenue), 0) FROM core.fact_orders "
                "WHERE is_kpi_order AND order_purchase_timestamp IS NOT NULL")).scalar_one()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    assert set(VIEWS) <= found
    assert monthly == direct
    assert kpi == direct