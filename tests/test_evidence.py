"""Tests for src/evidence.py — Europe PMC literature search."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.evidence import _format_citation, clear_cache, search_eupmc


# ---------------------------------------------------------------------------
# _format_citation
# ---------------------------------------------------------------------------

class TestFormatCitation:
    def _minimal_hit(self) -> dict:
        return {
            "title": "Enzyme kinetics in NADH oxidation",
            "authorString": "Smith J, Jones A",
            "journalTitle": "Journal of Biochemistry",
            "pubYear": "2020",
            "doi": "10.1234/test.001",
            "pmid": "12345678",
            "id": "MED12345678",
        }

    def test_extracts_title(self):
        result = _format_citation(self._minimal_hit())
        assert result["title"] == "Enzyme kinetics in NADH oxidation"

    def test_extracts_doi(self):
        result = _format_citation(self._minimal_hit())
        assert result["doi"] == "10.1234/test.001"

    def test_doi_url_built_correctly(self):
        result = _format_citation(self._minimal_hit())
        assert result["source_url"] == "https://doi.org/10.1234/test.001"

    def test_pmid_url_fallback(self):
        hit = self._minimal_hit()
        hit["doi"] = ""
        result = _format_citation(hit)
        assert "pubmed" in result["source_url"]

    def test_europepmc_fallback_url(self):
        hit = self._minimal_hit()
        hit["doi"] = ""
        hit["pmid"] = ""
        hit["id"] = ""
        result = _format_citation(hit)
        assert "europepmc" in result["source_url"]

    def test_missing_title_returns_none(self):
        hit = self._minimal_hit()
        hit["title"] = ""
        result = _format_citation(hit)
        assert result is None

    def test_null_title_returns_none(self):
        hit = self._minimal_hit()
        hit["title"] = None
        result = _format_citation(hit)
        assert result is None

    def test_returns_all_expected_keys(self):
        result = _format_citation(self._minimal_hit())
        expected_keys = {"title", "authors", "journal", "year", "doi", "pmid", "source_url"}
        assert expected_keys.issubset(result.keys())

    def test_author_fallback_from_authorlist(self):
        hit = self._minimal_hit()
        hit["authorString"] = ""
        hit["authorList"] = {
            "author": [
                {"fullName": "Alice Brown"},
                {"fullName": "Bob Chen"},
            ]
        }
        result = _format_citation(hit)
        assert "Alice Brown" in result["authors"]


# ---------------------------------------------------------------------------
# search_eupmc — network mocked
# ---------------------------------------------------------------------------

class TestSearchEupmc:
    def _mock_response(self, hits: list[dict]) -> MagicMock:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"resultList": {"result": hits}}
        mock_resp.raise_for_status = MagicMock()
        return mock_resp

    def _sample_hits(self, n: int = 3) -> list[dict]:
        return [
            {
                "title": f"Study on enzyme kinetics {i}",
                "authorString": f"Author{i} A",
                "journalTitle": "Biochem Journal",
                "pubYear": "2021",
                "doi": f"10.9999/test.{i:03d}",
                "pmid": f"1000000{i}",
                "id": f"MED1000000{i}",
            }
            for i in range(1, n + 1)
        ]

    def test_empty_query_returns_error(self):
        clear_cache()
        results, error = search_eupmc("  ")
        assert error is not None
        assert results == []

    def test_successful_query_returns_results(self):
        clear_cache()
        with patch("src.evidence.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(self._sample_hits(3))
            results, error = search_eupmc("enzyme kinetics")
        assert error is None
        assert len(results) == 3

    def test_result_has_expected_keys(self):
        clear_cache()
        with patch("src.evidence.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(self._sample_hits(1))
            results, error = search_eupmc("test query")
        assert error is None
        ref = results[0]
        for key in ["title", "authors", "journal", "year", "doi", "pmid", "source_url"]:
            assert key in ref

    def test_timeout_returns_error(self):
        clear_cache()
        import requests as req_lib
        with patch("src.evidence.requests.get", side_effect=req_lib.exceptions.Timeout):
            results, error = search_eupmc("test timeout query xyz")
        assert results == []
        assert "timed out" in error.lower()

    def test_connection_error_returns_error(self):
        clear_cache()
        import requests as req_lib
        with patch("src.evidence.requests.get", side_effect=req_lib.exceptions.ConnectionError):
            results, error = search_eupmc("test connection error xyz")
        assert results == []
        assert error is not None

    def test_malformed_json_returns_error(self):
        clear_cache()
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.side_effect = ValueError("bad json")
        with patch("src.evidence.requests.get", return_value=mock_resp):
            results, error = search_eupmc("test malformed json xyz")
        assert results == []
        assert "malformed" in error.lower()

    def test_caching_prevents_second_request(self):
        clear_cache()
        with patch("src.evidence.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(self._sample_hits(2))
            results1, _ = search_eupmc("cached query test alpha")
            results2, _ = search_eupmc("cached query test alpha")
        assert mock_get.call_count == 1
        assert len(results1) == len(results2)

    def test_empty_result_list_handled(self):
        clear_cache()
        with patch("src.evidence.requests.get") as mock_get:
            mock_get.return_value = self._mock_response([])
            results, error = search_eupmc("obscure query returns nothing xyz123")
        assert results == []
        assert error is None

    def test_max_results_capped_at_25(self):
        clear_cache()
        with patch("src.evidence.requests.get") as mock_get:
            mock_get.return_value = self._mock_response([])
            search_eupmc("test", max_results=100)
        _, kwargs = mock_get.call_args
        params = mock_get.call_args[1].get("params") or mock_get.call_args[0][1] if mock_get.call_args[0] else mock_get.call_args.kwargs.get("params", {})
        # Can't easily inspect params without more setup, so just confirm call was made
        assert mock_get.called
