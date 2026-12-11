"""Simulated order generator. Output is SYNTHETIC and always flagged is_simulated = TRUE.

Product, seller, price and freight values are copied from real item rows passed in as
`templates`. Order IDs, timestamps and the combinations of items are synthetic.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Sequence, Tuple

import numpy as np
import pandas as pd

TEMPLATE_COLUMNS = ("product_id", "seller_id", "price", "freight_value")


def _probabilities(weights: Sequence[float], expected: int, label: str) -> np.ndarray:
    p = np.asarray(weights, dtype=float)
    if len(p) != expected or (p < 0).any() or p.sum() <= 0:
        raise ValueError(f"Invalid {label} weights")
    return p / p.sum()


def generate_orders(templates: pd.DataFrame, customers: Sequence[str],
                    payment_types: Sequence[str], payment_weights: Sequence[float],
                    item_counts: Sequence[int], item_count_weights: Sequence[float],
                    n_orders: int, batch_id: str, now: datetime,
                    rng: np.random.Generator,
                    spread_seconds: int = 30) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Return (orders, items) DataFrames matching the sim tables."""
    if n_orders < 1:
        raise ValueError("n_orders must be at least 1")
    missing = [c for c in TEMPLATE_COLUMNS if c not in templates.columns]
    if missing:
        raise ValueError(f"templates missing columns: {missing}")
    if templates.empty or len(customers) == 0 or len(payment_types) == 0 or len(item_counts) == 0:
        raise ValueError("Reference data is empty; build core first")
    pay_p = _probabilities(payment_weights, len(payment_types), "payment")
    cnt_p = _probabilities(item_count_weights, len(item_counts), "item count")

    cust_idx = rng.integers(0, len(customers), n_orders)
    counts = rng.choice(np.asarray(item_counts), size=n_orders, p=cnt_p)
    pay_idx = rng.choice(len(payment_types), size=n_orders, p=pay_p)
    offsets = rng.integers(0, spread_seconds + 1, n_orders)

    order_rows: List[dict] = []
    item_rows: List[dict] = []
    for i in range(n_orders):
        order_id = f"SIM-{batch_id}-{i + 1:05d}"
        picks = templates.iloc[rng.integers(0, len(templates), int(counts[i]))]
        price_sum = freight_sum = 0.0
        for j, (_, t) in enumerate(picks.iterrows(), start=1):
            price, freight = round(float(t["price"]), 2), round(float(t["freight_value"]), 2)
            price_sum += price
            freight_sum += freight
            item_rows.append({"order_id": order_id, "order_item_id": j,
                              "product_id": t["product_id"], "seller_id": t["seller_id"],
                              "price": price, "freight_value": freight, "is_simulated": True})
        order_rows.append({
            "order_id": order_id,
            "customer_unique_id": customers[int(cust_idx[i])],
            "order_status": "created",
            "order_purchase_timestamp": now - timedelta(seconds=int(offsets[i])),
            "items_count": int(counts[i]),
            "items_revenue": round(price_sum, 2),
            "freight_total": round(freight_sum, 2),
            "payment_type": payment_types[int(pay_idx[i])],
            "payment_value": round(price_sum + freight_sum, 2),
            "is_simulated": True,
            "batch_id": batch_id,
        })
    return pd.DataFrame(order_rows), pd.DataFrame(item_rows)