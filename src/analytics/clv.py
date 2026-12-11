"""Customer lifetime value: observed (data) and projected (assumption-based)."""
from __future__ import annotations

from typing import Dict

import pandas as pd


def observed_clv_by(df: pd.DataFrame, group_col: str, revenue_col: str = "monetary") -> pd.DataFrame:
    """Observed revenue per customer, grouped. Pure aggregation of loaded data."""
    out = df.groupby(group_col)[revenue_col].agg(
        customers="count", mean_revenue="mean", median_revenue="median", total_revenue="sum")
    out["share_of_revenue_pct"] = 100 * out["total_revenue"] / out["total_revenue"].sum()
    return out.round(2).sort_values("total_revenue", ascending=False)


def simple_projected_clv(total_revenue: float, total_orders: int, customers: int,
                         observation_days: int, lifetime_years: float) -> Dict[str, float]:
    """CLV = AOV x orders per customer per year x assumed lifetime (years).

    lifetime_years is an ASSUMPTION supplied by the analyst, not estimated from data.
    """
    if min(total_revenue, total_orders, customers, observation_days) <= 0 or lifetime_years <= 0:
        raise ValueError("All inputs must be greater than 0")
    aov = total_revenue / total_orders
    orders_per_customer_year = (total_orders / customers) / (observation_days / 365.25)
    return {
        "avg_order_value": aov,
        "orders_per_customer_per_year": orders_per_customer_year,
        "assumed_lifetime_years": lifetime_years,
        "projected_clv": aov * orders_per_customer_year * lifetime_years,
    }