"""
Property-based tests using Hypothesis.

Tests mathematical invariants that must hold across any valid input, not just
specific examples.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from src.autopsy import missing_summary, outlier_flags
from src.reconstruction import (
    descriptive_stats,
    normality_test,
    pearson_corr,
    welch_t_test,
)
from src.transforms import TransformAudit, remove_duplicates, remove_missing_rows

# ---------------------------------------------------------------------------
# Strategy helpers
# ---------------------------------------------------------------------------

_finite_floats = st.floats(
    min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False
)

# Build DataFrames from lists rather than hypothesis.extra.pandas (dtype compat)
@st.composite
def _small_df_strategy(draw):
    n = draw(st.integers(min_value=5, max_value=50))
    a = draw(st.lists(_finite_floats, min_size=n, max_size=n))
    b = draw(st.lists(_finite_floats, min_size=n, max_size=n))
    return pd.DataFrame({"a": a, "b": b})

_small_df = _small_df_strategy()


# ---------------------------------------------------------------------------
# Property: descriptive statistics are internally consistent
# ---------------------------------------------------------------------------

@given(values=st.lists(_finite_floats, min_size=5, max_size=100))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_descriptive_mean_between_min_max(values):
    """Mean must be between min and max."""
    df = pd.DataFrame({"x": values})
    result = descriptive_stats(df, ["x"])
    mn = result.loc["min", "x"]
    mx = result.loc["max", "x"]
    mean = result.loc["mean", "x"]
    assert mn <= mean <= mx


@given(values=st.lists(_finite_floats, min_size=5, max_size=100))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_descriptive_q1_lte_median_lte_q3(values):
    """Q1 ≤ median ≤ Q3 must always hold."""
    df = pd.DataFrame({"x": values})
    result = descriptive_stats(df, ["x"])
    q1 = result.loc["Q1", "x"]
    median = result.loc["median", "x"]
    q3 = result.loc["Q3", "x"]
    assert q1 <= median <= q3


@given(values=st.lists(_finite_floats, min_size=5, max_size=100))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_descriptive_iqr_nonnegative(values):
    """IQR = Q3 - Q1 must never be negative."""
    df = pd.DataFrame({"x": values})
    result = descriptive_stats(df, ["x"])
    assert result.loc["IQR", "x"] >= 0


@given(values=st.lists(_finite_floats, min_size=5, max_size=100))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_descriptive_std_nonnegative(values):
    """Standard deviation is never negative."""
    df = pd.DataFrame({"x": values})
    result = descriptive_stats(df, ["x"])
    assert result.loc["std", "x"] >= 0


# ---------------------------------------------------------------------------
# Property: missing_summary totals are consistent
# ---------------------------------------------------------------------------

@given(_small_df)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_missing_summary_totals_match_df(df):
    """Sum of missing_count across columns equals total NaN cells in df."""
    result = missing_summary(df)
    assert result["missing_count"].sum() == df.isna().sum().sum()


@given(_small_df)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_missing_pct_in_range(df):
    """All missing percentages are between 0 and 100."""
    result = missing_summary(df)
    assert (result["missing_pct"] >= 0).all()
    assert (result["missing_pct"] <= 100).all()


# ---------------------------------------------------------------------------
# Property: outlier_flags only flags values outside their own fences
# ---------------------------------------------------------------------------

@given(values=st.lists(_finite_floats, min_size=10, max_size=100))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_outlier_flags_all_outside_fences(values):
    """Every flagged value must be strictly outside the reported fence."""
    df = pd.DataFrame({"x": values})
    result = outlier_flags(df)
    for _, row in result.iterrows():
        val = row["value"]
        lo = row["lower_fence"]
        hi = row["upper_fence"]
        assert val < lo or val > hi, f"Flagged value {val} is inside fences [{lo}, {hi}]"


# ---------------------------------------------------------------------------
# Property: remove_missing_rows never increases row count
# ---------------------------------------------------------------------------

@given(_small_df)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_remove_missing_never_increases_rows(df):
    """Removing missing rows can only decrease or preserve row count."""
    audit = TransformAudit()
    result = remove_missing_rows(df, audit)
    assert len(result) <= len(df)


# ---------------------------------------------------------------------------
# Property: remove_duplicates never increases row count
# ---------------------------------------------------------------------------

@given(_small_df)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_remove_duplicates_never_increases_rows(df):
    """Removing duplicates can only decrease or preserve row count."""
    audit = TransformAudit()
    result = remove_duplicates(df, audit)
    assert len(result) <= len(df)


# ---------------------------------------------------------------------------
# Property: TransformAudit rows_removed is non-negative
# ---------------------------------------------------------------------------

@given(_small_df)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_audit_rows_removed_nonnegative(df):
    """Audit entry rows_removed must never be negative."""
    audit = TransformAudit()
    _ = remove_missing_rows(df, audit)
    for entry in audit.entries:
        assert entry["rows_removed"] >= 0


# ---------------------------------------------------------------------------
# Property: pearson_corr result r is in [-1, 1]
# ---------------------------------------------------------------------------

@given(
    values=st.lists(_finite_floats, min_size=10, max_size=50)
)
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_pearson_r_in_range(values):
    """Pearson r must always be in [-1, 1] when defined."""
    rng = np.random.default_rng(0)
    a = pd.Series(values)
    b = pd.Series(rng.normal(0, 1, len(values)))
    result = pearson_corr(a, b)
    if result.get("error"):
        pytest.skip("insufficient data or zero variance")
    assert -1.0 <= result["r"] <= 1.0


# ---------------------------------------------------------------------------
# Property: normality_test returns a dict with required keys
# ---------------------------------------------------------------------------

@given(values=st.lists(_finite_floats, min_size=3, max_size=50))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_normality_test_always_returns_required_keys(values):
    """normality_test always returns a dict with the required keys."""
    s = pd.Series(values)
    result = normality_test(s)
    for key in ["statistic", "p_value", "test_name", "passed", "interpretation"]:
        assert key in result


# ---------------------------------------------------------------------------
# Property: Cohen's d magnitude label is always a valid string
# ---------------------------------------------------------------------------

@given(
    group_a=st.lists(_finite_floats, min_size=5, max_size=30),
    group_b=st.lists(_finite_floats, min_size=5, max_size=30),
)
@settings(max_examples=80, suppress_health_check=[HealthCheck.too_slow])
def test_cohens_d_label_always_valid(group_a, group_b):
    """Cohen's d magnitude label is always one of the expected strings."""
    valid_labels = {"negligible", "small", "medium", "large", "undefined"}
    a = pd.Series(group_a)
    b = pd.Series(group_b)
    result = welch_t_test(a, b)
    if result.get("error"):
        pytest.skip("insufficient data")
    assert result["cohens_d_magnitude"] in valid_labels


# ---------------------------------------------------------------------------
# Property: idempotency — applying transform twice equals applying once
# ---------------------------------------------------------------------------

@given(_small_df)
@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
def test_remove_duplicates_idempotent(df):
    """Removing duplicates from an already-deduplicated df removes nothing."""
    audit1 = TransformAudit()
    result1 = remove_duplicates(df, audit1)
    audit2 = TransformAudit()
    result2 = remove_duplicates(result1, audit2)
    assert len(result1) == len(result2)
    assert audit2.entries[0]["rows_removed"] == 0


@given(_small_df)
@settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
def test_remove_missing_rows_idempotent(df):
    """Removing missing rows from a complete df removes nothing."""
    audit1 = TransformAudit()
    result1 = remove_missing_rows(df, audit1)
    audit2 = TransformAudit()
    result2 = remove_missing_rows(result1, audit2)
    assert len(result1) == len(result2)
    assert audit2.entries[0]["rows_removed"] == 0
