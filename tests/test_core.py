from pathlib import Path
import re
import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.common.db import DatabaseError, connection_scope, dispose_engines

SQL = (Path(__file__).resolve().parents[1] / "sql" / "transforms" / "020_core.sql").read_text(
    encoding="utf-8")

CORE_TABLES = [
    "dim_date", "dim_customers", "dim_products", "dim_sellers", "dim_geolocation",
    "fact_orders", "fact_order_items", "fact_payments", "fact_reviews",
    "fact_marketing_funnel",
]


def test_sql_defines_all_ten_core_tables():
    for table in CORE_TABLES:
        assert f"CREATE TABLE core.{table} AS" in SQL, table


def test_every_core_table_has_primary_key():
    assert SQL.count("ADD PRIMARY KEY") == 10


def test_kpi_rule_defined_in_the_two_fact_tables_only():
    assert SQL.count("NOT IN ('canceled', 'unavailable')") == 2


def test_no_source_typos_in_core():
    assert "lenght" not in SQL


@pytest.mark.integration
def test_core_tables_exist():
    try:
        with connection_scope() as conn:
            tables = {r[0] for r in conn.execute(text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'core'"
            ))}
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    if not tables:
        pytest.skip("Core not built yet; run scripts/run_core.py")
    assert set(CORE_TABLES) <= tables


@pytest.mark.integration
def test_revenue_has_no_double_counting():
    try:
        with connection_scope() as conn:
            exists = conn.execute(text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'core' AND table_name = 'fact_orders'"
            )).scalar_one()
            if not exists:
                pytest.skip("Core not built yet; run scripts/run_core.py")
            diff = conn.execute(text(
                "SELECT (SELECT COALESCE(sum(items_revenue), 0) FROM core.fact_orders) "
                "- (SELECT COALESCE(sum(price), 0) FROM core.fact_order_items)"
            )).scalar_one()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    assert diff == 0
    def test_core_drops_cascade_so_dependent_views_do_not_block_rebuild():
     drops = re.findall(r"DROP TABLE IF EXISTS core\.\w+[^;]*;", SQL)
     assert len(drops) == 10
     assert all("CASCADE" in d for d in drops)