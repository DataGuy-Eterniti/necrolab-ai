"""
Scientific Reconstruction — statistical analysis with assumption checks and effect sizes.

All functions validate inputs and return structured result dictionaries.
No data is modified. No findings are fabricated.
"""

from __future__ import annotations

import math
import warnings as _warnings
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------------------
# Descriptive statistics
# ---------------------------------------------------------------------------


def descriptive_stats(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """
    Compute descriptive statistics for specified numeric columns.

    Returns
    -------
    pd.DataFrame with rows = statistics, columns = requested columns.
    """
    _require_numeric(df, cols)
    rows = {}
    for col in cols:
        s = df[col].dropna()
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        rows[col] = {
            "n": len(s),
            "mean": round(s.mean(), 6),
            "median": round(s.median(), 6),
            "std": round(s.std(ddof=1), 6),
            "min": round(s.min(), 6),
            "max": round(s.max(), 6),
            "Q1": round(q1, 6),
            "Q3": round(q3, 6),
            "IQR": round(q3 - q1, 6),
            "skewness": round(float(s.skew()), 6),
            "kurtosis": round(float(s.kurt()), 6),
            "missing": int(df[col].isna().sum()),
        }
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Assumption checks
# ---------------------------------------------------------------------------


def normality_test(series: pd.Series) -> dict:
    """
    Test for normality.

    Uses Shapiro-Wilk for n<5000, Anderson-Darling otherwise.

    Returns
    -------
    dict: statistic, p_value, test_name, passed (bool), interpretation
    """
    s = series.dropna()
    n = len(s)
    if n < 3:
        return {
            "statistic": None,
            "p_value": None,
            "test_name": "none",
            "passed": None,
            "interpretation": f"Cannot test normality: n={n} (need ≥3).",
        }

    if n < 5000:
        stat, p = stats.shapiro(s)
        test_name = "Shapiro-Wilk"
        passed = bool(p > 0.05)
        interp = (
            f"Shapiro-Wilk W={stat:.4f}, p={p:.4f}. "
            + ("Data consistent with normality (p>0.05)." if passed else "Significant departure from normality (p≤0.05).")
        )
    else:
        result = stats.anderson(s, dist="norm")
        # Use 5% significance level (index 2)
        stat = result.statistic
        crit = result.critical_values[2]
        p = None  # Anderson-Darling does not return a direct p-value
        test_name = "Anderson-Darling"
        passed = bool(stat < crit)
        interp = (
            f"Anderson-Darling A²={stat:.4f}, critical value (5%)={crit:.4f}. "
            + ("Data consistent with normality." if passed else "Significant departure from normality.")
        )

    return {
        "statistic": round(float(stat), 6),
        "p_value": round(float(p), 6) if p is not None else None,
        "test_name": test_name,
        "passed": passed,
        "interpretation": interp,
    }


def levene_test(groups: list[pd.Series]) -> dict:
    """
    Levene's test for equality of variances.

    Returns
    -------
    dict: statistic, p_value, passed (bool), interpretation
    """
    clean_groups = [g.dropna() for g in groups]
    if any(len(g) < 2 for g in clean_groups):
        return {
            "statistic": None,
            "p_value": None,
            "passed": None,
            "interpretation": "Cannot test variance equality: at least one group has n<2.",
        }
    stat, p = stats.levene(*clean_groups)
    passed = bool(p > 0.05)
    return {
        "statistic": round(float(stat), 6),
        "p_value": round(float(p), 6),
        "passed": passed,
        "interpretation": (
            f"Levene W={stat:.4f}, p={p:.4f}. "
            + ("Variances are homogeneous (p>0.05)." if passed else "Variances are significantly unequal (p≤0.05). Welch's correction applied.")
        ),
    }


def run_assumption_checks(
    df: pd.DataFrame, group_col: str, value_col: str
) -> dict:
    """
    Run normality and variance checks for a grouped analysis.

    Returns
    -------
    dict: group_normality (dict[group_name -> normality result]), levene (dict)
    """
    _require_column(df, group_col)
    _require_numeric(df, [value_col])

    groups = {}
    for name, grp in df.groupby(group_col):
        groups[str(name)] = grp[value_col].dropna()

    normality = {name: normality_test(series) for name, series in groups.items()}
    lev = levene_test(list(groups.values()))

    return {"group_normality": normality, "levene": lev}


# ---------------------------------------------------------------------------
# Statistical tests
# ---------------------------------------------------------------------------


def welch_t_test(a: pd.Series, b: pd.Series, label_a: str = "Group A", label_b: str = "Group B") -> dict:
    """
    Welch's t-test for two independent groups.

    Parameters
    ----------
    a, b : pd.Series
        Observations for each group (NaN rows dropped internally).

    Returns
    -------
    dict: t, p_value, df, cohens_d, mean_a, mean_b, n_a, n_b,
          normality_a, normality_b, interpretation, limitations
    """
    a_clean = a.dropna()
    b_clean = b.dropna()

    if len(a_clean) < 3 or len(b_clean) < 3:
        return _error_result(f"Welch's t-test requires n≥3 per group. Got n_a={len(a_clean)}, n_b={len(b_clean)}.")

    t_stat, p_val = stats.ttest_ind(a_clean, b_clean, equal_var=False)
    # Degrees of freedom (Welch-Satterthwaite)
    s1, s2 = a_clean.var(ddof=1), b_clean.var(ddof=1)
    n1, n2 = len(a_clean), len(b_clean)
    with _warnings.catch_warnings():
        _warnings.simplefilter("ignore")
        dof_num = (s1 / n1 + s2 / n2) ** 2
        dof_den = (s1 / n1) ** 2 / (n1 - 1) + (s2 / n2) ** 2 / (n2 - 1)
        df_val = dof_num / dof_den if dof_den > 0 else float("nan")

    # Cohen's d using pooled SD
    pooled_sd = math.sqrt(((n1 - 1) * s1 + (n2 - 1) * s2) / (n1 + n2 - 2))
    cohens_d = (a_clean.mean() - b_clean.mean()) / pooled_sd if pooled_sd > 0 else float("nan")

    norm_a = normality_test(a_clean)
    norm_b = normality_test(b_clean)

    limitations = _t_test_limitations(n1, n2, norm_a, norm_b, p_val)

    return {
        "test": "Welch's t-test",
        "t": round(float(t_stat), 6),
        "p_value": round(float(p_val), 6),
        "df": round(float(df_val), 2),
        "cohens_d": round(float(cohens_d), 4),
        "cohens_d_magnitude": _cohens_d_label(abs(cohens_d)),
        "mean_a": round(float(a_clean.mean()), 6),
        "mean_b": round(float(b_clean.mean()), 6),
        "n_a": n1,
        "n_b": n2,
        "label_a": label_a,
        "label_b": label_b,
        "normality_a": norm_a,
        "normality_b": norm_b,
        "significant": bool(p_val < 0.05),
        "interpretation": _t_test_interpretation(label_a, label_b, t_stat, p_val, cohens_d),
        "limitations": limitations,
        "error": None,
    }


def one_way_anova(groups: dict[str, pd.Series]) -> dict:
    """
    One-way ANOVA (F-test) for ≥3 groups.

    Uses scipy.stats.f_oneway.

    Returns
    -------
    dict: F, p_value, eta_squared, interpretation, limitations, group_means, group_ns
    """
    if len(groups) < 2:
        return _error_result("ANOVA requires ≥2 groups.")

    clean = {k: v.dropna() for k, v in groups.items()}
    if any(len(v) < 2 for v in clean.values()):
        small = [k for k, v in clean.items() if len(v) < 2]
        return _error_result(f"ANOVA requires n≥2 per group. Groups with insufficient data: {small}.")

    arrays = list(clean.values())
    f_stat, p_val = stats.f_oneway(*arrays)

    # η² = SS_between / SS_total
    all_values = np.concatenate([a.values for a in arrays])
    grand_mean = all_values.mean()
    ss_between = sum(len(a) * (a.mean() - grand_mean) ** 2 for a in arrays)
    ss_total = sum((v - grand_mean) ** 2 for v in all_values)
    eta_sq = ss_between / ss_total if ss_total > 0 else float("nan")

    return {
        "test": "One-way ANOVA",
        "F": round(float(f_stat), 6),
        "p_value": round(float(p_val), 6),
        "eta_squared": round(float(eta_sq), 4),
        "eta_squared_magnitude": _eta_sq_label(eta_sq),
        "group_means": {k: round(float(v.mean()), 4) for k, v in clean.items()},
        "group_ns": {k: len(v) for k, v in clean.items()},
        "significant": bool(p_val < 0.05),
        "interpretation": _anova_interpretation(f_stat, p_val, eta_sq, list(clean.keys())),
        "limitations": _anova_limitations(clean, p_val),
        "error": None,
    }


def pearson_corr(a: pd.Series, b: pd.Series, label_a: str = "X", label_b: str = "Y") -> dict:
    """
    Pearson correlation coefficient with p-value and 95% confidence interval.

    Returns
    -------
    dict: r, p_value, ci_95_lower, ci_95_upper, n, interpretation
    """
    combined = pd.DataFrame({"a": a, "b": b}).dropna()
    n = len(combined)
    if n < 4:
        return _error_result(f"Pearson correlation requires n≥4. Got n={n}.")

    # Check for zero variance — pearsonr returns NaN in this case
    if combined["a"].std() == 0 or combined["b"].std() == 0:
        return _error_result("Pearson correlation undefined: one or both variables have zero variance (all values identical).")

    r, p = stats.pearsonr(combined["a"], combined["b"])

    # Fisher z-transformation for 95% CI
    z = np.arctanh(r)
    se = 1 / math.sqrt(n - 3)
    z_crit = 1.96
    ci_lo = math.tanh(z - z_crit * se)
    ci_hi = math.tanh(z + z_crit * se)

    return {
        "test": "Pearson correlation",
        "method": "pearson",
        "r": round(float(r), 6),
        "p_value": round(float(p), 6),
        "ci_95_lower": round(ci_lo, 4),
        "ci_95_upper": round(ci_hi, 4),
        "n": n,
        "label_a": label_a,
        "label_b": label_b,
        "magnitude": _corr_label(abs(r)),
        "significant": bool(p < 0.05),
        "interpretation": _corr_interpretation("Pearson r", r, p, label_a, label_b),
        "error": None,
    }


def spearman_corr(a: pd.Series, b: pd.Series, label_a: str = "X", label_b: str = "Y") -> dict:
    """
    Spearman rank correlation with p-value.

    Returns
    -------
    dict: rho, p_value, n, interpretation
    """
    combined = pd.DataFrame({"a": a, "b": b}).dropna()
    n = len(combined)
    if n < 4:
        return _error_result(f"Spearman correlation requires n≥4. Got n={n}.")

    rho, p = stats.spearmanr(combined["a"], combined["b"])

    return {
        "test": "Spearman correlation",
        "method": "spearman",
        "rho": round(float(rho), 6),
        "p_value": round(float(p), 6),
        "n": n,
        "label_a": label_a,
        "label_b": label_b,
        "magnitude": _corr_label(abs(rho)),
        "significant": bool(p < 0.05),
        "interpretation": _corr_interpretation("Spearman ρ", rho, p, label_a, label_b),
        "error": None,
    }


def correlation_matrix(df: pd.DataFrame, cols: list[str], method: str = "pearson") -> dict:
    """
    Compute pairwise correlation matrix with p-values.

    Parameters
    ----------
    method : str
        'pearson' or 'spearman'

    Returns
    -------
    dict: corr_matrix (DataFrame), p_matrix (DataFrame), method
    """
    _require_numeric(df, cols)
    sub = df[cols].dropna()
    if len(sub) < 4:
        return {"error": f"Correlation matrix requires ≥4 complete rows. Got {len(sub)}."}

    n = len(sub)
    corr_vals = np.ones((len(cols), len(cols)))
    p_vals = np.zeros((len(cols), len(cols)))

    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if i == j:
                corr_vals[i, j] = 1.0
                p_vals[i, j] = 0.0
            elif i < j:
                if method == "spearman":
                    r, p = stats.spearmanr(sub[c1], sub[c2])
                else:
                    r, p = stats.pearsonr(sub[c1], sub[c2])
                corr_vals[i, j] = round(r, 4)
                corr_vals[j, i] = round(r, 4)
                p_vals[i, j] = round(p, 4)
                p_vals[j, i] = round(p, 4)

    corr_df = pd.DataFrame(corr_vals, index=cols, columns=cols)
    p_df = pd.DataFrame(p_vals, index=cols, columns=cols)

    return {"corr_matrix": corr_df, "p_matrix": p_df, "method": method, "n": n, "error": None}


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _require_numeric(df: pd.DataFrame, cols: list[str]) -> None:
    for col in cols:
        _require_column(df, col)
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise ValueError(f"Column '{col}' is not numeric (dtype={df[col].dtype}).")


def _require_column(df: pd.DataFrame, col: str) -> None:
    if col not in df.columns:
        raise ValueError(f"Column '{col}' not found in DataFrame. Available: {list(df.columns)}.")


def _error_result(message: str) -> dict:
    return {"error": message, "significant": None, "interpretation": message}


def _cohens_d_label(d: float) -> str:
    if math.isnan(d):
        return "undefined"
    if d < 0.2:
        return "negligible"
    if d < 0.5:
        return "small"
    if d < 0.8:
        return "medium"
    return "large"


def _eta_sq_label(eta: float) -> str:
    if math.isnan(eta):
        return "undefined"
    if eta < 0.01:
        return "negligible"
    if eta < 0.06:
        return "small"
    if eta < 0.14:
        return "medium"
    return "large"


def _corr_label(r: float) -> str:
    if math.isnan(r):
        return "undefined"
    if r < 0.1:
        return "negligible"
    if r < 0.3:
        return "small"
    if r < 0.5:
        return "moderate"
    if r < 0.7:
        return "large"
    return "very large"


def _t_test_interpretation(la: str, lb: str, t: float, p: float, d: float) -> str:
    sig = "significantly" if p < 0.05 else "not significantly"
    direction = "higher" if t > 0 else "lower"
    return (
        f"Welch's t-test: {la} mean is {sig} {direction} than {lb} "
        f"(t={t:.3f}, p={p:.4f}, Cohen's d={d:.3f} [{_cohens_d_label(abs(d))} effect])."
    )


def _t_test_limitations(n1: int, n2: int, norm_a: dict, norm_b: dict, p: float) -> list[str]:
    lims = []
    if n1 < 30 or n2 < 30:
        lims.append("Small sample size (n<30); Welch's t-test assumes approximate normality, which may not hold.")
    if norm_a["passed"] is False:
        lims.append("Group A departs from normality; consider non-parametric Mann-Whitney U test.")
    if norm_b["passed"] is False:
        lims.append("Group B departs from normality; consider non-parametric Mann-Whitney U test.")
    if p > 0.01 and p < 0.05:
        lims.append("p-value is near the 0.05 threshold; interpret cautiously and consider replication.")
    lims.append("A significant p-value does not establish causation.")
    lims.append("No multiple comparison correction applied; if testing many pairs, adjust α accordingly.")
    return lims


def _anova_interpretation(f: float, p: float, eta: float, groups: list[str]) -> str:
    sig = "significant" if p < 0.05 else "non-significant"
    return (
        f"One-way ANOVA: {sig} between-group differences across {len(groups)} groups "
        f"(F={f:.3f}, p={p:.4f}, η²={eta:.3f} [{_eta_sq_label(eta)} effect]). "
        + ("Post-hoc tests required to identify which pairs differ." if p < 0.05 else "")
    )


def _anova_limitations(clean: dict, p: float) -> list[str]:
    lims = []
    ns = [len(v) for v in clean.values()]
    if any(n < 10 for n in ns):
        lims.append("Some groups have n<10; ANOVA results may be unreliable.")
    if p < 0.05:
        lims.append("ANOVA reveals overall significance but not which groups differ; run post-hoc pairwise tests.")
    lims.append("ANOVA assumes approximate normality and variance homogeneity.")
    lims.append("A significant result indicates an association, not causation.")
    return lims


def _corr_interpretation(label: str, r: float, p: float, la: str, lb: str) -> str:
    sig = "significant" if p < 0.05 else "non-significant"
    direction = "positive" if r > 0 else "negative"
    mag = _corr_label(abs(r))
    return (
        f"{label}={r:.3f}: {sig}, {direction} {mag} association between {la} and {lb} "
        f"(p={p:.4f}). Correlation does not imply causation."
    )
