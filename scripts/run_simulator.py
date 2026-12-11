"""Generate SIMULATED orders into the sim schema, in timed micro-batches.

Run from the project root:
  python scripts/run_simulator.py                          5 batches x 20 orders, 2 s apart
  python scripts/run_simulator.py --batches 10 --orders-per-batch 50 --interval 1 --seed 42
  python scripts/run_simulator.py --reset                  delete all simulated rows, then exit
Ctrl+C stops cleanly. Exit code 0 = success, 1 = failure.
All rows are synthetic and flagged is_simulated = TRUE.
"""
import argparse
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import (  # noqa: E402
    DatabaseError, connection_scope, dispose_engines, read_sql,
)
from src.common.logger import get_logger  # noqa: E402
from src.etl.load import finish_run, start_run  # noqa: E402
from src.live.order_simulator import generate_orders  # noqa: E402

logger = get_logger("run_simulator")

TEMPLATES_SQL = """
SELECT product_id, seller_id, price::float8 AS price, freight_value::float8 AS freight_value
FROM core.fact_order_items
WHERE is_kpi_order AND price IS NOT NULL AND freight_value IS NOT NULL
  AND product_id IS NOT NULL AND seller_id IS NOT NULL
"""
PAYMENT_SQL = """
SELECT p.payment_type, count(*) AS n
FROM core.fact_payments p JOIN core.fact_orders o ON o.order_id = p.order_id
WHERE o.is_kpi_order AND p.payment_sequential = 1 AND p.payment_type IS NOT NULL
GROUP BY 1 ORDER BY 1
"""
ITEMS_SQL = """
SELECT items_count, count(*) AS n FROM core.fact_orders
WHERE is_kpi_order AND items_count BETWEEN 1 AND 3
GROUP BY 1 ORDER BY 1
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulated order generator")
    parser.add_argument("--batches", type=int, default=5)
    parser.add_argument("--orders-per-batch", type=int, default=20)
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between batches")
    parser.add_argument("--seed", type=int, default=None, help="fixed seed for repeatable values")
    parser.add_argument("--reset", action="store_true", help="delete simulated rows and exit")
    args = parser.parse_args()

    run_id = None
    batches_done = orders_done = 0
    try:
        if args.reset:
            with connection_scope() as conn:
                conn.exec_driver_sql("TRUNCATE sim.order_items_simulated, sim.orders_simulated")
            print("[OK] Simulated rows deleted (real data untouched)")
            return 0
        if not (1 <= args.batches <= 10_000 and 1 <= args.orders_per_batch <= 1_000
                and args.interval >= 0):
            raise ValueError("batches 1-10000, orders-per-batch 1-1000, interval >= 0")

        templates = read_sql(TEMPLATES_SQL)
        customers = read_sql("SELECT customer_unique_id FROM core.dim_customers"
                             )["customer_unique_id"].tolist()
        pay = read_sql(PAYMENT_SQL)
        cnt = read_sql(ITEMS_SQL)
        if templates.empty or not customers or pay.empty or cnt.empty:
            raise ValueError("Reference data missing; run run_transform.py and run_core.py first")

        rng = np.random.default_rng(args.seed)
        run_id = start_run("run_simulator")
        print("SIMULATED DATA: synthetic orders built from real item values; "
              "stored only in the sim schema.")
        print(f"{'Batch':<10}{'Orders':>8}{'Items':>8}{'Sim revenue':>14}  Status")
        try:
            for _ in range(args.batches):
                batch_id = uuid.uuid4().hex[:8]
                orders, items = generate_orders(
                    templates, customers, pay["payment_type"].tolist(), pay["n"].tolist(),
                    cnt["items_count"].astype(int).tolist(), cnt["n"].tolist(),
                    args.orders_per_batch, batch_id, datetime.now(timezone.utc), rng)
                with connection_scope() as conn:  # one transaction per batch
                    orders.to_sql("orders_simulated", conn, schema="sim",
                                  if_exists="append", index=False, method="multi")
                    items.to_sql("order_items_simulated", conn, schema="sim",
                                 if_exists="append", index=False, method="multi")
                batches_done += 1
                orders_done += len(orders)
                print(f"{batch_id:<10}{len(orders):>8}{len(items):>8}"
                      f"{orders['items_revenue'].sum():>14,.2f}  written (SIMULATED)")
                if batches_done < args.batches and args.interval > 0:
                    time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nStopped by user.")

        with connection_scope() as conn:
            total = conn.exec_driver_sql("SELECT count(*) FROM sim.orders_simulated").scalar()
            overlap = conn.exec_driver_sql(
                "SELECT count(*) FROM sim.orders_simulated s "
                "JOIN core.fact_orders o ON o.order_id = s.order_id").scalar()
        finish_run(run_id, "success", 0, orders_done)
        print(f"\nThis run: {batches_done} batch(es), {orders_done} simulated order(s)")
        print(f"sim.orders_simulated total rows: {total}")
        print(f"simulated order_ids that also exist in core.fact_orders: {overlap} (must be 0)")
        if overlap:
            raise DatabaseError("Simulated IDs overlap real orders")
    except (ConfigError, DatabaseError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        if run_id:
            try:
                finish_run(run_id, "failed", 0, orders_done, str(exc)[:500])
            except Exception:  # noqa: BLE001
                pass
        return 1
    finally:
        dispose_engines()
    print("[OK] Simulation complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())