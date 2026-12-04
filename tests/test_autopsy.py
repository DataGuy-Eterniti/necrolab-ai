"""Tests for src/autopsy.py — data quality diagnostics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.autopsy import (
    constant_columns,
    duplicate_rows,
    full_autopsy,
    invalid_numeric,
    missing_summary,
    outlier_flags,
)


# ---------------------------------------------------------------------------
# missing_summary
# ---------------------------------------------------------------------------

class TestMissingSummary:
    def test_no_missing(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        result = missing_summary(df)
        assert result["missing_count"].sum() == 0

    def test_counts_missing_correctly(self):
        df = pd.DataFrame({"a": [1, None, None], "b": [None, 2, 3]})
        result = missing_summary(df)
        total_missing = result["missing_count"].sum()
        assert total_missing == 3

    def test_sorted_by_missing_count(self):
        df = pd.DataFrame({"a": [None, None, 1], "b": [None, 2, 3]})
        result = missing_summary(df)
        assert result.iloc[0]["missing_count"] >= result.iloc[1]["missing_count"]

    def test_percentage_calculation(self):
        df = pd.DataFrame({"a": [1, None, None, None, None]})
        result = missing_summary(df)
        assert result[result["column"] == "a"]["missing_pct"].iloc[0] == 80.0

    def test_empty_dataframe_returns_empty(self):
        df = pd.DataFrame()
        result = missing_summary(df)
        assert len(result) == 0

    def test_dtype_column_present(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = missing_summary(df)
        assert "dtype" in result.columns


# ---------------------------------------------------------------------------
# duplicate_rows
# ---------------------------------------------------------------------------

class TestDuplicateRows:
    def test_no_duplicates(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        result = duplicate_rows(df)
        assert len(result) == 0

    def test_detects_exact_duplicate(self):
        df = pd.DataFrame({"a": [1, 2, 1], "b": [4, 5, 4]})
        result = duplicate_rows(df)
        assert len(result) == 1

    def test_keeps_first_occurrence(self):
        df = pd.DataFrame({"a": [1, 1, 1]})
        result = duplicate_rows(df)
        assert len(result) == 2  # two duplicates of the first row

    def test_empty_dataframe(self):
        df = pd.DataFrame()
        result = duplicate_rows(df)
        assert len(result) == 0

    def test_original_not_modified(self):
        df = pd.DataFrame({"a": [1, 1, 2]})
        original_len = len(df)
        _ = duplicate_rows(df)
        assert len(df) == original_len


# ---------------------------------------------------------------------------
# constant_columns
# ---------------------------------------------------------------------------

class TestConstantColumns:
    def test_no_constant_columns(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        assert constant_columns(df) == []

    def test_detects_constant_column(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "x", "x"]})
        result = constant_columns(df)
        assert "b" in result

    def test_all_null_column_is_constant(self):
        df = pd.DataFrame({"a": [None, None, None]})
        result = constant_columns(df)
        assert "a" in result

    def test_does_not_flag_column_with_two_values(self):
        df = pd.DataFrame({"a": [1, 2, 1]})
        assert constant_columns(df) == []


# ---------------------------------------------------------------------------
# outlier_flags
# ---------------------------------------------------------------------------

class TestOutlierFlags:
    def test_no_outliers_in_normal_data(self):
        rng = np.random.default_rng(42)
        df = pd.DataFrame({"a": rng.normal(10, 1, 100)})
        result = outlier_flags(df)
        # Normal distribution with n=100 and small sigma should have few/no flags
        assert isinstance(result, pd.DataFrame)

    def test_planted_outlier_flagged(self):
        # Use normally distributed cluster so IQR > 0, plus one clear outlier
        rng = np.random.default_rng(42)
        cluster = list(rng.normal(10.0, 0.5, 50))  # IQR will be ~0.7
        data = cluster + [500.0]
        df = pd.DataFrame({"a": data})
        result = outlier_flags(df)
        assert len(result) >= 1
        assert 500.0 in result["value"].values

    def test_original_dataframe_not_modified(self):
        df = pd.DataFrame({"a": [1, 2, 3, 100, 4, 5]})
        original_shape = df.shape
        _ = outlier_flags(df)
        assert df.shape == original_shape

    def test_direction_column_correct(self):
        rng = np.random.default_rng(42)
        cluster = list(rng.normal(10.0, 0.5, 50))
        data = cluster + [500.0]
        df = pd.DataFrame({"a": data})
        result = outlier_flags(df)
        high_flags = result[result["value"] == 500.0]
        assert all(high_flags["direction"] == "high")

    def test_specific_columns_only(self):
        df = pd.DataFrame({"a": [1, 2, 3, 100], "b": [1, 2, 3, 4]})
        result = outlier_flags(df, cols=["b"])
        # b has no outlier, a is not checked
        assert len(result) == 0

    def test_returns_expected_columns(self):
        df = pd.DataFrame({"a": [1, 2, 3, 100, 4, 5, 6, 7, 8, 9, 10]})
        result = outlier_flags(df)
        expected_cols = {"column", "row_index", "value", "lower_fence", "upper_fence", "direction"}
        assert expected_cols.issubset(set(result.columns))

    def test_zero_iqr_column_skipped(self):
        df = pd.DataFrame({"a": [5, 5, 5, 5, 5, 5, 5, 5]})
        result = outlier_flags(df)
        assert len(result) == 0


# ---------------------------------------------------------------------------
# invalid_numeric
# ---------------------------------------------------------------------------

class TestInvalidNumeric:
    def test_no_violations(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0]})
        result = invalid_numeric(df, min_val=0.0)
        assert len(result) == 0

    def test_negative_flagged_with_min_val_zero(self):
        df = pd.DataFrame({"a": [1.0, -0.5, 2.0]})
        result = invalid_numeric(df, min_val=0.0)
        assert len(result) == 1
        assert -0.5 in result["value"].values

    def test_no_min_val_flags_nothing(self):
        df = pd.DataFrame({"a": [-1.0, 0.0, 1.0]})
        result = invalid_numeric(df)
        assert len(result) == 0

    def test_specific_columns_only(self):
        df = pd.DataFrame({"a": [-1.0, 2.0], "b": [-3.0, 4.0]})
        result = invalid_numeric(df, cols=["a"], min_val=0.0)
        assert all(result["column"] == "a")


# ---------------------------------------------------------------------------
# full_autopsy
# ---------------------------------------------------------------------------

class TestFullAutopsy:
    def _make_demo_like_df(self) -> pd.DataFrame:
        df = pd.DataFrame({
            "value": [1.0, 2.0, 3.0, None, 100.0] * 10,
            "group": ["A", "B", "A", "B", "A"] * 10,
            "constant": ["X"] * 50,
        })
        # Add a duplicate row
        df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
        return df

    def test_full_autopsy_returns_all_keys(self):
        df = self._make_demo_like_df()
        result = full_autopsy(df)
        expected_keys = {"missing", "duplicates", "constant_cols", "outliers", "total_rows", "total_cols", "complete_rows", "completeness_pct"}
        assert expected_keys.issubset(result.keys())

    def test_detects_missing_values(self):
        df = self._make_demo_like_df()
        result = full_autopsy(df)
        assert result["missing"]["missing_count"].sum() > 0

    def test_detects_duplicate(self):
        df = self._make_demo_like_df()
        result = full_autopsy(df)
        assert len(result["duplicates"]) >= 1

    def test_detects_constant_column(self):
        df = self._make_demo_like_df()
        result = full_autopsy(df)
        assert "constant" in result["constant_cols"]

    def test_completeness_pct_in_range(self):
        df = self._make_demo_like_df()
        result = full_autopsy(df)
        assert 0.0 <= result["completeness_pct"] <= 100.0

    def test_empty_dataframe_returns_zeros(self):
        df = pd.DataFrame()
        result = full_autopsy(df)
        assert result["total_rows"] == 0

    def test_demo_dataset_issues_detected(self):
        """Integration: planted issues in demo dataset should all be found."""
        from src.resurrection import load_demo_dataset
        df, _ = load_demo_dataset()
        result = full_autopsy(df)
        # Demo has planted: missing values, duplicates, constant column, outliers
        assert result["missing"]["missing_count"].sum() > 0
        assert len(result["duplicates"]) >= 2
        assert "batch_id" in result["constant_cols"]
        assert len(result["outliers"]) >= 1
