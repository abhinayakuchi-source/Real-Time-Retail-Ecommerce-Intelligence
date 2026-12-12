"""Export analytics data to an Excel workbook with formula-driven analysis.

Run from the project root:  python scripts/export_excel.py
Output: excel/retail_intelligence.xlsx (override with --out). Exit code 0 = success, 1 = failure.
Close the workbook in Excel before re-running, or Windows will block the save.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import ConfigError, get_settings  # noqa: E402
from src.analytics.excel_report import build_workbook  # noqa: E402
from src.common.db import DatabaseError, dispose_engines, read_sql  # noqa: E402
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("export_excel")

MONTHLY_SQL = """
SELECT date_trunc('month', order_purchase_timestamp)::date AS month_start,
       count(*)                                            AS kpi_orders,
       count(*) FILTER (WHERE items_count > 0)             AS orders_with_items,
       COALESCE(sum(items_revenue), 0)::float8             AS items_revenue,
       COALESCE(sum(freight_total), 0)::float8             AS freight_total
FROM core.fact_orders
WHERE is_kpi_order AND order_purchase_timestamp IS NOT NULL
GROUP BY 1 ORDER BY 1
"""
CATEGORY_SQL = """
SELECT product_category, orders, items_sold, items_revenue::float8 AS items_revenue,
       freight_total::float8 AS freight_total, avg_item_price::float8 AS avg_item_price
FROM analytics.v_sales_by_category
"""
STATE_SQL = """
SELECT customer_state, orders, unique_customers, items_revenue::float8 AS items_revenue,
       freight_total::float8 AS freight_total
FROM analytics.v_sales_by_state
"""
ORDERS_SQL = """
SELECT o.order_id,
       date_trunc('month', o.order_purchase_timestamp)::date AS purchase_month,
       o.order_status,
       COALESCE(c.customer_state, 'unknown')                 AS customer_state,
       CASE WHEN o.is_kpi_order THEN 'Yes' ELSE 'No' END     AS is_kpi_order,
       o.items_revenue::float8                               AS items_revenue,
       o.freight_total::float8                               AS freight_total,
       o.review_score,
       o.delivery_days::float8                               AS delivery_days,
       o.delivery_delay_days,
       CASE o.is_delivered_on_time WHEN TRUE THEN 'Yes' WHEN FALSE THEN 'No' END
                                                             AS is_delivered_on_time
FROM core.fact_orders o
LEFT JOIN core.dim_customers c ON c.customer_unique_id = o.customer_unique_id
WHERE o.order_purchase_timestamp IS NOT NULL
ORDER BY o.order_purchase_timestamp, o.order_id
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Excel workbook")
    parser.add_argument("--out", default=str(ROOT / "excel" / "retail_intelligence.xlsx"))
    args = parser.parse_args()
    out = Path(args.out)
    try:
        settings = get_settings()
        monthly, category = read_sql(MONTHLY_SQL), read_sql(CATEGORY_SQL)
        state, orders = read_sql(STATE_SQL), read_sql(ORDERS_SQL)
        print(f"monthly rows  : {len(monthly):,}")
        print(f"category rows : {len(category):,}")
        print(f"state rows    : {len(state):,}")
        print(f"order rows    : {len(orders):,}")
        kpi = read_sql("SELECT items_revenue::float8 AS r FROM analytics.v_executive_kpis").iloc[0, 0]
        mine = float(monthly["items_revenue"].sum())
        print(f"revenue, monthly sheet : {mine:,.2f}")
        print(f"revenue, v_executive_kpis : {kpi:,.2f}  (difference {mine - kpi:,.2f}, expect 0)")

        wb = build_workbook(monthly, category, state, orders, datetime.now(), settings.db_name)
        out.parent.mkdir(parents=True, exist_ok=True)
        wb.save(out)
    except (ConfigError, DatabaseError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    except PermissionError:
        print(f"[FAIL] Cannot write {out}. Close it in Excel and rerun.")
        return 1
    finally:
        dispose_engines()
    print(f"\nSaved {out}")
    print("[OK] Excel export complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())