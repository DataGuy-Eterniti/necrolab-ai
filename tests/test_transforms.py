"""Tests for src/transforms.py — explicit transformations with audit trail."""

from __future__ import annotations

import pandas as pd
import pytest

from src.transforms import (
    TransformAudit,
    drop_constant_columns,
    remove_duplicates,
    remove_missing_rows,
)


# ---------------------------------------------------------------------------
# TransformAudit
# ---------------------------------------------------------------------------

class TestTransformAudit:
    def _make_audit_with_entry(self) -> TransformAudit:
        audit = TransformAudit()
        df_before = pd.DataFrame({"a": [1, 2, 3, 4]})
        df_after = pd.DataFrame({"a": [1, 2, 3]})
        audit.add("test_op", {"key": "val"}, df_before, df_after)
        return audit

    def test_add_creates_entry(self):
        audit = self._make_audit_with_entry()
        assert len(audit.entries) == 1

    def test_entry_has_expected_keys(self):
        audit = self._make_audit_with_entry()
        entry = audit.entries[0]
        for key in ["operation", "params", "rows_before", "rows_after", "rows_removed", "timestamp_utc"]:
            assert key in entry

    def test_rows_removed_calculated(self):
        audit = self._make_audit_with_entry()
        assert audit.entries[0]["rows_removed"] == 1

    def test_to_dict_returns_list(self):
        audit = self._make_audit_with_entry()
        result = audit.to_dict()
        assert isinstance(result, list)
        assert len(result) == 1

    def test_to_markdown_no_entries(self):
        audit = TransformAudit()
        md = audit.to_markdown()
        assert "No transformations" in md

    def test_to_markdown_with_entries(self):
        audit = self._make_audit_with_entry()
        md = audit.to_markdown()
        assert "test_op" in md

    def test_len(self):
        audit = TransformAudit()
        assert len(audit) == 0
        df_before = pd.DataFrame({"a": [1, 2, 3]})
        df_after = pd.DataFrame({"a": [1, 2]})
        audit.add("op1", {}, df_before, df_after)
        assert len(audit) == 1

    def test_multiple_entries_accumulate(self):
        audit = TransformAudit()
        df = pd.DataFrame({"a": [1, 2, 3]})
        audit.add("op1", {}, df, df)
        audit.add("op2", {}, df, df)
        assert len(audit) == 2


# ---------------------------------------------------------------------------
# remove_missing_rows
# ---------------------------------------------------------------------------

class TestRemoveMissingRows:
    def test_removes_rows_with_missing(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0], "b": [4.0, 5.0, None]})
        audit = TransformAudit()
        result = remove_missing_rows(df, audit)
        assert len(result) == 1
        assert result.iloc[0]["a"] == 1.0

    def test_original_not_modified(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0]})
        audit = TransformAudit()
        _ = remove_missing_rows(df, audit)
        assert len(df) == 3

    def test_specific_cols_only(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0], "b": [None, 5.0, 6.0]})
        audit = TransformAudit()
        result = remove_missing_rows(df, audit, cols=["a"])
        # Drops rows where 'a' is null — only row 1
        assert len(result) == 2

    def test_audit_entry_created(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0]})
        audit = TransformAudit()
        _ = remove_missing_rows(df, audit)
        assert len(audit) == 1
        assert audit.entries[0]["operation"] == "remove_missing_rows"

    def test_no_missing_no_rows_removed(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0]})
        audit = TransformAudit()
        result = remove_missing_rows(df, audit)
        assert len(result) == 3
        assert audit.entries[0]["rows_removed"] == 0

    def test_index_reset(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0]})
        audit = TransformAudit()
        result = remove_missing_rows(df, audit)
        assert list(result.index) == list(range(len(result)))


# ---------------------------------------------------------------------------
# remove_duplicates
# ---------------------------------------------------------------------------

class TestRemoveDuplicates:
    def test_removes_duplicate_rows(self):
        df = pd.DataFrame({"a": [1, 2, 1], "b": [4, 5, 4]})
        audit = TransformAudit()
        result = remove_duplicates(df, audit)
        assert len(result) == 2

    def test_original_not_modified(self):
        df = pd.DataFrame({"a": [1, 1, 2]})
        original_len = len(df)
        audit = TransformAudit()
        _ = remove_duplicates(df, audit)
        assert len(df) == original_len

    def test_audit_entry_created(self):
        df = pd.DataFrame({"a": [1, 1, 2]})
        audit = TransformAudit()
        _ = remove_duplicates(df, audit)
        assert len(audit) == 1
        assert audit.entries[0]["operation"] == "remove_duplicates"

    def test_no_duplicates_no_rows_removed(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        audit = TransformAudit()
        result = remove_duplicates(df, audit)
        assert len(result) == 3
        assert audit.entries[0]["rows_removed"] == 0

    def test_keeps_first_occurrence(self):
        df = pd.DataFrame({"a": [1, 2, 1], "b": ["x", "y", "x"]})
        audit = TransformAudit()
        result = remove_duplicates(df, audit)
        assert result.iloc[0]["a"] == 1
        assert result.iloc[1]["a"] == 2


# ---------------------------------------------------------------------------
# drop_constant_columns
# ---------------------------------------------------------------------------

class TestDropConstantColumns:
    def test_drops_constant_column(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "x", "x"]})
        audit = TransformAudit()
        result = drop_constant_columns(df, audit)
        assert "b" not in result.columns
        assert "a" in result.columns

    def test_original_not_modified(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "x", "x"]})
        original_cols = list(df.columns)
        audit = TransformAudit()
        _ = drop_constant_columns(df, audit)
        assert list(df.columns) == original_cols

    def test_no_constant_nothing_dropped(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        audit = TransformAudit()
        result = drop_constant_columns(df, audit)
        assert list(result.columns) == list(df.columns)

    def test_audit_records_dropped_columns(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "x", "x"]})
        audit = TransformAudit()
        _ = drop_constant_columns(df, audit)
        assert "b" in audit.entries[0]["params"]["dropped"]

    def test_all_null_column_dropped(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [None, None, None]})
        audit = TransformAudit()
        result = drop_constant_columns(df, audit)
        assert "b" not in result.columns
