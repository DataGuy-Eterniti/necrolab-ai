"""Tests for src/reporter.py — report generation."""

from __future__ import annotations

import pandas as pd
import pytest

from src.reporter import generate_html_report, generate_markdown_report


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _sample_df() -> pd.DataFrame:
    return pd.DataFrame({
        "value": [1.0, 2.0, 3.0, 4.0, 5.0],
        "group": ["A", "B", "A", "B", "A"],
    })


def _sample_autopsy() -> dict:
    return {
        "missing": pd.DataFrame({"column": ["value"], "missing_count": [0], "missing_pct": [0.0], "dtype": ["float64"]}),
        "duplicates": pd.DataFrame(),
        "constant_cols": [],
        "outliers": pd.DataFrame(),
        "total_rows": 5,
        "total_cols": 2,
        "complete_rows": 5,
        "completeness_pct": 100.0,
    }


def _sample_ttest_result() -> dict:
    return {
        "test": "Welch's t-test",
        "t": 2.5,
        "p_value": 0.03,
        "df": 8.0,
        "cohens_d": 0.85,
        "cohens_d_magnitude": "large",
        "mean_a": 10.0,
        "mean_b": 8.0,
        "n_a": 5,
        "n_b": 5,
        "label_a": "Control",
        "label_b": "Treatment",
        "significant": True,
        "interpretation": "Groups differ significantly.",
        "limitations": ["Small sample size."],
        "normality_a": {"interpretation": "Normal."},
        "normality_b": {"interpretation": "Normal."},
        "error": None,
    }


def _sample_literature() -> list[dict]:
    return [
        {
            "title": "Enzyme kinetics study",
            "authors": "Smith J, Jones A",
            "journal": "Biochem J",
            "year": "2020",
            "doi": "10.1234/test.001",
            "pmid": "12345678",
            "source_url": "https://doi.org/10.1234/test.001",
        }
    ]


# ---------------------------------------------------------------------------
# HTML Report
# ---------------------------------------------------------------------------

class TestGenerateHTMLReport:
    def test_returns_string(self):
        html = generate_html_report(
            "test.csv", _sample_df(), _sample_autopsy(), [_sample_ttest_result()],
            _sample_literature(), "_No transformations applied._"
        )
        assert isinstance(html, str)

    def test_contains_dataset_name(self):
        html = generate_html_report(
            "my_dataset.csv", _sample_df(), _sample_autopsy(), None, None, ""
        )
        assert "my_dataset.csv" in html

    def test_contains_statistical_results_section(self):
        html = generate_html_report(
            "test.csv", _sample_df(), _sample_autopsy(), [_sample_ttest_result()],
            None, ""
        )
        assert "Statistical Results" in html

    def test_contains_literature_section(self):
        html = generate_html_report(
            "test.csv", _sample_df(), None, None, _sample_literature(), ""
        )
        assert "Literature Sources" in html
        assert "Enzyme kinetics study" in html

    def test_contains_limitations_section(self):
        html = generate_html_report(
            "test.csv", _sample_df(), None, None, None, "",
            limitations=["Sample size is small."]
        )
        assert "Limitations" in html
        assert "Sample size is small." in html

    def test_contains_audit_section(self):
        audit_md = "| 1 | remove_duplicates | 10 | 8 | 2 rows | 2024-01-01T00:00:00Z |"
        html = generate_html_report(
            "test.csv", _sample_df(), None, None, None, audit_md
        )
        assert "Transformation Audit Trail" in html

    def test_contains_doi_link(self):
        html = generate_html_report(
            "test.csv", _sample_df(), None, None, _sample_literature(), ""
        )
        assert "doi.org/10.1234/test.001" in html

    def test_valid_html_structure(self):
        html = generate_html_report("test.csv", _sample_df(), None, None, None, "")
        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "</html>" in html
        assert "<body" in html
        assert "</body>" in html

    def test_no_fabricated_data_disclaimer(self):
        html = generate_html_report("test.csv", _sample_df(), None, None, None, "")
        assert "No findings are fabricated" in html

    def test_ttest_p_value_in_report(self):
        html = generate_html_report(
            "test.csv", _sample_df(), None, [_sample_ttest_result()], None, ""
        )
        assert "0.03" in html

    def test_cohens_d_in_report(self):
        html = generate_html_report(
            "test.csv", _sample_df(), None, [_sample_ttest_result()], None, ""
        )
        assert "Cohen" in html

    def test_none_autopsy_does_not_crash(self):
        html = generate_html_report("test.csv", _sample_df(), None, None, None, "")
        assert isinstance(html, str)

    def test_empty_dataset_handled(self):
        df = pd.DataFrame({"a": [], "b": []})
        html = generate_html_report("empty.csv", df, None, None, None, "")
        assert isinstance(html, str)


# ---------------------------------------------------------------------------
# Markdown Report
# ---------------------------------------------------------------------------

class TestGenerateMarkdownReport:
    def test_returns_string(self):
        md = generate_markdown_report("test.csv", _sample_df(), None, None, None, "")
        assert isinstance(md, str)

    def test_contains_title(self):
        md = generate_markdown_report("test.csv", _sample_df(), None, None, None, "")
        assert "NecroLab AI" in md

    def test_contains_dataset_name(self):
        md = generate_markdown_report("my_data.csv", _sample_df(), None, None, None, "")
        assert "my_data.csv" in md

    def test_contains_limitations(self):
        md = generate_markdown_report(
            "test.csv", _sample_df(), None, None, None, "",
            limitations=["Watch out for bias."]
        )
        assert "Watch out for bias." in md

    def test_contains_literature_references(self):
        md = generate_markdown_report(
            "test.csv", _sample_df(), None, None, _sample_literature(), ""
        )
        assert "Enzyme kinetics study" in md

    def test_contains_ttest_result(self):
        md = generate_markdown_report(
            "test.csv", _sample_df(), None, [_sample_ttest_result()], None, ""
        )
        assert "t-test" in md.lower()

    def test_disclaimer_present(self):
        md = generate_markdown_report("test.csv", _sample_df(), None, None, None, "")
        assert "No findings are fabricated" in md

    def test_methods_section_when_tests_run(self):
        md = generate_markdown_report(
            "test.csv", _sample_df(), None, [_sample_ttest_result()], None, ""
        )
        assert "Methods" in md
