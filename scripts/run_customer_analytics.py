"""RFM, K-Means, cohort retention and CLV from the loaded data.

Run from the project root:
  python scripts/run_customer_analytics.py
  python scripts/run_customer_analytics.py --lifetime-years 3

Writes analytics.customer_rfm, docs/cohort_retention.csv, docs/figures/cohort_retention.png.
Exit code 0 = success, 1 = failure. All printed numbers come from your database.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.analytics.clv import observed_clv_by, simple_projected_clv  # noqa: E402
from src.analytics.rfm import SEGMENT_ORDER, build_rfm, kmeans_clusters  # noqa: E402
from src.common.db import (  # noqa: E402
    DatabaseError, connection_scope, dispose_engines, get_engine, read_sql,
)
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("run_customer_analytics")
COHORT_SQL = ROOT / "sql" / "analytics" / "040_cohorts.sql"
DOCS = ROOT / "docs"


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    parser = argparse.ArgumentParser(description="Customer analytics")
    parser.add_argument("--lifetime-years", type=float, default=2.0,
                        help="ASSUMED customer lifetime for projected CLV (default 2)")
    args = parser.parse_args()
    try:
        if not COHORT_SQL.is_file():
            raise FileNotFoundError(f"Missing {COHORT_SQL}")
        (DOCS / "figures").mkdir(parents=True, exist_ok=True)
        with connection_scope() as conn:
            conn.exec_driver_sql(COHORT_SQL.read_text(encoding="utf-8"))

        customers = read_sql(
            "SELECT customer_unique_id, orders, first_purchase, last_purchase, "
            "items_revenue::float8 AS items_revenue FROM analytics.v_customer_orders")
        rfm = build_rfm(customers)

        section("Population")
        print(f"customers in v_customer_orders : {len(customers):,}")
        print(f"excluded (no item revenue)     : {len(customers) - len(rfm):,}")
        print(f"customers scored               : {len(rfm):,}")
        print(f"snapshot date (max purchase+1) : {rfm['snapshot_date'].iloc[0]}")
        print(f"share with 2+ orders           : {100 * (rfm['frequency'] > 1).mean():.2f}%")

        section("RFM segments (rule-based)")
        seg = observed_clv_by(rfm, "rfm_segment")
        print(seg.reindex([s for s in SEGMENT_ORDER if s in seg.index]))

        labels, ktable = kmeans_clusters(rfm)
        rfm["kmeans_cluster"] = labels
        section("K-Means: silhouette by k (best k is the highest)")
        print(ktable.round(4).to_string(index=False))
        section("K-Means cluster profile")
        print(rfm.groupby("kmeans_cluster").agg(
            customers=("customer_unique_id", "count"),
            mean_recency_days=("recency_days", "mean"),
            mean_frequency=("frequency", "mean"),
            mean_monetary=("monetary", "mean")).round(2))

        rfm.to_sql("customer_rfm", get_engine(), schema="analytics", if_exists="replace",
                   index=False, method="multi", chunksize=5000)
        with connection_scope() as conn:
            n = conn.exec_driver_sql("SELECT count(*) FROM analytics.customer_rfm").scalar()
        if n != len(rfm):
            raise DatabaseError(f"customer_rfm has {n} rows but {len(rfm)} were written")
        print(f"\nWrote {n:,} rows to analytics.customer_rfm")

        section("CLV")
        print("Observed revenue per customer (data):")
        print(f"  mean   : {rfm['monetary'].mean():.2f}")
        print(f"  median : {rfm['monetary'].median():.2f}")
        days = (pd.to_datetime(customers["last_purchase"]).max()
                - pd.to_datetime(customers["first_purchase"]).min()).days + 1
        proj = simple_projected_clv(float(rfm["monetary"].sum()), int(rfm["frequency"].sum()),
                                    len(rfm), int(days), args.lifetime_years)
        print(f"Projected CLV (ASSUMPTION: lifetime = {args.lifetime_years} years; "
              "not a finding):")
        for key, value in proj.items():
            print(f"  {key:<30}: {value:.2f}")

        cohort = read_sql("SELECT cohort_month, month_index, retention_pct, cohort_size "
                          "FROM analytics.v_cohort_retention ORDER BY 1, 2")
        pivot = cohort.pivot(index="cohort_month", columns="month_index", values="retention_pct")
        pivot.to_csv(DOCS / "cohort_retention.csv")
        section("Cohort retention % (first 6 month indexes, first 8 cohorts)")
        print(pivot.iloc[:8, :7])

        view = pivot.iloc[:, :13]
        fig, ax = plt.subplots(figsize=(10, 7))
        im = ax.imshow(view.fillna(0).values, aspect="auto")
        ax.set_xticks(range(view.shape[1]), [str(c) for c in view.columns])
        ax.set_yticks(range(view.shape[0]), [str(i)[:7] for i in view.index])
        ax.set_xlabel("Months since first purchase")
        ax.set_ylabel("Cohort (first purchase month)")
        ax.set_title("Retention % by cohort (blank cells are shown as 0; later cohorts have "
                     "less history)")
        fig.colorbar(im, label="% of cohort active")
        fig.tight_layout()
        fig.savefig(DOCS / "figures" / "cohort_retention.png", dpi=120)
        plt.close(fig)
        print(f"\nSaved {DOCS / 'cohort_retention.csv'} and figures/cohort_retention.png")
    except (ConfigError, DatabaseError, FileNotFoundError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("[OK] Customer analytics complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())