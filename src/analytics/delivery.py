"""Delivery performance helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd

BUCKET_LABELS = ["on_time_or_early", "1-3 days late", "4-7 days late", "8+ days late"]


def delay_bucket(delay_days: pd.Series) -> pd.Series:
    """delay_days = actual - estimated delivery date (positive means late)."""
    return pd.cut(delay_days, bins=[-np.inf, 0, 3, 7, np.inf], labels=BUCKET_LABELS)


def bucket_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Orders, share and average review score per delay bucket."""
    work = df.copy()
    work["bucket"] = delay_bucket(work["delivery_delay_days"])
    out = work.groupby("bucket", observed=True).agg(
        orders=("bucket", "size"),
        avg_review_score=("review_score", "mean"),
        avg_delivery_days=("delivery_days", "mean"),
    )
    out["pct_of_orders"] = 100 * out["orders"] / out["orders"].sum()
    return out.round(2)


def state_summary(df: pd.DataFrame, min_orders: int = 100) -> pd.DataFrame:
    """Per-state delivery stats; states under min_orders are excluded (too noisy)."""
    g = df.groupby("customer_state").agg(
        delivered_orders=("delivery_days", "size"),
        avg_delivery_days=("delivery_days", "mean"),
        avg_delay_days=("delivery_delay_days", "mean"),
        on_time_pct=("delivery_delay_days", lambda s: 100 * (s <= 0).mean()),
    )
    g = g[g["delivered_orders"] >= min_orders]
    return g.round(2).sort_values("avg_delivery_days", ascending=False)