from pathlib import Path

import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.common.db import DatabaseError, connection_scope, dispose_engines

SQL = (Path(__file__).resolve().parents[1] / "sql" / "transforms" / "010_staging.sql").read_text(
    encoding="utf-8")

EXPECTED_TABLES = [
    "stg_customers", "stg_geolocation", "stg_orders", "stg_order_items",
    "stg_order_payments", "stg_order_reviews", "stg_products", "stg_sellers",
    "stg_product_category_name_translation", "stg_marketing_qualified_leads",
    "stg_closed_deals",
]


def test_sql_defines_all_eleven_staging_tables():
    for table in EXPECTED_TABLES:
        assert f"CREATE TABLE staging.{table} AS" in SQL, table


def test_every_staging_table_has_primary_key():
    assert SQL.count("ADD PRIMARY KEY") == 11


def test_typo_columns_renamed():
    assert "AS product_name_length" in SQL
    assert "AS product_description_length" in SQL
    assert "AS product_name_lenght" not in SQL


@pytest.mark.integration
def test_staging_tables_exist_and_typo_is_fixed():
    try:
        with connection_scope() as conn:
            tables = {r[0] for r in conn.execute(text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'staging'"
            ))}
            cols = {r[0] for r in conn.execute(text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'staging' AND table_name = 'stg_products'"
            ))}
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    if not tables:
        pytest.skip("Staging not built yet; run scripts/run_transform.py")
    assert set(EXPECTED_TABLES) <= tables
    assert "product_name_length" in cols and "product_name_lenght" not in cols


@pytest.mark.integration
def test_staging_never_has_more_rows_than_raw():
    pairs = [("olist_customers", "stg_customers"), ("olist_orders", "stg_orders"),
             ("olist_order_items", "stg_order_items"),
             ("olist_order_payments", "stg_order_payments"),
             ("olist_order_reviews", "stg_order_reviews")]
    try:
        with connection_scope() as conn:
            exists = conn.execute(text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'staging' AND table_name = 'stg_orders'"
            )).scalar_one()
            if not exists:
                pytest.skip("Staging not built yet; run scripts/run_transform.py")
            for raw_t, stg_t in pairs:
                r = conn.execute(text(f"SELECT count(*) FROM raw.{raw_t}")).scalar_one()
                s = conn.execute(text(f"SELECT count(*) FROM staging.{stg_t}")).scalar_one()
                assert s <= r, f"{stg_t} has more rows than {raw_t}"
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()