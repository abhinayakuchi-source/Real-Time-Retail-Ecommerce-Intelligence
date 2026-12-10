"""Reusable statistical tests that return p-values AND effect sizes."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import stats

D_CUTS = (0.2, 0.5, 0.8)        # Cohen's d
R_CUTS = (0.1, 0.3, 0.5)        # rank-biserial, Spearman rho, Cramer's V
EPS_CUTS = (0.01, 0.08, 0.26)   # epsilon squared (Kruskal-Wallis)
_NAMES = ("negligible", "small", "medium", "large")


@dataclass
class TestResult:
    __test__ = False  # stop pytest from collecting this class
    name: str
    statistic: float
    p_value: float
    effect_size: float | None
    effect_name: str
    effect_label: str
    n: int
    extra: Dict[str, object] = field(default_factory=dict)


def effect_label(value: float, cuts: Sequence[float]) -> str:
    v = abs(value)
    if np.isnan(v):
        return "n/a"
    for cut, name in zip(cuts, _NAMES):
        if v < cut:
            return name
    return _NAMES[3]


def _clean(values) -> np.ndarray:
    return np.asarray(pd.Series(values).dropna(), dtype=float)


def welch_ttest(a, b, name: str = "Welch t-test") -> TestResult:
    a, b = _clean(a), _clean(b)
    if len(a) < 2 or len(b) < 2:
        raise ValueError("Each group needs at least 2 observations")
    res = stats.ttest_ind(a, b, equal_var=False)
    diff = a.mean() - b.mean()
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = float(np.sqrt(va + vb))
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    tcrit = stats.t.ppf(0.975, df)
    pooled = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1))
                     / (len(a) + len(b) - 2))
    d = float(diff / pooled) if pooled > 0 else float("nan")
    return TestResult(
        name, float(res.statistic), float(res.pvalue), d, "Cohen's d",
        effect_label(d, D_CUTS), len(a) + len(b),
        {"mean difference (first - second)": round(float(diff), 4),
         "95% CI of difference": (round(float(diff - tcrit * se), 4),
                                  round(float(diff + tcrit * se), 4))},
    )


def mann_whitney(a, b, name: str = "Mann-Whitney U") -> TestResult:
    a, b = _clean(a), _clean(b)
    if len(a) < 1 or len(b) < 1:
        raise ValueError("Each group needs at least 1 observation")
    res = stats.mannwhitneyu(a, b, alternative="two-sided")
    r = float(2 * res.statistic / (len(a) * len(b)) - 1)  # positive: first group tends higher
    return TestResult(name, float(res.statistic), float(res.pvalue), r,
                      "rank-biserial r", effect_label(r, R_CUTS), len(a) + len(b),
                      {"median first": float(np.median(a)), "median second": float(np.median(b))})


def chi_square_independence(table, name: str = "Chi-square independence") -> TestResult:
    arr = np.asarray(table, dtype=float)
    if arr.ndim != 2 or min(arr.shape) < 2:
        raise ValueError("Need a contingency table of at least 2 x 2")
    chi2, p, dof, expected = stats.chi2_contingency(arr, correction=False)
    n = arr.sum()
    v = float(np.sqrt(chi2 / (n * (min(arr.shape) - 1))))
    return TestResult(name, float(chi2), float(p), v, "Cramer's V",
                      effect_label(v, R_CUTS), int(n),
                      {"degrees of freedom": int(dof),
                       "smallest expected count": round(float(expected.min()), 2)})


def spearman_corr(x, y, name: str = "Spearman correlation") -> TestResult:
    df = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(df) < 3:
        raise ValueError("Need at least 3 paired observations")
    if df["x"].nunique() < 2 or df["y"].nunique() < 2:
        raise ValueError("A constant variable has no correlation")
    res = stats.spearmanr(df["x"], df["y"])
    rho = float(res.statistic)
    return TestResult(name, rho, float(res.pvalue), rho, "Spearman rho",
                      effect_label(rho, R_CUTS), len(df))


def kruskal_wallis(groups: Mapping[str, Sequence[float]], min_n: int = 2,
                   name: str = "Kruskal-Wallis H") -> TestResult:
    cleaned = {k: _clean(v) for k, v in groups.items()}
    kept = {k: v for k, v in cleaned.items() if len(v) >= min_n}
    if len(kept) < 2:
        raise ValueError("Need at least 2 groups with enough observations")
    h, p = stats.kruskal(*kept.values())
    n, k = sum(len(v) for v in kept.values()), len(kept)
    eps = max(0.0, float((h - k + 1) / (n - k)))
    return TestResult(name, float(h), float(p), eps, "epsilon squared",
                      effect_label(eps, EPS_CUTS), n,
                      {"groups used": sorted(kept), "groups excluded (too small)":
                       sorted(set(cleaned) - set(kept))})