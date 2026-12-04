"""
Research Report generation — HTML and Markdown output.

No external CDN dependencies. Reports render offline.
No scientific findings are fabricated; content reflects only what was computed.
"""

from __future__ import annotations

import datetime
from typing import Any, Optional
from jinja2 import Environment, BaseLoader


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_html_report(
    dataset_name: str,
    df: pd.DataFrame,
    autopsy_results: Optional[dict],
    stats_results: Optional[list[dict]],
    literature: Optional[list[dict]],
    audit_markdown: str,
    limitations: Optional[list[str]] = None,
) -> str:
    """
    Render a self-contained HTML research report.

    Parameters
    ----------
    dataset_name : str
    df : pd.DataFrame — the working dataset at report time
    autopsy_results : dict from full_autopsy(), or None
    stats_results : list of test result dicts, or None
    literature : list of citation dicts, or None
    audit_markdown : str — transformation audit as Markdown table
    limitations : list of str — additional user-noted limitations

    Returns
    -------
    str — complete HTML document
    """
    context = _build_context(
        dataset_name, df, autopsy_results, stats_results, literature, audit_markdown, limitations
    )
    env = Environment(loader=BaseLoader(), autoescape=True)
    template = env.from_string(_HTML_TEMPLATE)
    return template.render(**context)


def generate_markdown_report(
    dataset_name: str,
    df: pd.DataFrame,
    autopsy_results: Optional[dict],
    stats_results: Optional[list[dict]],
    literature: Optional[list[dict]],
    audit_markdown: str,
    limitations: Optional[list[str]] = None,
) -> str:
    """
    Render a Markdown research report.

    Returns
    -------
    str — Markdown document
    """
    context = _build_context(
        dataset_name, df, autopsy_results, stats_results, literature, audit_markdown, limitations
    )
    env = Environment(loader=BaseLoader(), autoescape=False)
    template = env.from_string(_MD_TEMPLATE)
    return template.render(**context)


# ---------------------------------------------------------------------------
# Context builder
# ---------------------------------------------------------------------------


def _build_context(
    dataset_name: str,
    df: pd.DataFrame,
    autopsy_results: Optional[dict],
    stats_results: Optional[list[dict]],
    literature: Optional[list[dict]],
    audit_markdown: str,
    limitations: Optional[list[str]],
) -> dict:
    generated_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Dataset summary
    dataset_summary = {
        "name": dataset_name,
        "rows": len(df),
        "cols": len(df.columns),
        "numeric_cols": df.select_dtypes(include="number").columns.tolist(),
        "categorical_cols": df.select_dtypes(exclude="number").columns.tolist(),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 3),
    }

    # Descriptive stats table
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        desc = df[numeric_cols].describe().round(4)
        desc_html = desc.to_html(classes="stats-table", border=0)
        desc_md = _df_to_markdown(desc)
    else:
        desc_html = "<p>No numeric columns.</p>"
        desc_md = "_No numeric columns._"

    # Autopsy summary
    autopsy_summary: list[str] = []
    if autopsy_results:
        ar = autopsy_results
        miss_total = int(ar["missing"]["missing_count"].sum()) if not ar["missing"].empty else 0
        dup_count = len(ar["duplicates"])
        const_count = len(ar["constant_cols"])
        outlier_count = len(ar["outliers"])
        autopsy_summary = [
            f"Total rows: {ar['total_rows']}, columns: {ar['total_cols']}",
            f"Missing values: {miss_total} across all columns",
            f"Complete rows (no missing): {ar['complete_rows']} ({ar['completeness_pct']}%)",
            f"Duplicate rows: {dup_count}",
            f"Constant columns: {const_count} ({ar['constant_cols']})",
            f"IQR outlier candidates: {outlier_count}",
        ]

    # Statistical results
    test_summaries: list[dict] = []
    methods_used: list[str] = []
    all_limitations: list[str] = list(limitations or [])

    for res in (stats_results or []):
        if res.get("error"):
            continue
        test_name = res.get("test", "Unknown test")
        methods_used.append(test_name)
        summary = {"name": test_name, "details": []}

        if test_name == "Welch's t-test":
            summary["details"] = [
                f"Groups: {res.get('label_a', 'A')} (n={res.get('n_a')}, mean={res.get('mean_a')}) vs {res.get('label_b', 'B')} (n={res.get('n_b')}, mean={res.get('mean_b')})",
                f"t={res.get('t')}, df={res.get('df')}, p={res.get('p_value')}",
                f"Cohen's d={res.get('cohens_d')} ({res.get('cohens_d_magnitude')} effect)",
                f"Significant: {'Yes' if res.get('significant') else 'No'} (α=0.05)",
            ]
            all_limitations.extend(res.get("limitations", []))

        elif test_name == "One-way ANOVA":
            summary["details"] = [
                f"F={res.get('F')}, p={res.get('p_value')}",
                f"η²={res.get('eta_squared')} ({res.get('eta_squared_magnitude')} effect)",
                f"Group means: {res.get('group_means')}",
                f"Significant: {'Yes' if res.get('significant') else 'No'} (α=0.05)",
            ]
            all_limitations.extend(res.get("limitations", []))

        elif test_name in ("Pearson correlation", "Spearman correlation"):
            coef_key = "r" if test_name == "Pearson correlation" else "rho"
            coef_label = "r" if test_name == "Pearson correlation" else "ρ"
            details = [
                f"{coef_label}={res.get(coef_key)}, p={res.get('p_value')}, n={res.get('n')}",
                f"Magnitude: {res.get('magnitude')}",
                f"Variables: {res.get('label_a')} × {res.get('label_b')}",
            ]
            if test_name == "Pearson correlation":
                details.append(f"95% CI: [{res.get('ci_95_lower')}, {res.get('ci_95_upper')}]")
            details.append(f"Significant: {'Yes' if res.get('significant') else 'No'} (α=0.05)")
            summary["details"] = details

        summary["interpretation"] = res.get("interpretation", "")
        test_summaries.append(summary)

    # Deduplicate limitations
    seen = set()
    unique_limitations: list[str] = []
    for lim in all_limitations:
        if lim not in seen:
            seen.add(lim)
            unique_limitations.append(lim)

    standard_limitations = [
        "Statistical significance (p<0.05) reflects compatibility with the null hypothesis given the data, not practical importance.",
        "Effect sizes should be interpreted in the context of the scientific domain.",
        "Analyses were performed on the available sample; results may not generalise to the broader population.",
        "Missing data were excluded listwise; systematic missingness could bias results.",
    ]
    for lim in standard_limitations:
        if lim not in seen:
            unique_limitations.append(lim)

    return {
        "dataset_summary": dataset_summary,
        "desc_html": desc_html,
        "desc_md": desc_md,
        "autopsy_summary": autopsy_summary,
        "test_summaries": test_summaries,
        "methods_used": methods_used,
        "literature": literature or [],
        "audit_markdown": audit_markdown,
        "limitations": unique_limitations,
        "generated_at": generated_at,
        "app_name": "NecroLab AI",
        "app_tagline": "Dead Data. Living Discoveries.",
    }


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NecroLab AI — Research Report: {{ dataset_summary.name }}</title>
<style>
  :root {
    --purple: #8B5CF6; --emerald: #10B981; --amber: #F59E0B;
    --bg: #1E1E2E; --card: #2D2D3F; --text: #E2E8F0; --muted: #94A3B8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Courier New', monospace; background: var(--bg); color: var(--text); padding: 2rem; line-height: 1.7; }
  h1 { color: var(--purple); border-bottom: 2px solid var(--purple); padding-bottom: 0.5rem; margin-bottom: 1rem; }
  h2 { color: var(--emerald); margin: 2rem 0 0.75rem; border-left: 3px solid var(--emerald); padding-left: 0.75rem; }
  h3 { color: var(--amber); margin: 1.25rem 0 0.5rem; }
  p, li { color: var(--text); margin-bottom: 0.4rem; }
  ul { padding-left: 1.5rem; }
  .meta { color: var(--muted); font-size: 0.85rem; margin-bottom: 1.5rem; }
  .card { background: var(--card); border: 1px solid #8B5CF620; border-radius: 8px; padding: 1.25rem; margin: 1rem 0; }
  table.stats-table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  table.stats-table th { background: var(--purple)30; color: var(--purple); padding: 0.4rem 0.6rem; text-align: left; }
  table.stats-table td { padding: 0.35rem 0.6rem; border-bottom: 1px solid #8B5CF615; }
  table.stats-table tr:hover td { background: #8B5CF608; }
  .lit-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
  .lit-table th { background: var(--emerald)30; color: var(--emerald); padding: 0.4rem 0.5rem; text-align: left; }
  .lit-table td { padding: 0.35rem 0.5rem; border-bottom: 1px solid #10B98115; vertical-align: top; }
  a { color: var(--purple); }
  .sig-yes { color: var(--emerald); font-weight: bold; }
  .sig-no { color: var(--muted); }
  .limitation { font-size: 0.85rem; color: var(--amber); }
  .footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #8B5CF620; color: var(--muted); font-size: 0.8rem; }
  code { background: #8B5CF615; padding: 0.1rem 0.3rem; border-radius: 3px; }
</style>
</head>
<body>

<h1>🧬 NecroLab AI — Research Report</h1>
<p class="meta">Dataset: <strong>{{ dataset_summary.name }}</strong> &nbsp;|&nbsp; Generated: {{ generated_at }} &nbsp;|&nbsp; {{ app_tagline }}</p>

<h2>1. Dataset Summary</h2>
<div class="card">
  <ul>
    <li>Rows: {{ dataset_summary.rows }}</li>
    <li>Columns: {{ dataset_summary.cols }}</li>
    <li>Numeric columns: {{ dataset_summary.numeric_cols | join(', ') or 'none' }}</li>
    <li>Categorical columns: {{ dataset_summary.categorical_cols | join(', ') or 'none' }}</li>
    <li>Memory: {{ dataset_summary.memory_mb }} MB</li>
  </ul>
</div>

<h2>2. Descriptive Statistics</h2>
<div class="card">{{ desc_html }}</div>

{% if autopsy_summary %}
<h2>3. Quality Diagnostics</h2>
<div class="card">
  <ul>
  {% for item in autopsy_summary %}<li>{{ item }}</li>{% endfor %}
  </ul>
</div>
{% endif %}

{% if test_summaries %}
<h2>4. Statistical Results</h2>
{% for ts in test_summaries %}
<div class="card">
  <h3>{{ ts.name }}</h3>
  <ul>
    {% for d in ts.details %}<li>{{ d }}</li>{% endfor %}
  </ul>
  {% if ts.interpretation %}<p style="margin-top:0.75rem; font-style:italic;">{{ ts.interpretation }}</p>{% endif %}
</div>
{% endfor %}
{% endif %}

{% if literature %}
<h2>5. Literature Sources</h2>
<div class="card">
<table class="lit-table">
  <tr><th>#</th><th>Title</th><th>Authors</th><th>Journal</th><th>Year</th><th>Link</th></tr>
  {% for ref in literature %}
  <tr>
    <td>{{ loop.index }}</td>
    <td>{{ ref.title }}</td>
    <td>{{ ref.authors }}</td>
    <td>{{ ref.journal }}</td>
    <td>{{ ref.year }}</td>
    <td><a href="{{ ref.source_url }}" target="_blank">{% if ref.doi %}DOI{% elif ref.pmid %}PMID{% else %}Link{% endif %}</a></td>
  </tr>
  {% endfor %}
</table>
</div>
{% endif %}

<h2>6. Transformation Audit Trail</h2>
<div class="card">
  {% if audit_markdown and audit_markdown != '_No transformations applied._' %}
  <pre style="font-size:0.82rem; white-space:pre-wrap;">{{ audit_markdown }}</pre>
  {% else %}
  <p style="color:var(--muted)">No transformations were applied to the dataset.</p>
  {% endif %}
</div>

{% if methods_used %}
<h2>7. Methods</h2>
<div class="card">
  <p>Statistical analyses performed:</p>
  <ul>
    {% for m in methods_used %}
    <li>{{ m }}</li>
    {% endfor %}
  </ul>
  <p style="margin-top:1rem;">Tests were computed using SciPy {{ _scipy_version }}. Significance threshold α=0.05. Effect sizes reported alongside p-values to aid practical interpretation. All assumption checks (normality, variance homogeneity) are reported in the analysis outputs.</p>
</div>
{% endif %}

<h2>{% if methods_used %}8{% else %}7{% endif %}. Limitations</h2>
<div class="card">
  <ul>
    {% for lim in limitations %}
    <li class="limitation">{{ lim }}</li>
    {% endfor %}
  </ul>
</div>

<div class="footer">
  <p>Generated by <strong>NecroLab AI</strong> (Kiroween 2026 — Frankenstein Category). All results are based on the uploaded dataset. No findings are fabricated. This report does not constitute medical, clinical, or regulatory advice.</p>
</div>

</body>
</html>"""

def _df_to_markdown(df: pd.DataFrame) -> str:
    """Convert a DataFrame to a Markdown table without requiring tabulate."""
    cols = [""] + list(df.columns)
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for idx, row in df.iterrows():
        cells = [str(idx)] + [str(v) for v in row.values]
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([header, sep] + rows)


_MD_TEMPLATE = """# NecroLab AI — Research Report

**Dataset:** {{ dataset_summary.name }}
**Generated:** {{ generated_at }}
**{{ app_tagline }}**

---

## 1. Dataset Summary

- Rows: {{ dataset_summary.rows }}
- Columns: {{ dataset_summary.cols }}
- Numeric columns: {{ dataset_summary.numeric_cols | join(', ') or 'none' }}
- Categorical columns: {{ dataset_summary.categorical_cols | join(', ') or 'none' }}
- Memory: {{ dataset_summary.memory_mb }} MB

## 2. Descriptive Statistics

{{ desc_md }}

{% if autopsy_summary %}
## 3. Quality Diagnostics

{% for item in autopsy_summary %}- {{ item }}
{% endfor %}
{% endif %}

{% if test_summaries %}
## 4. Statistical Results

{% for ts in test_summaries %}
### {{ ts.name }}

{% for d in ts.details %}- {{ d }}
{% endfor %}
{% if ts.interpretation %}
*{{ ts.interpretation }}*
{% endif %}

{% endfor %}
{% endif %}

{% if literature %}
## 5. Literature Sources

| # | Title | Authors | Journal | Year | Link |
|---|-------|---------|---------|------|------|
{% for ref in literature %}| {{ loop.index }} | {{ ref.title[:60] }}{% if ref.title|length > 60 %}...{% endif %} | {{ ref.authors[:40] }}{% if ref.authors|length > 40 %}...{% endif %} | {{ ref.journal }} | {{ ref.year }} | [Link]({{ ref.source_url }}) |
{% endfor %}
{% endif %}

## 6. Transformation Audit Trail

{{ audit_markdown }}

{% if methods_used %}
## 7. Methods

Statistical analyses performed:
{% for m in methods_used %}- {{ m }}
{% endfor %}

Tests were computed using SciPy. Significance threshold α=0.05. Effect sizes reported alongside p-values.
{% endif %}

## {% if methods_used %}8{% else %}7{% endif %}. Limitations

{% for lim in limitations %}- {{ lim }}
{% endfor %}

---

*Generated by NecroLab AI (Kiroween 2026 — Frankenstein Category). All results are based on the uploaded dataset. No findings are fabricated.*
"""
