import numpy as np
import pytest

from src.analytics.stats_tests import (
    chi_square_independence, effect_label, kruskal_wallis, mann_whitney,
    spearman_corr, welch_ttest,
)


def test_welch_detects_a_clear_shift():
    a, b = np.linspace(10, 20, 50), np.linspace(0, 10, 50)
    r = welch_ttest(a, b)
    assert r.p_value < 1e-10
    assert r.effect_size > 0.8 and r.effect_label == "large"
    assert r.extra["95% CI of difference"][0] > 0


def test_welch_identical_samples():
    a = np.linspace(0, 10, 40)
    r = welch_ttest(a, a.copy())
    assert r.p_value > 0.99 and abs(r.effect_size) < 1e-9


def test_welch_needs_two_observations():
    with pytest.raises(ValueError):
        welch_ttest([1.0], [1.0, 2.0])


def test_mann_whitney_direction_and_effect():
    r = mann_whitney(np.arange(100, 200), np.arange(0, 100))
    assert r.p_value < 1e-10 and r.effect_size > 0.9


def test_chi_square_identical_rows():
    r = chi_square_independence([[10, 10], [10, 10]])
    assert r.p_value > 0.99 and r.effect_size < 1e-9


def test_chi_square_strong_association():
    r = chi_square_independence([[50, 10], [10, 50]])
    assert r.p_value < 1e-6 and r.effect_size > 0.5


def test_spearman_perfect_monotonic():
    x = np.arange(1, 101)
    assert spearman_corr(x, x * 2).effect_size == pytest.approx(1.0)


def test_spearman_constant_rejected():
    with pytest.raises(ValueError):
        spearman_corr([1, 1, 1, 1], [1, 2, 3, 4])


def test_kruskal_separated_groups():
    groups = {"a": np.arange(1, 31), "b": np.arange(101, 131), "c": np.arange(201, 231)}
    r = kruskal_wallis(groups)
    assert r.p_value < 1e-10 and r.effect_size > 0.8


def test_kruskal_excludes_small_groups_and_needs_two():
    groups = {"big": np.arange(40), "tiny": [1, 2], "big2": np.arange(40) + 5}
    assert "tiny" in kruskal_wallis(groups, min_n=30).extra["groups excluded (too small)"]
    with pytest.raises(ValueError):
        kruskal_wallis({"only": np.arange(40)}, min_n=30)


def test_effect_label_thresholds():
    assert effect_label(0.05, (0.2, 0.5, 0.8)) == "negligible"
    assert effect_label(-0.6, (0.2, 0.5, 0.8)) == "medium"
    assert effect_label(0.9, (0.2, 0.5, 0.8)) == "large"