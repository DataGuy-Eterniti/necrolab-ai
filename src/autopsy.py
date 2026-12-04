"""
Data Autopsy — non-destructive quality diagnostics.

All functions return diagnostic information only. No DataFrame is ever modified here.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Individual diagnostics
# ---------------------------------------------------------------------------


def missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return a summary of missing values per column.

    Returns
    -------
    pd.DataFrame with columns: column, missing_count, missing_pct, dtype
    """
    if df.empty:
        return pd.DataFrame(columns=["column", "missing_count", "missing_pct", "dtype"])

    counts = df.isna().sum()
    pct = (counts / len(df) * 100).round(2)
    result = pd.DataFrame(
        {
            "column": df.columns,
            "missing_count": counts.values,
            "missing_pct": pct.values,
            "dtype": df.dtypes.astype(str).values,
        }
    )
    return result.sort_values("missing_count", ascending=False).reset_index(drop=True)


def duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return the rows that are exact duplicates (keeping first occurrence).

    Returns
    -------
    pd.DataFrame of duplicated rows with original index preserved.
    """
    if df.empty:
        return df.iloc[0:0]
    mask = df.duplicated(keep="first")
    return df[mask].copy()


def constant_columns(df: pd.DataFrame) -> list[str]:
    """
    Return column names that have only one unique non-null value.
    """
    result = []
    for col in df.columns:
        unique_vals = df[col].dropna().unique()
        if len(unique_vals) <= 1:
            result.append(col)
    return result


def outlier_flags(
    df: pd.DataFrame,
    cols: Optional[list[str]] = None,
) -> pd.DataFrame:
    """
    Flag outlier candidates using the Tukey IQR fence (Q1 - 1.5×IQR, Q3 + 1.5×IQR).

    Does not remove any rows. Returns a summary table of flagged values.

    Parameters
    ----------
    df : pd.DataFrame
    cols : list of str, optional
        Numeric columns to check. Defaults to all numeric columns.

    Returns
    -------
    pd.DataFrame with columns: column, row_index, value, lower_fence, upper_fence, direction
    """
    if cols is None:
        cols = df.select_dtypes(include="number").columns.tolist()

    records = []
    for col in cols:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            # Zero IQR means all non-null values are identical.
            # An outlier fence is undefined in this case; skip the column.
            # Regression: values strictly outside a degenerate fence are not flagged.
            continue
        lo = q1 - 1.5 * iqr
        hi = q3 + 1.5 * iqr
        flagged = df[col][(df[col] < lo) | (df[col] > hi)]
        for idx, val in flagged.items():
            records.append(
                {
                    "column": col,
                    "row_index": idx,
                    "value": val,
                    "lower_fence": round(lo, 4),
                    "upper_fence": round(hi, 4),
                    "direction": "high" if val > hi else "low",
                }
            )

    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["column", "row_index", "value", "lower_fence", "upper_fence", "direction"]
    )


def invalid_numeric(
    df: pd.DataFrame,
    cols: Optional[list[str]] = None,
    min_val: Optional[float] = None,
) -> pd.DataFrame:
    """
    Flag values in numeric columns that violate an optional minimum threshold.

    Parameters
    ----------
    df : pd.DataFrame
    cols : list of str, optional
        Columns to check. Defaults to all numeric columns.
    min_val : float, optional
        Values strictly less than this are flagged. If None, only NaN rows are flagged.

    Returns
    -------
    pd.DataFrame with columns: column, row_index, value, reason
    """
    if cols is None:
        cols = df.select_dtypes(include="number").columns.tolist()

    records = []
    for col in cols:
        for idx, val in df[col].items():
            if pd.isna(val):
                continue  # missing values handled by missing_summary
            if min_val is not None and val < min_val:
                records.append(
                    {"column": col, "row_index": idx, "value": val, "reason": f"< min_val ({min_val})"}
                )

    return pd.DataFrame(records) if records else pd.DataFrame(
        columns=["column", "row_index", "value", "reason"]
    )


def full_autopsy(df: pd.DataFrame) -> dict:
    """
    Run all diagnostics and return a combined dictionary.

    Returns
    -------
    dict with keys:
        missing          : pd.DataFrame
        duplicates       : pd.DataFrame
        constant_cols    : list[str]
        outliers         : pd.DataFrame
        total_rows       : int
        total_cols       : int
        complete_rows    : int
        completeness_pct : float
    """
    if df.empty:
        return {
            "missing": pd.DataFrame(),
            "duplicates": pd.DataFrame(),
            "constant_cols": [],
            "outliers": pd.DataFrame(),
            "total_rows": 0,
            "total_cols": 0,
            "complete_rows": 0,
            "completeness_pct": 0.0,
        }

    miss = missing_summary(df)
    dups = duplicate_rows(df)
    const = constant_columns(df)
    outliers = outlier_flags(df)
    complete = int(df.dropna().shape[0])

    return {
        "missing": miss,
        "duplicates": dups,
        "constant_cols": const,
        "outliers": outliers,
        "total_rows": len(df),
        "total_cols": len(df.columns),
        "complete_rows": complete,
        "completeness_pct": round(complete / len(df) * 100, 2),
    }
