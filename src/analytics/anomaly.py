"""Anomaly detection on a daily series using rolling robust z-scores."""
from __future__ import annotations

import numpy as np
import pandas as pd


def robust_zscores(series: pd.Series, window: int = 28, min_periods: int = 14,
                   threshold: float = 3.5) -> pd.DataFrame:
    """Modified z-score of each point against the PRIOR `window` days (current day excluded).

    z = 0.6745 * (x - rolling_median) / rolling_MAD. A window with MAD = 0 gives no score,
    so a flat history never produces flags. |z| > threshold is flagged.
    """
    s = series.astype(float)
    median = s.rolling(window, min_periods=min_periods).median().shift(1)
    mad = (s.rolling(window, min_periods=min_periods)
            .apply(lambda w: np.median(np.abs(w - np.median(w))), raw=True).shift(1))
    z = 0.6745 * (s - median) / mad.where(mad > 0)
    flag = z.abs() > threshold
    direction = np.select([flag & (z > 0), flag & (z < 0)], ["high", "low"], default="")
    return pd.DataFrame({"value": s, "rolling_median": median, "rolling_mad": mad,
                         "robust_z": z, "is_anomaly": flag, "direction": direction},
                        index=series.index)