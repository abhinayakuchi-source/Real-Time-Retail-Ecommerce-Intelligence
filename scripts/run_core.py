"""Rebuild the core star schema from staging, then run reconciliation checks.

Run from the project root:  python scripts/run_core.py
Exit code 0 = success, 1 = failure (an 'error' check failed or the build failed).
Checks marked 'warn' report data conditions (e.g. orphan keys) without failing.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, connection_scope, dispose_engines  # noqa: E402
from src.common.logger import get_logger  # noqa: E402
from src.etl.load import finish_run, record_validation, start_run  # noqa: E402

logger = get_logger("run_core")
SQL_FILE = ROOT / "sql" / "transforms" / "020_core.sql"

CORE_TABLES = [
    "dim_date", "dim_customers", "dim_products", "dim_sellers", "dim_geolocation",
    "fact_orders", "fact_order_items", "fact_payments", "fact_reviews",
    "fact_marketing_funnel",
]

# (table, check name, SQL returning one number that should equal 0, severity)
CHECKS = [
    ("fact_orders", "row_count_matches_staging",
     "SELECT (SELECT count(*) FROM core.fact_orders) - (SELECT count(*) FROM staging.stg_orders)",
     "error"),
    ("fact_order_items", "row_count_matches_staging",
     "SELECT (SELECT count(*) FROM core.fact_order_items) "
     "- (SELECT count(*) FROM staging.stg_order_items)",
     "error"),
    ("fact_orders", "items_revenue_reconciles_to_items",
     "SELECT (SELECT COALESCE(sum(items_revenue), 0) FROM core.fact_orders) "
     "- (SELECT COALESCE(sum(price), 0) FROM core.fact_order_items)",
     "error"),
    ("fact_orders", "payment_total_reconciles_to_payments",
     "SELECT (SELECT COALESCE(sum(payment_total), 0) FROM core.fact_orders) "
     "- (SELECT COALESCE(sum(payment_value), 0) FROM core.fact_payments)",
     "error"),
    ("fact_orders", "purchase_date_exists_in_dim_date",
     "SELECT count(*) FROM core.fact_orders o "
     "LEFT JOIN core.dim_date d ON d.date_key = o.purchase_date_key "
     "WHERE o.purchase_date_key IS NOT NULL AND d.date_key IS NULL",
     "error"),
    ("fact_orders", "orders_without_customer",
     "SELECT count(*) FROM core.fact_orders WHERE customer_unique_id IS NULL",
     "warn"),
    ("fact_order_items", "items_without_order",
     "SELECT count(*) FROM core.fact_order_items i "
     "LEFT JOIN core.fact_orders o ON o.order_id = i.order_id WHERE o.order_id IS NULL",
     "warn"),
    ("fact_order_items", "items_without_product",
     "SELECT count(*) FROM core.fact_order_items i "
     "LEFT JOIN core.dim_products p ON p.product_id = i.product_id WHERE p.product_id IS NULL",
     "warn"),
    ("fact_order_items", "items_without_seller",
     "SELECT count(*) FROM core.fact_order_items i "
     "LEFT JOIN core.dim_sellers s ON s.seller_id = i.seller_id WHERE s.seller_id IS NULL",
     "warn"),
    ("fact_payments", "payments_without_order",
     "SELECT count(*) FROM core.fact_payments p "
     "LEFT JOIN core.fact_orders o ON o.order_id = p.order_id WHERE o.order_id IS NULL",
     "warn"),
    ("fact_reviews", "reviews_without_order",
     "SELECT count(*) FROM core.fact_reviews r "
     "LEFT JOIN core.fact_orders o ON o.order_id = r.order_id WHERE o.order_id IS NULL",
     "warn"),
    ("fact_marketing_funnel", "closed_deals_without_mql",
     "SELECT count(*) FROM staging.stg_closed_deals d "
     "LEFT JOIN staging.stg_marketing_qualified_leads l ON l.mql_id = d.mql_id "
     "WHERE l.mql_id IS NULL",
     "warn"),
]


def main() -> int:
    run_id = None
    error_failures = 0
    try:
        if not SQL_FILE.is_file():
            raise FileNotFoundError(f"Missing {SQL_FILE}")
        run_id = start_run("run_core")
        view_files = [ROOT / "sql" / "analytics" / name
                      for name in ("030_views.sql", "040_cohorts.sql")]
        with connection_scope() as conn:  # one transaction: all tables and views, or none
            conn.exec_driver_sql(SQL_FILE.read_text(encoding="utf-8"))
            # The rebuild drops analytics views that depend on core tables, so recreate them
            # here in the same transaction. A failure rolls everything back.
            for view_file in view_files:
                if view_file.is_file():
                    conn.exec_driver_sql(view_file.read_text(encoding="utf-8"))

        total = 0
        print(f"{'Core table':<26}{'Rows':>12}")
        with connection_scope() as conn:
            for table in CORE_TABLES:
                n = conn.execute(text(f"SELECT count(*) FROM core.{table}")).scalar_one()
                total += n
                print(f"{table:<26}{n:>12,}")

        print(f"\n{'Check':<58}{'Value':>14}  Result")
        for table, name, sql, severity in CHECKS:
            with connection_scope() as conn:
                value = conn.execute(text(sql)).scalar_one()
            passed = value == 0
            if passed:
                label = "PASS"
            elif severity == "error":
                label = "FAIL"
                error_failures += 1
            else:
                label = "WARN"
            print(f"{table + '.' + name:<58}{str(value):>14}  {label}")
            record_validation(run_id, table, name, passed, f"value={value} severity={severity}")

        finish_run(run_id, "failed" if error_failures else "success", total, total,
                   f"{error_failures} error check(s) failed" if error_failures else None)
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

    if error_failures:
        print(f"\n[FAIL] {error_failures} reconciliation check(s) failed.")
        return 1
    print("\n[OK] Core layer built")
    return 0


if __name__ == "__main__":
    sys.exit(main())