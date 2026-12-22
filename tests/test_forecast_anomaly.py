import numpy as np
import pandas as pd
import pytest

from src.analytics.anomaly import robust_zscores
from src.analytics.delivery import bucket_summary, delay_bucket, state_summary
from src.analytics.forecasting import (
    backtest, error_metrics, forecast_future, to_monthly_series,
)


def _monthly(n=24):
    idx = pd.date_range("2020-01-01", periods=n, freq="MS")
    rng = np.random.default_rng(0)
    return pd.DataFrame({"m": idx, "v": 1000 + 20 * np.arange(n) + rng.normal(0, 10, n)})


def test_delay_bucket_edges():
    s = pd.Series([-5, 0, 1, 3, 4, 7, 8])
    assert delay_bucket(s).astype(str).tolist() == [
        "on_time_or_early", "on_time_or_early", "1-3 days late", "1-3 days late",
        "4-7 days late", "4-7 days late", "8+ days late"]


def test_bucket_and_state_summaries():
    df = pd.DataFrame({"delivery_delay_days": [-2, 0, 2, 9] * 50,
                       "delivery_days": [10.0, 12, 15, 25] * 50,
                       "review_score": [5, 5, 3, 1] * 50,
                       "customer_state": ["SP", "SP", "RJ", "RJ"] * 50})
    assert bucket_summary(df)["pct_of_orders"].sum() == pytest.approx(100, abs=0.1)
    assert set(state_summary(df, min_orders=100).index) == {"SP", "RJ"}
    assert state_summary(df, min_orders=101).empty


def test_error_metrics_known_values():
    m = error_metrics([100, 200], [110, 180])
    assert m["MAE"] == 15 and m["RMSE"] == pytest.approx(np.sqrt(250))
    assert m["MAPE_pct"] == pytest.approx(10.0)


def test_series_rejects_gaps():
    df = _monthly().drop(index=5)
    with pytest.raises(ValueError):
        to_monthly_series(df, "m", "v")


def test_backtest_ranks_models_and_validates_length():
    s = to_monthly_series(_monthly(), "m", "v")
    bt = backtest(s, holdout=6)
    assert bt["MAE"].iloc[0] <= bt["MAE"].dropna().iloc[-1]
    assert "naive_last_value" in set(bt["model"])
    with pytest.raises(ValueError):
        backtest(s.iloc[:8], holdout=3)


def test_forecast_future_shape_and_months():
    s = to_monthly_series(_monthly(), "m", "v")
    f = forecast_future(s, 3, "ARIMA(0,1,1)")
    assert len(f) == 3 and f["month_start"].iloc[0] == s.index[-1] + pd.offsets.MonthBegin(1)
    assert (f["lower_95"] <= f["upper_95"]).all()
    with pytest.raises(ValueError):
        forecast_future(s, 3, "magic")


def test_robust_z_flags_a_spike():
    rng = np.random.default_rng(3)
    s = pd.Series(100 + rng.normal(0, 5, 80), index=pd.date_range("2020-01-01", periods=80))
    s.iloc[60] = 1000
    out = robust_zscores(s)
    assert out["is_anomaly"].iloc[60] and out.loc[out.index[60], "direction"] == "high"


def test_flat_history_never_flags():
    s = pd.Series(50.0, index=pd.date_range("2020-01-01", periods=60))
    s.iloc[-1] = 500.0
    assert not robust_zscores(s)["is_anomaly"].any()
def test_longest_consecutive_run_skips_gaps_and_thin_months():
    from src.analytics.forecasting import longest_consecutive_run
    months = pd.to_datetime(["2016-09-01", "2016-10-01", "2016-12-01"]
                            + [str(d.date()) for d in pd.date_range("2017-01-01", periods=6, freq="MS")]
                            + ["2017-08-01"])
    df = pd.DataFrame({"month_start": months, "orders": [4, 300, 1] + [800] * 6 + [16]})
    out = longest_consecutive_run(df, "month_start", "orders", 100)
    expected = pd.date_range(out["month_start"].min(), out["month_start"].max(), freq="MS")
    assert len(out) == 6 and (expected == pd.DatetimeIndex(out["month_start"])).all()
    with pytest.raises(ValueError):
        longest_consecutive_run(df, "month_start", "orders", 10 ** 6)