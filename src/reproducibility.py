"""
Reproducibility manifest -- records dataset hash, transformation history,
and statistical parameters so analyses can be reproduced exactly.
"""

from __future__ import annotations

import datetime
import json

import pandas as pd

from src.resurrection import dataframe_hash


class ReproducibilityManifest:
    """Accumulates provenance information for a single analysis session."""

    def __init__(self, dataset_name: str, df: pd.DataFrame) -> None:
        import scipy
        import numpy as np
        self.dataset_name = dataset_name
        self.dataset_hash = dataframe_hash(df)
        self.created_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        self.statistical_tests: list[dict] = []
        self.software_versions = {
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "python": _python_version(),
        }

    def record_test(self, result: dict) -> None:
        """Record a statistical test result (omits large nested sub-dicts)."""
        slim = {k: v for k, v in result.items() if k not in ("normality_a", "normality_b")}
        slim["recorded_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        self.statistical_tests.append(slim)

    def to_dict(self, audit_entries: list[dict] | None = None) -> dict:
        return {
            "app": "NecroLab AI",
            "competition": "Kiroween 2026 -- Frankenstein",
            "created_at": self.created_at,
            "dataset": {
                "name": self.dataset_name,
                "content_hash_sha256_prefix": self.dataset_hash,
            },
            "transformations": audit_entries or [],
            "statistical_tests": self.statistical_tests,
            "software_versions": self.software_versions,
        }

    def to_json(self, audit_entries: list[dict] | None = None, indent: int = 2) -> str:
        return json.dumps(self.to_dict(audit_entries), indent=indent, default=str)


def _python_version() -> str:
    import sys
    v = sys.version_info
    return f"{v.major}.{v.minor}.{v.micro}"