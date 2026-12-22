"""Generate docs/results_summary.md: measured results straight from the database.

Run from the project root:  python scripts/generate_results_summary.py
Every number is computed at run time. Quote this file in the README; never type numbers
from memory. A section whose source is missing says which script to run.
Exit code 0 = success, 1 = failure.
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, dispose_engines, read_sql  # noqa: E402
from src.common.reporting import markdown_table, section  # noqa: E402

OUT = ROOT / "docs" / "results_summary.md"

PAIRS = [("olist_customers", "stg_customers"), ("olist_geolocation", "stg_geolocation"),
         ("olist_orders", "stg_orders"), ("olist_order_items", "stg_order_items"),
         ("olist_order_payments", "stg_order_payments"),
         ("olist_order_reviews", "stg_order_reviews"), ("olist_products", "stg_products"),
         ("olist_sellers", "stg_sellers"),
         ("product_category_name_translation", "stg_product_category_name_translation"),
         ("olist_marketing_qualified_leads", "stg_marketing_qualified_leads"),
         ("olist_closed_deals", "stg_closed_deals")]

KPI_SQL = """SELECT * FROM analytics.v_executive_kpis"""
CUSTOMER_SQL = """
SELECT count(*) AS customers,
       count(*) FILTER (WHERE orders > 1) AS customers_with_2plus_orders,
       round(100.0 * count(*) FILTER (WHERE orders > 1) / NULLIF(count(*), 0), 2)
           AS pct_with_2plus_orders
FROM analytics.v_customer_orders"""
QUALITY_SQL = """
SELECT count(*) FILTER (WHERE delivery_delay_days IS NOT NULL) AS delivered_kpi_orders,
       round(100.0 * count(*) FILTER (WHERE is_delivered_on_time)
             / NULLIF(count(*) FILTER (WHERE is_delivered_on_time IS NOT NULL), 0), 2)
           AS on_time_pct,
       round(avg(delivery_days), 2) AS avg_delivery_days,
       round(avg(review_score), 3) AS avg_review_score,
       round(100.0 * count(*) FILTER (WHERE review_score <= 2)
             / NULLIF(count(review_score), 0), 2) AS pct_low_reviews
FROM core.fact_orders WHERE is_kpi_order"""
RECON_SQL = """
SELECT 'fact_orders items_revenue minus fact_order_items price' AS check_name,
       (SELECT COALESCE(sum(items_revenue), 0) FROM core.fact_orders)
       - (SELECT COALESCE(sum(price), 0) FROM core.fact_order_items) AS difference
UNION ALL
SELECT 'fact_orders payment_total minus fact_payments payment_value',
       (SELECT COALESCE(sum(payment_total), 0) FROM core.fact_orders)
       - (SELECT COALESCE(sum(payment_value), 0) FROM core.fact_payments)
UNION ALL
SELECT 'v_monthly_sales revenue minus v_executive_kpis revenue',
       (SELECT COALESCE(sum(items_revenue), 0) FROM analytics.v_monthly_sales)
       - (SELECT items_revenue FROM analytics.v_executive_kpis)"""
CORE_CHECKS_SQL = """
SELECT table_name, check_name, passed, details FROM ops.validation_results
WHERE run_id = (SELECT max(run_id) FROM ops.etl_runs WHERE pipeline_name = 'run_core')
ORDER BY validation_id"""
RUNS_SQL = """SELECT run_id, pipeline_name, status, started_at, finished_at, rows_read, rows_written
FROM ops.etl_runs ORDER BY run_id DESC LIMIT 12"""
FORECAST_SQL = """SELECT model, min(month_start) AS first_forecast_month,
       max(month_start) AS last_forecast_month, max(generated_at) AS generated_at
FROM analytics.sales_forecast WHERE kind = 'forecast' GROUP BY model"""
SIM_SQL = """SELECT count(*) AS simulated_orders, min(generated_at) AS first_generated,
       max(generated_at) AS last_generated FROM sim.orders_simulated"""


def safe(sql: str, hint: str, params=None):
    try:
        return read_sql(sql, params), None
    except DatabaseError as exc:
        return None, f"_Unavailable ({str(exc)[:80]}). {hint}_"


def block(title, sql, hint, transpose=False):
    df, err = safe(sql, hint)
    if err:
        return section(title, [err])
    if transpose and len(df) == 1:
        df = pd.DataFrame({"metric": df.columns, "value": df.iloc[0].astype(object).values})
    return section(title, [markdown_table(df)])


def volume_block():
    rows = []
    for raw_t, stg_t in PAIRS:
        try:
            r = int(read_sql(f"SELECT count(*) AS n FROM raw.{raw_t}").iloc[0, 0])
            s = int(read_sql(f"SELECT count(*) AS n FROM staging.{stg_t}").iloc[0, 0])
        except DatabaseError as exc:
            return section("Data volume and de-duplication",
                           [f"_Unavailable ({str(exc)[:80]}). Run load_raw.py and run_transform.py._"])
        rows.append({"raw table": raw_t, "raw rows": r, "staging rows": s, "removed": r - s})
    note = ("Geolocation is aggregated to one row per zip prefix, so its drop is expected. "
            "For the other tables, 'removed' is the number of duplicate source rows.")
    return section("Data volume and de-duplication", [markdown_table(pd.DataFrame(rows)), "", note])


def main() -> int:
    try:
        parts = [
            "# Results Summary\n",
            f"_Generated by `scripts/generate_results_summary.py` on {datetime.now():%Y-%m-%d %H:%M}. "
            "Every number below was computed from the database at that time. Do not edit by hand. "
            "Hypothesis test results are in `docs/hypothesis_results.md`._\n",
            "Revenue = sum of item price (BRL). KPI orders exclude canceled and unavailable. "
            "The customer is `customer_unique_id`.\n",
            volume_block(),
            block("Headline KPIs", KPI_SQL, "Run scripts/run_analytics.py.", transpose=True),
            block("Customers and repeat purchasing", CUSTOMER_SQL,
                  "Run scripts/run_analytics.py.", transpose=True),
            block("Delivery and reviews (KPI orders)", QUALITY_SQL,
                  "Run scripts/run_core.py.", transpose=True),
            block("Reconciliation (differences should be 0)", RECON_SQL,
                  "Run scripts/run_core.py and run_analytics.py."),
            block("Core build checks (latest run_core; failed rows are data conditions)",
                  CORE_CHECKS_SQL, "Run scripts/run_core.py."),
            block("Forecast metadata (model output, not observed data)", FORECAST_SQL,
                  "Run scripts/run_forecast_anomaly.py."),
            block("Recent pipeline runs", RUNS_SQL, "Run any pipeline script."),
            block("SIMULATED data (synthetic, excluded from all results above)", SIM_SQL,
                  "Run scripts/run_ddl.py, then scripts/run_simulator.py."),
        ]
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(parts), encoding="utf-8")
        print(f"Written to {OUT}")
    except (ConfigError, DatabaseError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("[OK] Results summary generated")
    return 0


if __name__ == "__main__":
    sys.exit(main())