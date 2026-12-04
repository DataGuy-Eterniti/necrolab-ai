"""Tests for src/reproducibility.py -- reproducibility manifest."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from src.reproducibility import ReproducibilityManifest


class TestReproducibilityManifest:
    def _sample_df(self) -> pd.DataFrame:
        return pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})

    def test_init_sets_dataset_name(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        assert m.dataset_name == "test.csv"

    def test_init_computes_hash(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        assert isinstance(m.dataset_hash, str)
        assert len(m.dataset_hash) == 16

    def test_to_dict_has_required_keys(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        d = m.to_dict()
        for key in ["app", "competition", "created_at", "dataset", "transformations", "statistical_tests", "software_versions"]:
            assert key in d

    def test_to_dict_dataset_name(self):
        m = ReproducibilityManifest("my_data.csv", self._sample_df())
        d = m.to_dict()
        assert d["dataset"]["name"] == "my_data.csv"

    def test_record_test_appends(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        result = {"test": "Welch s t-test", "p_value": 0.03, "cohens_d": 0.8, "error": None}
        m.record_test(result)
        assert len(m.statistical_tests) == 1

    def test_record_test_excludes_normality_detail(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        result = {
            "test": "Welch s t-test",
            "p_value": 0.03,
            "normality_a": {"interpretation": "Normal."},
            "normality_b": {"interpretation": "Normal."},
        }
        m.record_test(result)
        recorded = m.statistical_tests[0]
        assert "normality_a" not in recorded
        assert "normality_b" not in recorded

    def test_to_json_valid(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        js = m.to_json()
        parsed = json.loads(js)
        assert "app" in parsed

    def test_different_dfs_different_hashes(self):
        df1 = pd.DataFrame({"a": [1, 2, 3]})
        df2 = pd.DataFrame({"a": [4, 5, 6]})
        m1 = ReproducibilityManifest("test.csv", df1)
        m2 = ReproducibilityManifest("test.csv", df2)
        assert m1.dataset_hash != m2.dataset_hash

    def test_software_versions_present(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        d = m.to_dict()
        assert "pandas" in d["software_versions"]
        assert "scipy" in d["software_versions"]

    def test_to_dict_with_audit_entries(self):
        m = ReproducibilityManifest("test.csv", self._sample_df())
        audit = [{"operation": "remove_duplicates", "rows_before": 5, "rows_after": 4}]
        d = m.to_dict(audit_entries=audit)
        assert d["transformations"] == audit