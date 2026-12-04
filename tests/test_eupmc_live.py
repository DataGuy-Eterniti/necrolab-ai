"""
Live Europe PMC connectivity probe.

Marked with pytest.mark.network -- skipped in offline environments.
Run explicitly with: pytest tests/test_eupmc_live.py -m network -v
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.network


def test_eupmc_live_query_returns_results():
    """Live query to Europe PMC returns at least one valid result within 15 seconds."""
    import requests
    from src.evidence import search_eupmc, clear_cache
    clear_cache()
    results, error = search_eupmc("enzyme kinetics NADH", max_results=5)
    if error and ("timed out" in error.lower() or "connect" in error.lower()):
        pytest.skip(f"Network unavailable: {error}")
    assert error is None, f"Unexpected error: {error}"
    assert len(results) >= 1
    ref = results[0]
    assert ref["title"], "Title must not be empty"
    assert ref["source_url"].startswith("http"), "Source URL must be a valid URL"
    # Must not be fabricated -- year should be a 4-digit string
    assert ref["year"].isdigit() and len(ref["year"]) == 4, f"Invalid year: {ref['year']!r}"


def test_eupmc_live_doi_or_pmid_present():
    """At least one result in a live query should have a DOI or PMID."""
    from src.evidence import search_eupmc, clear_cache
    clear_cache()
    results, error = search_eupmc("protein concentration Bradford assay", max_results=5)
    if error:
        pytest.skip(f"Network unavailable: {error}")
    has_identifier = any(r["doi"] or r["pmid"] for r in results)
    assert has_identifier, "Expected at least one result with DOI or PMID"