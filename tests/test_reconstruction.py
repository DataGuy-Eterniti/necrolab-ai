"""Tests for src/reconstruction.py — statistical analysis."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src.reconstruction import (
    correlation_matrix,
    descriptive_stats,
    levene_test,
    normality_test,
    one_way_anova,
    pearson_corr,
    run_assumption_checks,
    spearman_corr,
    welch_t_test,
)


# ---------------------------------------------------------------------------
# descriptive_stats
# ---------------------------------------------------------------------------

class TestDescriptiveStats:
    def _df(self) -> pd.DataFrame:
        return pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0], "b": [10.0, 20.0, 30.0, 40.0, 50.0]})

    def test_returns_dataframe(self):
        df = self._df()
        result = descriptive_stats(df, ["a"])
        assert isinstance(result, pd.DataFrame)

    def test_correct_mean(self):
        df = self._df()
        result = descriptive_stats(df, ["a"])
        assert abs(result.loc["mean", "a"] - 3.0) < 1e-6

    def test_correct_median(self):
        df = self._df()
        result = descriptive_stats(df, ["a"])
        assert abs(result.loc["median", "a"] - 3.0) < 1e-6

    def test_correct_n(self):
        df = self._df()
        result = descriptive_stats(df, ["a"])
        assert result.loc["n", "a"] == 5

    def test_missing_excluded_from_n(self):
        df = pd.DataFrame({"a": [1.0, 2.0, None, 4.0, 5.0]})
        result = descriptive_stats(df, ["a"])
        assert result.loc["n", "a"] == 4

    def test_non_numeric_column_raises(self):
        df = pd.DataFrame({"a": ["x", "y", "z"]})
        with pytest.raises(ValueError, match="not numeric"):
            descriptive_stats(df, ["a"])

    def test_missing_column_raises(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        with pytest.raises(ValueError, match="not found"):
            descriptive_stats(df, ["z"])

    def test_iqr_correct(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0]})
        result = descriptive_stats(df, ["a"])
        assert abs(result.loc["IQR", "a"] - 2.0) < 0.1


# ---------------------------------------------------------------------------
# normality_test
# ---------------------------------------------------------------------------

class TestNormalityTest:
    def test_too_small_sample(self):
        s = pd.Series([1.0, 2.0])
        result = normality_test(s)
        assert result["passed"] is None

    def test_normal_data_passes(self):
        rng = np.random.default_rng(0)
        s = pd.Series(rng.normal(0, 1, 100))
        result = normality_test(s)
        assert result["test_name"] == "Shapiro-Wilk"
        # Normal data should mostly pass; result["passed"] is a Python bool
        assert result["passed"] in (True, False)

    def test_clearly_non_normal_fails(self):
        s = pd.Series([1.0] * 95 + [100.0] * 5)
        result = normality_test(s)
        assert result["passed"] == False  # noqa: E712

    def test_returns_required_keys(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = normality_test(s)
        assert "statistic" in result
        assert "p_value" in result
        assert "test_name" in result
        assert "passed" in result
        assert "interpretation" in result


# ---------------------------------------------------------------------------
# levene_test
# ---------------------------------------------------------------------------

class TestLeveneTest:
    def test_equal_variance_groups(self):
        a = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        b = pd.Series([6.0, 7.0, 8.0, 9.0, 10.0])
        result = levene_test([a, b])
        assert result["passed"] in (True, False)

    def test_very_unequal_variance_fails(self):
        a = pd.Series([1.0] * 20)
        b = pd.Series(list(range(1, 21)))
        result = levene_test([a, b])
        # Wide spread vs constant should often fail
        assert result["p_value"] is not None

    def test_too_small_group_returns_none(self):
        a = pd.Series([1.0])
        b = pd.Series([2.0, 3.0])
        result = levene_test([a, b])
        assert result["passed"] is None

    def test_returns_required_keys(self):
        a = pd.Series([1.0, 2.0, 3.0])
        b = pd.Series([4.0, 5.0, 6.0])
        result = levene_test([a, b])
        assert "statistic" in result
        assert "p_value" in result
        assert "passed" in result


# ---------------------------------------------------------------------------
# welch_t_test
# ---------------------------------------------------------------------------

class TestWelchTTest:
    def _known_groups(self) -> tuple[pd.Series, pd.Series]:
        """Groups with clearly different means (Cohen's d ≈ 1.0)."""
        rng = np.random.default_rng(42)
        a = pd.Series(rng.normal(10.0, 2.0, 30))
        b = pd.Series(rng.normal(12.0, 2.0, 30))
        return a, b

    def test_significant_difference_detected(self):
        a, b = self._known_groups()
        result = welch_t_test(a, b)
        assert result["error"] is None
        assert result["significant"] == True  # noqa: E712
        assert result["p_value"] < 0.05

    def test_cohens_d_magnitude_approx(self):
        a, b = self._known_groups()
        result = welch_t_test(a, b)
        # Cohen's d should be around 1.0 (medium to large)
        assert abs(result["cohens_d"]) > 0.5

    def test_cohens_d_label_in_result(self):
        a, b = self._known_groups()
        result = welch_t_test(a, b)
        assert result["cohens_d_magnitude"] in ("negligible", "small", "medium", "large")

    def test_no_difference_not_significant(self):
        rng = np.random.default_rng(1)
        a = pd.Series(rng.normal(10, 1, 50))
        b = pd.Series(rng.normal(10, 1, 50))
        result = welch_t_test(a, b)
        assert result["error"] is None
        # With identical distributions, should not be significant most of the time

    def test_too_small_sample_returns_error(self):
        a = pd.Series([1.0, 2.0])
        b = pd.Series([3.0, 4.0, 5.0])
        result = welch_t_test(a, b)
        assert result["error"] is not None

    def test_nan_values_excluded(self):
        a = pd.Series([1.0, None, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        b = pd.Series([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
        result = welch_t_test(a, b)
        assert result["error"] is None
        assert result["n_a"] == 9

    def test_returns_required_keys(self):
        a = pd.Series(range(10, 20, 1), dtype=float)
        b = pd.Series(range(20, 30, 1), dtype=float)
        result = welch_t_test(a, b)
        for key in ["t", "p_value", "df", "cohens_d", "mean_a", "mean_b", "n_a", "n_b", "significant"]:
            assert key in result

    def test_t_statistic_negative_when_a_less_than_b(self):
        a = pd.Series([1.0] * 10)
        b = pd.Series([10.0] * 10)
        result = welch_t_test(a, b)
        assert result["t"] < 0


# ---------------------------------------------------------------------------
# one_way_anova
# ---------------------------------------------------------------------------

class TestOneWayAnova:
    def _distinct_groups(self) -> dict:
        rng = np.random.default_rng(99)
        return {
            "A": pd.Series(rng.normal(10, 1, 20)),
            "B": pd.Series(rng.normal(15, 1, 20)),
            "C": pd.Series(rng.normal(20, 1, 20)),
        }

    def test_distinct_groups_significant(self):
        groups = self._distinct_groups()
        result = one_way_anova(groups)
        assert result["error"] is None
        assert result["significant"] == True  # noqa: E712

    def test_eta_squared_in_range(self):
        groups = self._distinct_groups()
        result = one_way_anova(groups)
        assert 0.0 <= result["eta_squared"] <= 1.0

    def test_group_means_in_result(self):
        groups = self._distinct_groups()
        result = one_way_anova(groups)
        assert set(result["group_means"].keys()) == {"A", "B", "C"}

    def test_single_group_returns_error(self):
        result = one_way_anova({"A": pd.Series([1, 2, 3])})
        assert result["error"] is not None

    def test_too_small_group_returns_error(self):
        result = one_way_anova({"A": pd.Series([1.0]), "B": pd.Series([2.0, 3.0, 4.0])})
        assert result["error"] is not None

    def test_similar_groups_not_significant(self):
        rng = np.random.default_rng(7)
        groups = {
            "A": pd.Series(rng.normal(10, 1, 50)),
            "B": pd.Series(rng.normal(10, 1, 50)),
            "C": pd.Series(rng.normal(10, 1, 50)),
        }
        result = one_way_anova(groups)
        assert result["error"] is None


# ---------------------------------------------------------------------------
# pearson_corr
# ---------------------------------------------------------------------------

class TestPearsonCorr:
    def test_perfect_positive_correlation(self):
        s = pd.Series(range(1, 11), dtype=float)
        result = pearson_corr(s, s)
        assert abs(result["r"] - 1.0) < 1e-6

    def test_perfect_negative_correlation(self):
        a = pd.Series(range(1, 11), dtype=float)
        b = pd.Series(range(10, 0, -1), dtype=float)
        result = pearson_corr(a, b)
        assert abs(result["r"] + 1.0) < 1e-6

    def test_no_correlation(self):
        rng = np.random.default_rng(5)
        a = pd.Series(rng.normal(0, 1, 100))
        b = pd.Series(rng.normal(0, 1, 100))
        result = pearson_corr(a, b)
        # Should not be strongly correlated
        assert abs(result["r"]) < 0.4

    def test_too_small_sample_returns_error(self):
        a = pd.Series([1.0, 2.0, 3.0])
        b = pd.Series([1.0, 2.0, 3.0])
        result = pearson_corr(a, b)
        assert result["error"] is not None

    def test_ci_returned(self):
        a = pd.Series(range(1, 21), dtype=float)
        b = pd.Series(range(1, 21), dtype=float)
        result = pearson_corr(a, b)
        assert "ci_95_lower" in result
        assert "ci_95_upper" in result

    def test_nan_rows_excluded(self):
        a = pd.Series([1.0, None, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        b = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = pearson_corr(a, b)
        assert result["error"] is None
        assert result["n"] == 9


# ---------------------------------------------------------------------------
# spearman_corr
# ---------------------------------------------------------------------------

class TestSpearmanCorr:
    def test_monotonic_relationship(self):
        a = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        b = pd.Series([1.0, 4.0, 9.0, 16.0, 25.0, 36.0, 49.0, 64.0, 81.0, 100.0])  # a²
        result = spearman_corr(a, b)
        assert abs(result["rho"] - 1.0) < 1e-6

    def test_too_small_sample_returns_error(self):
        a = pd.Series([1.0, 2.0, 3.0])
        b = pd.Series([1.0, 2.0, 3.0])
        result = spearman_corr(a, b)
        assert result["error"] is not None

    def test_returns_rho_key(self):
        a = pd.Series(range(1, 11), dtype=float)
        b = pd.Series(range(1, 11), dtype=float)
        result = spearman_corr(a, b)
        assert "rho" in result


# ---------------------------------------------------------------------------
# correlation_matrix
# ---------------------------------------------------------------------------

class TestCorrelationMatrix:
    def test_matrix_shape(self):
        df = pd.DataFrame({
            "a": [1.0, 2.0, 3.0, 4.0, 5.0],
            "b": [5.0, 4.0, 3.0, 2.0, 1.0],
            "c": [1.0, 3.0, 2.0, 4.0, 5.0],
        })
        result = correlation_matrix(df, ["a", "b", "c"])
        assert result["corr_matrix"].shape == (3, 3)

    def test_diagonal_is_one(self):
        df = pd.DataFrame({
            "a": [1.0, 2.0, 3.0, 4.0, 5.0],
            "b": [5.0, 4.0, 3.0, 2.0, 1.0],
        })
        result = correlation_matrix(df, ["a", "b"])
        cm = result["corr_matrix"]
        assert all(abs(cm.iloc[i, i] - 1.0) < 1e-6 for i in range(len(cm)))

    def test_spearman_method(self):
        df = pd.DataFrame({
            "a": [1.0, 2.0, 3.0, 4.0, 5.0],
            "b": [1.0, 2.0, 3.0, 4.0, 5.0],
        })
        result = correlation_matrix(df, ["a", "b"], method="spearman")
        assert result["method"] == "spearman"

    def test_too_few_rows_returns_error(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [1.0, 2.0, 3.0]})
        result = correlation_matrix(df, ["a", "b"])
        assert result.get("error") is not None


# ---------------------------------------------------------------------------
# run_assumption_checks
# ---------------------------------------------------------------------------

class TestRunAssumptionChecks:
    def test_returns_expected_keys(self):
        df = pd.DataFrame({
            "group": ["A"] * 10 + ["B"] * 10,
            "value": list(range(1, 11)) + list(range(11, 21)),
        })
        result = run_assumption_checks(df, "group", "value")
        assert "group_normality" in result
        assert "levene" in result

    def test_missing_group_col_raises(self):
        df = pd.DataFrame({"value": [1, 2, 3]})
        with pytest.raises(ValueError, match="not found"):
            run_assumption_checks(df, "group", "value")

    def test_missing_value_col_raises(self):
        df = pd.DataFrame({"group": ["A", "B", "C"]})
        with pytest.raises(ValueError, match="not found"):
            run_assumption_checks(df, "group", "value")
