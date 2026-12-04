"""
Explicit dataset transformations with audit trail.

Each transformation takes a DataFrame, applies the operation, and returns a NEW
DataFrame. The original is never mutated. Each call adds an entry to a
TransformAudit instance.
"""

from __future__ import annotations

import datetime
from typing import Optional

import pandas as pd


class TransformAudit:
    """
    Accumulates a log of transformations applied to a dataset.

    Each entry records the operation name, parameters, row/column counts
    before and after, and a UTC timestamp.
    """

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def add(
        self,
        operation: str,
        params: dict,
        df_before: pd.DataFrame,
        df_after: pd.DataFrame,
    ) -> None:
        self.entries.append(
            {
                "operation": operation,
                "params": params,
                "rows_before": len(df_before),
                "rows_after": len(df_after),
                "cols_before": len(df_before.columns),
                "cols_after": len(df_after.columns),
                "rows_removed": len(df_before) - len(df_after),
                "cols_removed": len(df_before.columns) - len(df_after.columns),
                "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            }
        )

    def to_dict(self) -> list[dict]:
        return list(self.entries)

    def to_markdown(self) -> str:
        if not self.entries:
            return "_No transformations applied._"
        lines = ["| # | Operation | Rows Before | Rows After | Removed | Timestamp |", "|---|-----------|------------|-----------|---------|-----------|"]
        for i, e in enumerate(self.entries, 1):
            lines.append(
                f"| {i} | {e['operation']} | {e['rows_before']} | {e['rows_after']} | "
                f"{e['rows_removed']} rows / {e['cols_removed']} cols | {e['timestamp_utc']} |"
            )
        return "\n".join(lines)

    def __len__(self) -> int:
        return len(self.entries)


# ---------------------------------------------------------------------------
# Transformation functions
# ---------------------------------------------------------------------------


def remove_missing_rows(
    df: pd.DataFrame,
    audit: TransformAudit,
    cols: Optional[list[str]] = None,
) -> pd.DataFrame:
    """
    Remove rows with missing values in any (or specified) columns.

    Parameters
    ----------
    df : pd.DataFrame
        Input (not mutated).
    audit : TransformAudit
        Audit log to append to.
    cols : list of str, optional
        Columns to consider. Defaults to all columns.

    Returns
    -------
    pd.DataFrame with missing rows dropped.
    """
    df_new = df.dropna(subset=cols).reset_index(drop=True)
    audit.add(
        operation="remove_missing_rows",
        params={"cols": cols or "all"},
        df_before=df,
        df_after=df_new,
    )
    return df_new


def remove_duplicates(df: pd.DataFrame, audit: TransformAudit) -> pd.DataFrame:
    """
    Remove exact duplicate rows, keeping the first occurrence.

    Parameters
    ----------
    df : pd.DataFrame
        Input (not mutated).
    audit : TransformAudit

    Returns
    -------
    pd.DataFrame with duplicates removed.
    """
    df_new = df.drop_duplicates(keep="first").reset_index(drop=True)
    audit.add(
        operation="remove_duplicates",
        params={},
        df_before=df,
        df_after=df_new,
    )
    return df_new


def drop_constant_columns(df: pd.DataFrame, audit: TransformAudit) -> pd.DataFrame:
    """
    Drop columns that have only one unique non-null value.

    Parameters
    ----------
    df : pd.DataFrame
        Input (not mutated).
    audit : TransformAudit

    Returns
    -------
    pd.DataFrame with constant columns removed.
    """
    const_cols = [col for col in df.columns if df[col].dropna().nunique() <= 1]
    df_new = df.drop(columns=const_cols)
    audit.add(
        operation="drop_constant_columns",
        params={"dropped": const_cols},
        df_before=df,
        df_after=df_new,
    )
    return df_new
