"""
Evidence Fusion — Europe PMC literature search with session caching and graceful failure.

No citations are fabricated. All metadata comes directly from the Europe PMC REST API.
"""

from __future__ import annotations

import time
from typing import Optional

import requests

_EUPMC_ENDPOINT = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
_TIMEOUT_SECONDS = 10
_MAX_RESULTS = 10

# Module-level simple dict cache (key = (query, max_results))
_cache: dict[tuple, tuple] = {}  # (query, max_results) -> (results, timestamp)
_CACHE_TTL = 300  # seconds


def search_eupmc(query: str, max_results: int = _MAX_RESULTS) -> tuple[list[dict], Optional[str]]:
    """
    Search Europe PMC for publications matching *query*.

    Parameters
    ----------
    query : str
        Free-text search query.
    max_results : int
        Maximum publications to return (default 10, max 25).

    Returns
    -------
    results : list[dict]
        Each dict has: title, authors, journal, year, doi, pmid, source_url
    error : str or None
        Error message if the request failed; None on success.
    """
    query = query.strip()
    if not query:
        return [], "Search query is empty."

    max_results = min(max_results, 25)
    cache_key = (query.lower(), max_results)

    # Return cached result if fresh
    if cache_key in _cache:
        cached_results, cached_time = _cache[cache_key]
        if time.time() - cached_time < _CACHE_TTL:
            return cached_results, None

    params = {
        "query": query,
        "format": "json",
        "pageSize": max_results,
        "resultType": "core",
        "sort": "CITED desc",
    }

    try:
        resp = requests.get(_EUPMC_ENDPOINT, params=params, timeout=_TIMEOUT_SECONDS)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        return [], f"Europe PMC request timed out after {_TIMEOUT_SECONDS} seconds."
    except requests.exceptions.ConnectionError:
        return [], "Could not connect to Europe PMC. Check your internet connection."
    except requests.exceptions.HTTPError as exc:
        return [], f"Europe PMC returned HTTP {exc.response.status_code}: {exc.response.reason}."
    except requests.exceptions.RequestException as exc:
        return [], f"Europe PMC request failed: {exc}."

    try:
        data = resp.json()
    except ValueError:
        return [], "Europe PMC returned malformed JSON."

    try:
        hits = data.get("resultList", {}).get("result", [])
    except (AttributeError, TypeError):
        return [], "Europe PMC response had unexpected structure."

    results = []
    for hit in hits:
        try:
            parsed = _format_citation(hit)
            if parsed:
                results.append(parsed)
        except Exception:  # noqa: BLE001
            continue  # skip malformed individual records

    _cache[cache_key] = (results, time.time())
    return results, None


def clear_cache() -> None:
    """Clear the in-process citation cache."""
    _cache.clear()


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _format_citation(hit: dict) -> Optional[dict]:
    """
    Extract structured citation fields from a Europe PMC result record.

    Returns None if the record lacks title or source information.
    """
    title = (hit.get("title") or "").strip().rstrip(".")
    if not title:
        return None

    # Authors: authorString or first/last from authorList
    authors = hit.get("authorString", "")
    if not authors:
        author_list = hit.get("authorList", {}).get("author", [])
        if author_list:
            names = [a.get("fullName") or a.get("lastName", "") for a in author_list[:3]]
            authors = ", ".join(n for n in names if n)
            if len(hit.get("authorList", {}).get("author", [])) > 3:
                authors += " et al."

    journal = hit.get("journalTitle") or hit.get("bookOrReportDetails", {}).get("publisher", "") or ""
    year = hit.get("pubYear") or ""
    doi = hit.get("doi") or ""
    pmid = hit.get("pmid") or ""
    source_id = hit.get("id") or ""

    # Build source URL: prefer DOI, fall back to PMC/PMID, then Europe PMC
    if doi:
        source_url = f"https://doi.org/{doi}"
    elif pmid:
        source_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    elif source_id:
        source_url = f"https://europepmc.org/article/MED/{source_id}"
    else:
        source_url = "https://europepmc.org"

    return {
        "title": title,
        "authors": authors,
        "journal": journal,
        "year": str(year),
        "doi": doi,
        "pmid": str(pmid) if pmid else "",
        "source_url": source_url,
    }
