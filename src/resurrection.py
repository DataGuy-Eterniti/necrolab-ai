"""
Data Resurrection — ingestion, validation, preview, synthetic demo dataset.

No data is modified here. All functions are read-only with respect to their inputs.
"""

from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_DATA_DIR = Path(__file__).parent.parent / "data"
_DEMO_PATH = _DATA_DIR / "demo_enzyme_kinetics.csv"


def parse_upload(file_object: Any, filename: str) -> tuple[pd.DataFrame, list[str]]:
    """Parse a CSV or XLSX file object into a DataFrame."""
    warnings: list[str] = []
    name = filename.lower()
    try:
        if name.endswith(".csv"):
            df = _parse_csv(file_object, warnings)
        elif name.endswith(".xlsx"):
            df = _parse_excel(file_object, warnings)
        else:
            raise ValueError(f"Unsupported file format: {filename!r}. Use CSV or XLSX.")
    except (ValueError, TypeError) as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:
        raise ValueError(f"Could not parse {filename!r}: {exc}") from exc
    if df.empty:
        raise ValueError(f"{filename!r} produced an empty DataFrame after parsing.")
    extra = validate_dataframe(df)
    warnings.extend(extra)
    return df, warnings


def preview(df: pd.DataFrame, n: int = 100) -> dict:
    """Return a summary dictionary for display."""
    dtype_df = pd.DataFrame({
        "Column": df.columns,
        "Type": df.dtypes.astype(str).values,
        "Non-Null": df.notna().sum().values,
    })
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(exclude="number").columns.tolist()
    memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
    return {
        "head": df.head(n),
        "dtypes_df": dtype_df,
        "shape": df.shape,
        "memory_mb": round(memory_mb, 3),
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
    }


def load_demo_dataset() -> tuple[pd.DataFrame, list[str]]:
    """Load the synthetic biochemical demonstration dataset."""
    if not _DEMO_PATH.exists():
        raise FileNotFoundError(
            f"Demo dataset not found at {_DEMO_PATH}. "
            "Regenerate it with: python -c 'from src.resurrection import _regenerate_demo; _regenerate_demo()'"
        )
    df = pd.read_csv(_DEMO_PATH)
    return df, []


def validate_dataframe(df: pd.DataFrame) -> list[str]:
    """Return non-fatal warnings. Does not modify."""
    warnings: list[str] = []
    if df.shape[0] == 0:
        warnings.append("Dataset contains 0 rows.")
    if df.shape[1] == 0:
        warnings.append("Dataset contains 0 columns.")
    if df.shape[0] < 3:
        warnings.append(f"Only {df.shape[0]} rows -- most statistical tests require n>=3.")
    dupes = df.columns[df.columns.duplicated()].tolist()
    if dupes:
        warnings.append(f"Duplicate column names detected: {dupes}. Only the first occurrence is used.")
    null_cols = df.columns[df.isna().all()].tolist()
    if null_cols:
        warnings.append(f"Columns entirely null: {null_cols}.")
    for col in df.select_dtypes(include="object").columns:
        sample = df[col].dropna().head(50)
        numeric_count = sum(1 for v in sample if _is_numeric(v))
        if 0 < numeric_count < len(sample):
            warnings.append(
                f"Column '{col}' has mixed types ({numeric_count}/{len(sample)} sample values parse as numeric). "
                "Consider specifying column types."
            )
    return warnings


def dataframe_hash(df: pd.DataFrame) -> str:
    """Return a 16-char SHA-256 hex prefix of the DataFrame content and schema."""
    hasher = hashlib.sha256()
    hasher.update("|".join(f"{c}:{t}" for c, t in zip(df.columns, df.dtypes)).encode())
    hasher.update(b"\n")
    hasher.update(df.to_csv(index=False).encode("utf-8", errors="replace"))
    return hasher.hexdigest()[:16]


def demo_dataset_metadata() -> dict:
    """Return verified metadata by reading the actual demo file. Never hardcodes counts."""
    df, _ = load_demo_dataset()
    missing_per_col = df.isna().sum()
    constant_cols = [c for c in df.columns if df[c].dropna().nunique() <= 1]
    return {
        "rows": len(df),
        "cols": len(df.columns),
        "columns": list(df.columns),
        "total_missing": int(missing_per_col.sum()),
        "missing_per_col": {c: int(v) for c, v in missing_per_col.items() if v > 0},
        "duplicate_rows": int(df.duplicated().sum()),
        "constant_cols": constant_cols,
        "hash": dataframe_hash(df),
    }


def _parse_csv(file_object: Any, warnings: list[str]) -> pd.DataFrame:
    content = file_object.read() if hasattr(file_object, "read") else file_object
    if isinstance(content, str):
        content = content.encode("utf-8")
    try:
        first_line = content.split(b"\n")[0].decode("utf-8", errors="replace")
    except Exception:
        first_line = ""
    sep = ","
    if first_line.count(";") > first_line.count(","):
        sep = ";"
        warnings.append("Detected semicolon separator in CSV.")
    elif first_line.count("\t") > first_line.count(","):
        sep = "\t"
        warnings.append("Detected tab separator in CSV.")
    for encoding in ("utf-8", "latin-1", "utf-8-sig"):
        try:
            df = pd.read_csv(io.BytesIO(content), sep=sep, encoding=encoding, low_memory=False)
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode CSV with UTF-8, Latin-1, or UTF-8-BOM encodings.")


def _parse_excel(file_object: Any, warnings: list[str]) -> pd.DataFrame:
    content = file_object.read() if hasattr(file_object, "read") else file_object
    xf = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
    if len(xf.sheet_names) > 1:
        warnings.append(
            f"Workbook has {len(xf.sheet_names)} sheets: {xf.sheet_names}. Reading first sheet only."
        )
    return pd.read_excel(io.BytesIO(content), sheet_name=0, engine="openpyxl")


def _is_numeric(value: Any) -> bool:
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False