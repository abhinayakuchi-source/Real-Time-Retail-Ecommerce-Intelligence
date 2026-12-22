"""Delivery analysis, monthly revenue forecast and daily anomaly detection.

Run from the project root:
  python scripts/run_forecast_anomaly.py
  python scripts/run_forecast_anomaly.py --holdout 4 --horizon 3 --min-orders 100

Writes analytics.sales_forecast and analytics.daily_anomalies plus two figures in docs/figures.
Exit code 0 = success, 1 = failure. All printed numbers come from your database.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.analytics.anomaly import robust_zscores  # noqa: E402
from src.analytics.delivery import bucket_summary, state_summary  # noqa: E402
from src.analytics.forecasting import (  # noqa: E402
    CANDIDATES, backtest, forecast_future, longest_consecutive_run, to_monthly_series,
)
from src.common.db import DatabaseError, dispose_engines, get_engine, read_sql  # noqa: E402
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("run_forecast_anomaly")
FIG_DIR = ROOT / "docs" / "figures"

DELIVERY_SQL = """
SELECT o.delivery_delay_days, o.delivery_days::float8 AS delivery_days, o.review_score,
       COALESCE(c.customer_state, 'unknown') AS customer_state
FROM core.fact_orders o
LEFT JOIN core.dim_customers c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_kpi_order AND o.order_delivered_customer_date IS NOT NULL
  AND o.is_delivered_on_time IS NOT NULL
"""
MONTHLY_SQL = ("SELECT month_start, orders, items_revenue::float8 AS items_revenue "
               "FROM analytics.v_monthly_sales ORDER BY month_start")
DAILY_SQL = """
SELECT order_purchase_timestamp::date AS order_date, count(*) AS orders,
       COALESCE(sum(items_revenue), 0)::float8 AS revenue
FROM core.fact_orders
WHERE is_kpi_order AND order_purchase_timestamp IS NOT NULL
GROUP BY 1 ORDER BY 1
"""


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    parser = argparse.ArgumentParser(description="Delivery, forecast, anomalies")
    parser.add_argument("--holdout", type=int, default=6, help="months held out for backtest")
    parser.add_argument("--horizon", type=int, default=3, help="months to forecast")
    parser.add_argument("--min-orders", type=int, default=100,
                        help="a month needs at least this many orders to be used")
    parser.add_argument("--window", type=int, default=28, help="anomaly rolling window (days)")
    parser.add_argument("--threshold", type=float, default=3.5, help="|robust z| threshold")
    args = parser.parse_args()

    try:
        FIG_DIR.mkdir(parents=True, exist_ok=True)

        # ---------- delivery ----------
        deliv = read_sql(DELIVERY_SQL)
        section("Delivery: orders by lateness (KPI orders with a delivery date)")
        print(bucket_summary(deliv))
        section("Delivery by customer state (states with 100+ delivered orders), slowest first")
        print(state_summary(deliv).head(10))

        # ---------- monthly series ----------
        monthly = read_sql(MONTHLY_SQL)
        monthly["month_start"] = pd.to_datetime(monthly["month_start"])
        daily = read_sql(DAILY_SQL)
        daily["order_date"] = pd.to_datetime(daily["order_date"])

        before = len(monthly)
        monthly = longest_consecutive_run(monthly, "month_start", "orders", args.min_orders)
        dropped = before - len(monthly)
        last_day = daily["order_date"].max()
        last_month = monthly["month_start"].max()
        partial = last_day < last_month + pd.offsets.MonthEnd(0)
        if partial:
            monthly = monthly[monthly["month_start"] < last_month]
        series = to_monthly_series(monthly, "month_start", "items_revenue")

        section("Series used for forecasting")
        print(f"months                : {len(series)} ({series.index[0]:%Y-%m} to "
              f"{series.index[-1]:%Y-%m})")
        print(f"months dropped (below --min-orders or outside the longest unbroken run): {dropped}")
        print(f"excluded trailing partial month : {'yes' if partial else 'no'}")
        print("Limitation: fewer than ~3 years of history, so yearly seasonality is not modelled.")

        bt = backtest(series, args.holdout)
        section(f"Backtest on the last {args.holdout} months (items_revenue; lower MAE is better)")
        print(bt.round(2).to_string(index=False))
        best = bt.iloc[0]["model"]
        print(f"\nBest by MAE: {best}")
        if best == "naive_last_value":
            print("No ARIMA candidate beat the naive baseline on this holdout. "
                  "Treat the forecast as low-information.")

        fut = forecast_future(series, args.horizon, best)
        section(f"Forecast, next {args.horizon} months (MODEL OUTPUT, not observed data)")
        print(fut.round({"value": 2, "lower_95": 2, "upper_95": 2}).to_string(index=False))

        now = datetime.now().replace(microsecond=0)
        actual = pd.DataFrame({"month_start": series.index, "value": series.values,
                               "lower_95": float("nan"), "upper_95": float("nan"),
                               "kind": "actual", "model": ""})
        fc_rows = fut.assign(kind="forecast", model=best)
        out = pd.concat([actual, fc_rows], ignore_index=True)
        out["metric"] = "items_revenue"
        out["generated_at"] = now
        out.to_sql("sales_forecast", get_engine(), schema="analytics", if_exists="replace",
                   index=False)

        # ---------- anomalies ----------
        start = series.index[0]
        end = series.index[-1] + pd.offsets.MonthEnd(0)
        days = pd.date_range(start, end, freq="D")
        d = daily.set_index("order_date").reindex(days).fillna(0.0)
        a_orders = robust_zscores(d["orders"], args.window, threshold=args.threshold)
        a_rev = robust_zscores(d["revenue"], args.window, threshold=args.threshold)
        res = pd.DataFrame({
            "order_date": days, "orders": d["orders"].values, "revenue": d["revenue"].values,
            "robust_z_orders": a_orders["robust_z"].values,
            "is_anomaly_orders": a_orders["is_anomaly"].values,
            "direction_orders": a_orders["direction"].values,
            "robust_z_revenue": a_rev["robust_z"].values,
            "is_anomaly_revenue": a_rev["is_anomaly"].values,
            "direction_revenue": a_rev["direction"].values,
        })
        res.to_sql("daily_anomalies", get_engine(), schema="analytics", if_exists="replace",
                   index=False)

        section(f"Anomalies (|robust z| > {args.threshold}, {args.window}-day trailing window)")
        print(f"days analysed         : {len(res):,} ({days[0]:%Y-%m-%d} to {days[-1]:%Y-%m-%d})")
        print(f"flagged on orders     : {int(res['is_anomaly_orders'].sum())}")
        print(f"flagged on revenue    : {int(res['is_anomaly_revenue'].sum())}")
        flagged = res[res["is_anomaly_orders"]].copy()
        if not flagged.empty:
            print("\nFlagged days by orders (check each date before assigning a cause):")
            print(flagged[["order_date", "orders", "robust_z_orders", "direction_orders"]]
                  .round({"robust_z_orders": 2}).head(15).to_string(index=False))

        # ---------- figures ----------
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(series.index, series.values, marker="o", markersize=3, label="actual")
        ax.plot(fut["month_start"], fut["value"], marker="o", markersize=3,
                linestyle="--", label=f"forecast ({best})")
        if fut["lower_95"].notna().all():
            ax.fill_between(fut["month_start"], fut["lower_95"], fut["upper_95"], alpha=0.2,
                            label="95% interval")
        ax.set_title("Monthly items revenue: actual and model forecast")
        ax.set_ylabel("Revenue (BRL, sum of item price)")
        ax.legend()
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(FIG_DIR / "forecast_revenue.png", dpi=120)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(res["order_date"], res["orders"], linewidth=0.8)
        ax.scatter(flagged["order_date"], flagged["orders"], color="red", s=18, label="flagged")
        ax.set_title("Daily KPI orders with statistical anomaly flags")
        ax.set_ylabel("Orders")
        ax.legend()
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(FIG_DIR / "anomalies_daily_orders.png", dpi=120)
        plt.close(fig)
        print(f"\nFigures saved to {FIG_DIR}")
    except (ConfigError, DatabaseError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("[OK] Forecast and anomaly analysis complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())