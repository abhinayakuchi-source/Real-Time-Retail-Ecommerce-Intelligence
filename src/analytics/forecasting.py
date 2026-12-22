"""Backtested monthly forecasting: naive baseline vs small ARIMA models."""
from __future__ import annotations

import warnings
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

MIN_POINTS = 12
CANDIDATES: Dict[str, Optional[Tuple[int, int, int]]] = {
    "naive_last_value": None,
    "ARIMA(0,1,1)": (0, 1, 1),
    "ARIMA(1,1,1)": (1, 1, 1),
    "ARIMA(1,0,0)": (1, 0, 0),
}


def longest_consecutive_run(df: pd.DataFrame, date_col: str, count_col: str,
                            min_count: int) -> pd.DataFrame:
    """Rows of the longest unbroken run of calendar months whose count >= min_count.

    A month below the threshold or a missing month ends a run. If two runs are equally
    long, the more recent one is used.
    """
    ok = df[df[count_col] >= min_count].copy()
    if ok.empty:
        raise ValueError(f"No month has {min_count}+ {count_col}")
    ok[date_col] = pd.to_datetime(ok[date_col])
    ok = ok.sort_values(date_col).reset_index(drop=True)
    ordinal = ok[date_col].dt.year * 12 + ok[date_col].dt.month
    run_id = (ordinal.diff() != 1).cumsum()
    sizes = run_id.value_counts()
    best = max(sizes.index[sizes == sizes.max()])  # latest run wins a tie
    return ok[run_id == best].reset_index(drop=True)


def to_monthly_series(df: pd.DataFrame, date_col: str, value_col: str) -> pd.Series:
    """Month-start indexed series. Raises if months are missing or duplicated."""
    s = df.set_index(pd.to_datetime(df[date_col]))[value_col].astype(float).sort_index()
    if s.index.has_duplicates:
        raise ValueError("Duplicate months in series")
    expected = pd.date_range(s.index.min(), s.index.max(), freq="MS")
    if len(expected) != len(s) or not (expected == s.index).all():
        raise ValueError("Series has gaps or non month-start dates")
    s.index = expected
    return s


def error_metrics(actual, predicted) -> Dict[str, float]:
    a, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    err = a - p
    nz = a != 0
    return {
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "MAPE_pct": float(100 * np.mean(np.abs(err[nz] / a[nz]))) if nz.any() else float("nan"),
    }


def _forecast(train: pd.Series, horizon: int, order):
    """Return (mean, lower, upper) arrays. Naive has no interval."""
    if order is None:
        mean = np.repeat(train.iloc[-1], horizon)
        return mean, np.full(horizon, np.nan), np.full(horizon, np.nan)
    trend = "c" if order[1] == 0 else "n"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(train, order=order, trend=trend, enforce_stationarity=False,
                      enforce_invertibility=False).fit(disp=False)
        fc = res.get_forecast(horizon)
        ci = fc.conf_int(alpha=0.05)
    return (np.asarray(fc.predicted_mean), np.asarray(ci.iloc[:, 0]), np.asarray(ci.iloc[:, 1]))


def backtest(series: pd.Series, holdout: int = 6) -> pd.DataFrame:
    """Score every candidate on the last `holdout` months. Lower MAE is better."""
    if len(series) < MIN_POINTS:
        raise ValueError(f"Need at least {MIN_POINTS} months; have {len(series)}")
    if holdout < 1 or len(series) - holdout < 6:
        raise ValueError("Holdout too large: need at least 6 training months")
    train, test = series.iloc[:-holdout], series.iloc[-holdout:]
    rows = []
    for name, order in CANDIDATES.items():
        try:
            mean, _, _ = _forecast(train, holdout, order)
            rows.append({"model": name, **error_metrics(test.values, mean), "error": ""})
        except Exception as exc:  # noqa: BLE001 - a failing model must not stop the others
            rows.append({"model": name, "MAE": np.nan, "RMSE": np.nan, "MAPE_pct": np.nan,
                         "error": type(exc).__name__})
    return pd.DataFrame(rows).sort_values("MAE", na_position="last").reset_index(drop=True)


def forecast_future(series: pd.Series, horizon: int, model: str) -> pd.DataFrame:
    """Refit `model` on the full series and forecast `horizon` months ahead."""
    if model not in CANDIDATES:
        raise ValueError(f"Unknown model: {model}")
    mean, lo, hi = _forecast(series, horizon, CANDIDATES[model])
    index = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return pd.DataFrame({"month_start": index, "value": mean, "lower_95": lo, "upper_95": hi})