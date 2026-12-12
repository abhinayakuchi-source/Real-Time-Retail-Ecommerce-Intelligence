"""Print SQL-computed reference values for the Power BI measures (no slicers applied).

Run from the project root:  python scripts/powerbi_reference_values.py
In Power BI, put the matching measure on a card with NO slicers selected and compare.
Exit code 0 = success, 1 = failure. Every number comes from your database.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, dispose_engines, read_sql  # noqa: E402

# (DAX measure name, SQL returning one value)
REFERENCES = [
    ("Total Orders (All)", "SELECT count(*) FROM core.fact_orders"),
    ("KPI Orders", "SELECT count(*) FROM core.fact_orders WHERE is_kpi_order"),
    ("Items Revenue", "SELECT sum(items_revenue) FROM core.fact_orders WHERE is_kpi_order"),
    ("Freight Total", "SELECT sum(freight_total) FROM core.fact_orders WHERE is_kpi_order"),
    ("Orders With Items",
     "SELECT count(*) FROM core.fact_orders WHERE is_kpi_order AND items_count > 0"),
    ("Average Order Value",
     "SELECT sum(items_revenue) / NULLIF(count(*) FILTER (WHERE items_count > 0), 0) "
     "FROM core.fact_orders WHERE is_kpi_order"),
    ("Items Sold", "SELECT sum(items_count) FROM core.fact_orders WHERE is_kpi_order"),
    ("Cancellation Rate % (as fraction)",
     "SELECT count(*) FILTER (WHERE order_status = 'canceled')::numeric / count(*) "
     "FROM core.fact_orders"),
    ("Unique Customers",
     "SELECT count(DISTINCT customer_unique_id) FROM core.fact_orders WHERE is_kpi_order"),
    ("Repeat Customers", "SELECT count(*) FROM analytics.v_customer_orders WHERE orders > 1"),
    ("Delivered Orders",
     "SELECT count(*) FROM core.fact_orders "
     "WHERE is_kpi_order AND delivery_delay_days IS NOT NULL"),
    ("On-Time Orders",
     "SELECT count(*) FROM core.fact_orders WHERE is_kpi_order AND is_delivered_on_time"),
    ("On-Time Delivery % (as fraction)",
     "SELECT count(*) FILTER (WHERE is_delivered_on_time)::numeric "
     "/ NULLIF(count(*) FILTER (WHERE is_delivered_on_time IS NOT NULL), 0) "
     "FROM core.fact_orders WHERE is_kpi_order"),
    ("Average Delivery Days",
     "SELECT avg(delivery_days) FROM core.fact_orders WHERE is_kpi_order"),
    ("Average Delay Days",
     "SELECT avg(delivery_delay_days) FROM core.fact_orders WHERE is_kpi_order"),
    ("Average Review Score",
     "SELECT avg(review_score) FROM core.fact_orders WHERE is_kpi_order"),
    ("Reviewed Orders",
     "SELECT count(*) FROM core.fact_orders WHERE is_kpi_order AND review_score IS NOT NULL"),
    ("Low Review Share % (as fraction)",
     "SELECT count(*) FILTER (WHERE review_score <= 2)::numeric "
     "/ NULLIF(count(review_score), 0) FROM core.fact_orders WHERE is_kpi_order"),
    ("Item Revenue",
     "SELECT sum(price) FROM core.fact_order_items WHERE is_kpi_order"),
    ("Active Sellers",
     "SELECT count(DISTINCT seller_id) FROM core.fact_order_items WHERE is_kpi_order"),
    ("Payment Value",
     "SELECT sum(p.payment_value) FROM core.fact_payments p "
     "JOIN core.fact_orders o ON o.order_id = p.order_id WHERE o.is_kpi_order"),
    ("Average Installments",
     "SELECT avg(p.payment_installments) FROM core.fact_payments p "
     "JOIN core.fact_orders o ON o.order_id = p.order_id WHERE o.is_kpi_order"),
    ("Scored Customers (RFM)", "SELECT count(*) FROM analytics.customer_rfm"),
    ("Average Recency Days (RFM)", "SELECT avg(recency_days) FROM analytics.customer_rfm"),
    ("RFM Revenue", "SELECT sum(monetary) FROM analytics.customer_rfm"),
    ("Forecast Revenue (sum of forecast months)",
     "SELECT sum(value) FROM analytics.sales_forecast WHERE kind = 'forecast'"),
    ("Actual Revenue (Forecast Table)",
     "SELECT sum(value) FROM analytics.sales_forecast WHERE kind = 'actual'"),
    ("Anomaly Days (Orders)",
     "SELECT count(*) FROM analytics.daily_anomalies WHERE is_anomaly_orders"),
]


def main() -> int:
    failures = 0
    try:
        print(f"{'DAX measure (no slicers)':<46}{'SQL reference value':>24}")
        for name, sql in REFERENCES:
            try:
                value = read_sql(sql).iloc[0, 0]
                shown = "NULL" if value is None or value != value else f"{float(value):,.4f}"
            except DatabaseError as exc:
                failures += 1
                shown = f"unavailable ({str(exc)[:40]})"
            print(f"{name:<46}{shown:>24}")
    except ConfigError as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    if failures:
        print(f"\n{failures} reference(s) unavailable; run the earlier module scripts that "
              "build those tables.")
    print("\n[OK] Reference values printed. Compare each with the Power BI card.")
    return 0


if __name__ == "__main__":
    sys.exit(main())