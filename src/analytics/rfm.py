"""RFM scoring, rule-based segments and K-Means clustering."""
from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

REQUIRED_COLUMNS = ("customer_unique_id", "orders", "last_purchase", "items_revenue")
SEGMENT_ORDER = ["repeat_active", "repeat_lapsing", "new_high_value",
                 "new_customer", "one_time_mid", "one_time_lapsed"]


def quintile_score(values: pd.Series, higher_is_better: bool, bins: int = 5) -> pd.Series:
    """Rank-based 1..bins score. Ties are broken by row order (method='first')."""
    if len(values) < bins:
        raise ValueError(f"Need at least {bins} rows to score")
    ranks = values.rank(method="first", ascending=higher_is_better)
    return pd.qcut(ranks, q=bins, labels=range(1, bins + 1)).astype(int)


def frequency_score(orders: pd.Series) -> pd.Series:
    return pd.Series(np.select([orders >= 3, orders == 2], [3, 2], default=1), index=orders.index)


def assign_segment(r: pd.Series, f: pd.Series, m: pd.Series) -> pd.Series:
    conditions = [
        (f >= 2) & (r >= 4),
        (f >= 2),
        (r >= 4) & (m >= 4),
        (r >= 4),
        (r <= 2),
    ]
    choices = ["repeat_active", "repeat_lapsing", "new_high_value", "new_customer",
               "one_time_lapsed"]
    return pd.Series(np.select(conditions, choices, default="one_time_mid"), index=r.index)


def build_rfm(customers: pd.DataFrame, snapshot: Optional[pd.Timestamp] = None) -> pd.DataFrame:
    """customers: one row per customer_unique_id (analytics.v_customer_orders)."""
    missing = [c for c in REQUIRED_COLUMNS if c not in customers.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = customers.copy()
    df["last_purchase"] = pd.to_datetime(df["last_purchase"])
    df["items_revenue"] = df["items_revenue"].astype(float)
    df = df[df["last_purchase"].notna() & (df["items_revenue"] > 0)].copy()
    if df["customer_unique_id"].duplicated().any():
        raise ValueError("customer_unique_id must be unique (one row per customer)")
    if snapshot is None:
        snapshot = df["last_purchase"].max().normalize() + pd.Timedelta(days=1)
    df["snapshot_date"] = pd.Timestamp(snapshot).date()
    df["recency_days"] = (pd.Timestamp(snapshot) - df["last_purchase"]).dt.days.astype(int)
    df["frequency"] = df["orders"].astype(int)
    df["monetary"] = df["items_revenue"]
    df["r_score"] = quintile_score(df["recency_days"], higher_is_better=False)
    df["m_score"] = quintile_score(df["monetary"], higher_is_better=True)
    df["f_score"] = frequency_score(df["frequency"])
    df["rfm_segment"] = assign_segment(df["r_score"], df["f_score"], df["m_score"])
    cols = ["customer_unique_id", "snapshot_date", "recency_days", "frequency", "monetary",
            "r_score", "f_score", "m_score", "rfm_segment"]
    return df[cols].reset_index(drop=True)


def kmeans_clusters(rfm: pd.DataFrame, k_range=range(2, 7), sample_size: int = 10_000,
                    seed: int = 42) -> Tuple[pd.Series, pd.DataFrame]:
    """Choose k by silhouette on a sample; return labels (full data) and the k table."""
    features = np.log1p(rfm[["recency_days", "frequency", "monetary"]].astype(float))
    x = StandardScaler().fit_transform(features)
    sample = min(sample_size, len(rfm))
    rows = []
    for k in k_range:
        labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(x)
        rows.append({"k": k, "silhouette": float(
            silhouette_score(x, labels, sample_size=sample, random_state=seed))})
    table = pd.DataFrame(rows)
    best_k = int(table.loc[table["silhouette"].idxmax(), "k"])
    labels = KMeans(n_clusters=best_k, n_init=10, random_state=seed).fit_predict(x)
    return pd.Series(labels, index=rfm.index, name="kmeans_cluster"), table