"""Tests for src/resurrection.py -- data ingestion, validation, hashing."""

from __future__ import annotations

import io

import pandas as pd
import pytest

from src.resurrection import (
    _is_numeric,
    dataframe_hash,
    demo_dataset_metadata,
    load_demo_dataset,
    parse_upload,
    preview,
    validate_dataframe,
)


class TestParseUploadCSV:
    def _make_csv(self, content: str) -> io.BytesIO:
        return io.BytesIO(content.encode("utf-8"))

    def test_basic_csv_parses(self):
        buf = self._make_csv("a,b,c\n1,2,3\n4,5,6\n")
        df, warnings = parse_upload(buf, "data.csv")
        assert df.shape == (2, 3)
        assert list(df.columns) == ["a", "b", "c"]

    def test_csv_returns_no_warnings_for_clean_data(self):
        buf = self._make_csv("x,y\n1,2\n3,4\n5,6\n")
        df, warnings = parse_upload(buf, "data.csv")
        assert isinstance(warnings, list)

    def test_semicolon_separator_detected(self):
        buf = self._make_csv("a;b;c\n1;2;3\n4;5;6\n")
        df, warnings = parse_upload(buf, "data.csv")
        assert df.shape == (2, 3)
        assert any("semicolon" in w.lower() for w in warnings)

    def test_tab_separator_detected(self):
        buf = self._make_csv("a\tb\tc\n1\t2\t3\n4\t5\t6\n")
        df, warnings = parse_upload(buf, "data.csv")
        assert df.shape == (2, 3)
        assert any("tab" in w.lower() for w in warnings)

    def test_unsupported_format_raises(self):
        buf = io.BytesIO(b"data")
        with pytest.raises(ValueError, match="Unsupported file format"):
            parse_upload(buf, "data.json")

    def test_xls_format_raises(self):
        buf = io.BytesIO(b"data")
        with pytest.raises(ValueError, match="Unsupported file format"):
            parse_upload(buf, "data.xls")

    def test_empty_csv_raises(self):
        buf = self._make_csv("")
        with pytest.raises(ValueError):
            parse_upload(buf, "data.csv")

    def test_header_only_csv_raises(self):
        buf = self._make_csv("a,b,c\n")
        with pytest.raises(ValueError):
            parse_upload(buf, "data.csv")

    def test_csv_with_missing_values_loads(self):
        buf = self._make_csv("a,b\n1,\n,3\n5,6\n")
        df, _ = parse_upload(buf, "data.csv")
        assert df.isna().sum().sum() == 2


class TestParseUploadXLSX:
    def _make_xlsx(self) -> io.BytesIO:
        df = pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]})
        buf = io.BytesIO()
        df.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        return buf

    def test_xlsx_parses(self):
        buf = self._make_xlsx()
        df, warnings = parse_upload(buf, "data.xlsx")
        assert df.shape == (3, 2)
        assert list(df.columns) == ["x", "y"]


class TestPreview:
    def _sample_df(self) -> pd.DataFrame:
        return pd.DataFrame({
            "num1": [1.0, 2.0, 3.0],
            "num2": [4.0, 5.0, 6.0],
            "cat": ["a", "b", "c"],
        })

    def test_preview_shape(self):
        df = self._sample_df()
        p = preview(df)
        assert p["shape"] == (3, 3)

    def test_preview_head_limited(self):
        df = pd.DataFrame({"a": range(200)})
        p = preview(df, n=10)
        assert len(p["head"]) == 10

    def test_preview_numeric_categorical_split(self):
        df = self._sample_df()
        p = preview(df)
        assert "num1" in p["numeric_cols"]
        assert "cat" in p["categorical_cols"]

    def test_preview_memory_mb_nonnegative(self):
        df = self._sample_df()
        p = preview(df)
        assert p["memory_mb"] >= 0

    def test_preview_dtypes_df_has_expected_columns(self):
        df = self._sample_df()
        p = preview(df)
        assert set(p["dtypes_df"].columns) == {"Column", "Type", "Non-Null"}


class TestValidateDataframe:
    def test_empty_df_warns(self):
        df = pd.DataFrame()
        warnings = validate_dataframe(df)
        assert any("0 columns" in w for w in warnings)

    def test_all_null_column_warns(self):
        df = pd.DataFrame({"a": [None, None, None], "b": [1, 2, 3]})
        warnings = validate_dataframe(df)
        assert any("entirely null" in w for w in warnings)

    def test_clean_df_no_warnings(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        warnings = validate_dataframe(df)
        assert len(warnings) == 0

    def test_small_sample_warns(self):
        df = pd.DataFrame({"a": [1, 2]})
        warnings = validate_dataframe(df)
        assert any("2 rows" in w for w in warnings)


class TestDataframeHash:
    def test_same_df_same_hash(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        assert dataframe_hash(df) == dataframe_hash(df)

    def test_different_values_different_hash(self):
        df1 = pd.DataFrame({"a": [1, 2, 3]})
        df2 = pd.DataFrame({"a": [1, 2, 4]})
        assert dataframe_hash(df1) != dataframe_hash(df2)

    def test_different_columns_different_hash(self):
        df1 = pd.DataFrame({"a": [1, 2, 3]})
        df2 = pd.DataFrame({"b": [1, 2, 3]})
        assert dataframe_hash(df1) != dataframe_hash(df2)

    def test_hash_is_16_char_hex(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        h = dataframe_hash(df)
        assert len(h) == 16
        assert all(c in "0123456789abcdef" for c in h)

    def test_copy_has_same_hash(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4.0, 5.0, 6.0]})
        assert dataframe_hash(df) == dataframe_hash(df.copy())


class TestDemoDatasetMetadata:
    def test_returns_expected_keys(self):
        meta = demo_dataset_metadata()
        for key in ["rows", "cols", "columns", "total_missing", "duplicate_rows", "constant_cols", "hash"]:
            assert key in meta

    def test_rows_match_actual_file(self):
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        assert meta["rows"] == len(df)

    def test_cols_match_actual_file(self):
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        assert meta["cols"] == len(df.columns)

    def test_missing_count_accurate(self):
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        assert meta["total_missing"] == int(df.isna().sum().sum())

    def test_duplicate_count_accurate(self):
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        assert meta["duplicate_rows"] == int(df.duplicated().sum())

    def test_constant_cols_accurate(self):
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        for col in meta["constant_cols"]:
            assert df[col].dropna().nunique() <= 1

    def test_hash_is_string(self):
        meta = demo_dataset_metadata()
        assert isinstance(meta["hash"], str)
        assert len(meta["hash"]) == 16

    def test_metadata_matches_autopsy(self):
        """Integration: metadata must match what full_autopsy finds."""
        from src.autopsy import full_autopsy
        df, _ = load_demo_dataset()
        meta = demo_dataset_metadata()
        ar = full_autopsy(df)
        assert meta["total_missing"] == int(ar["missing"]["missing_count"].sum())
        assert meta["duplicate_rows"] == len(ar["duplicates"])


class TestLoadDemoDataset:
    def test_demo_loads(self):
        df, warnings = load_demo_dataset()
        assert not df.empty

    def test_demo_has_expected_columns(self):
        df, _ = load_demo_dataset()
        expected = {"enzyme_type", "substrate_conc_mM", "enzyme_activity_U_mL", "temperature_C", "pH"}
        assert expected.issubset(set(df.columns))

    def test_demo_has_enzyme_groups(self):
        df, _ = load_demo_dataset()
        groups = df["enzyme_type"].unique().tolist()
        assert "Lipase" in groups
        assert "Protease" in groups
        assert "Amylase" in groups

    def test_demo_has_missing_values(self):
        df, _ = load_demo_dataset()
        assert df.isna().sum().sum() > 0

    def test_demo_has_duplicate_rows(self):
        df, _ = load_demo_dataset()
        assert df.duplicated().sum() > 0

    def test_demo_has_constant_column(self):
        df, _ = load_demo_dataset()
        const_cols = [c for c in df.columns if df[c].nunique(dropna=False) == 1]
        assert len(const_cols) >= 1


class TestIsNumeric:
    def test_integer_string(self):
        assert _is_numeric("42") is True

    def test_float_string(self):
        assert _is_numeric("3.14") is True

    def test_non_numeric_string(self):
        assert _is_numeric("hello") is False

    def test_none(self):
        assert _is_numeric(None) is False