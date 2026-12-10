"""Exploratory data analysis on core/analytics. Prints a profile and saves figures.

Run from the project root:  python scripts/run_eda.py
Figures are written to docs/figures/. Exit code 0 = success, 1 = failure.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, dispose_engines, read_sql  # noqa: E402
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("run_eda")
FIG_DIR = ROOT / "docs" / "figures"

ORDERS_SQL = """
SELECT order_status, is_kpi_order, items_count,
       items_revenue::float8 AS items_revenue, payment_count,
       review_score, delivery_days::float8 AS delivery_days,
       delivery_delay_days, is_delivered_on_time, order_purchase_timestamp
FROM core.fact_orders
"""


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    try:
        FIG_DIR.mkdir(parents=True, exist_ok=True)
        orders = read_sql(ORDERS_SQL)
        kpi = orders[orders["is_kpi_order"]]

        section("Size")
        print(f"orders in core.fact_orders : {len(orders):,}")
        print(f"KPI orders                 : {len(kpi):,}")

        section("Missing values per column (nulls can be legitimate, e.g. undelivered orders)")
        nulls = orders.isna().sum()
        print(pd.DataFrame({"nulls": nulls, "pct": (100 * nulls / len(orders)).round(2)}))

        section("Order status counts")
        print(orders["order_status"].value_counts())

        section("Data-quality counts (KPI orders)")
        print(f"with no items              : {(kpi['items_count'] == 0).sum():,}")
        print(f"with no payment rows       : {(kpi['payment_count'] == 0).sum():,}")
        print(f"with no review score       : {kpi['review_score'].isna().sum():,}")

        section("Numeric summary (KPI orders)")
        print(kpi[["items_revenue", "delivery_days", "delivery_delay_days"]].describe().round(2))

        section("Review score distribution (KPI orders)")
        scores = kpi["review_score"].value_counts().sort_index()
        print(scores)

        section("Repeat customers (analytics.v_customer_orders)")
        cust = read_sql("SELECT orders FROM analytics.v_customer_orders")
        print(f"customers          : {len(cust):,}")
        print(f"with 2+ orders     : {(cust['orders'] > 1).sum():,} "
              f"({100 * (cust['orders'] > 1).mean():.2f}%)")
        print(cust["orders"].value_counts().sort_index().head(10).rename("customers"))

        monthly = read_sql("SELECT month_start, orders FROM analytics.v_monthly_sales "
                           "ORDER BY month_start")

        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(monthly["month_start"], monthly["orders"], marker="o", markersize=3)
        ax.set_title("KPI orders per month (core.fact_orders)")
        ax.set_xlabel("Month")
        ax.set_ylabel("Orders")
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(FIG_DIR / "eda_orders_per_month.png", dpi=120)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(6, 4))
        ax.bar(scores.index.astype(int).astype(str), scores.values)
        ax.set_title("Review score distribution (KPI orders)")
        ax.set_xlabel("Review score")
        ax.set_ylabel("Orders")
        fig.tight_layout()
        fig.savefig(FIG_DIR / "eda_review_scores.png", dpi=120)
        plt.close(fig)

        days = kpi["delivery_days"].dropna()
        cap = days.quantile(0.99)
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.hist(days[days <= cap], bins=50)
        ax.set_title("Delivery days, purchase to customer (shown up to the 99th percentile)")
        ax.set_xlabel("Days")
        ax.set_ylabel("Orders")
        fig.tight_layout()
        fig.savefig(FIG_DIR / "eda_delivery_days.png", dpi=120)
        plt.close(fig)
        print(f"\nFigures saved to {FIG_DIR}")
    except (ConfigError, DatabaseError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("[OK] EDA complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())