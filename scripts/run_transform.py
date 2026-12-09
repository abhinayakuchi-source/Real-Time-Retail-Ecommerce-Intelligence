"""Rebuild the staging layer from raw and print a raw-vs-staging row report.

Run from the project root:  python scripts/run_transform.py
Exit code 0 = success, 1 = failure.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, connection_scope, dispose_engines  # noqa: E402
from src.common.logger import get_logger  # noqa: E402
from src.etl.load import finish_run, start_run  # noqa: E402

logger = get_logger("run_transform")
SQL_FILE = ROOT / "sql" / "transforms" / "010_staging.sql"

# (raw table, staging table, note)
PAIRS = [
    ("olist_customers", "stg_customers", ""),
    ("olist_geolocation", "stg_geolocation", "aggregated to 1 row per zip prefix"),
    ("olist_orders", "stg_orders", ""),
    ("olist_order_items", "stg_order_items", ""),
    ("olist_order_payments", "stg_order_payments", ""),
    ("olist_order_reviews", "stg_order_reviews", ""),
    ("olist_products", "stg_products", ""),
    ("olist_sellers", "stg_sellers", ""),
    ("product_category_name_translation", "stg_product_category_name_translation", ""),
    ("olist_marketing_qualified_leads", "stg_marketing_qualified_leads", ""),
    ("olist_closed_deals", "stg_closed_deals", ""),
]


def count_rows(conn, schema: str, table: str) -> int:
    # Names come from the fixed PAIRS list above, never from user input.
    return conn.execute(text(f"SELECT count(*) FROM {schema}.{table}")).scalar_one()


def main() -> int:
    run_id = None
    try:
        if not SQL_FILE.is_file():
            raise FileNotFoundError(f"Missing {SQL_FILE}")
        run_id = start_run("run_transform_staging")
        sql = SQL_FILE.read_text(encoding="utf-8")
        with connection_scope() as conn:  # one transaction: all tables or none
            conn.exec_driver_sql(sql)
        total_in = total_out = 0
        print(f"{'Raw table':<36}{'Raw rows':>12}{'Staging':>12}{'Removed':>10}  Note")
        with connection_scope() as conn:
            for raw_t, stg_t, note in PAIRS:
                r = count_rows(conn, "raw", raw_t)
                s = count_rows(conn, "staging", stg_t)
                total_in += r
                total_out += s
                print(f"{raw_t:<36}{r:>12,}{s:>12,}{r - s:>10,}  {note}")
        finish_run(run_id, "success", total_in, total_out)
    except (ConfigError, DatabaseError, FileNotFoundError) as exc:
        print(f"[FAIL] {exc}")
        if run_id:
            try:
                finish_run(run_id, "failed", 0, 0, str(exc)[:500])
            except Exception:  # noqa: BLE001
                pass
        return 1
    finally:
        dispose_engines()
    print("\n[OK] Staging layer built")
    return 0


if __name__ == "__main__":
    sys.exit(main())