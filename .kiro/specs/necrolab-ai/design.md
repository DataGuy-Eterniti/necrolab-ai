# Design

## Architecture

```
app.py                          # Streamlit entry point
src/
  resurrection.py               # Data ingestion and synthetic dataset
  autopsy.py                    # Data quality diagnostics
  reconstruction.py             # Statistical analysis
  evidence.py                   # Europe PMC literature search
  reporter.py                   # Report generation (HTML + Markdown)
  transforms.py                 # Explicit dataset transformations with audit trail
tests/
  test_resurrection.py
  test_autopsy.py
  test_reconstruction.py
  test_evidence.py
  test_reporter.py
  test_transforms.py
  test_properties.py            # Hypothesis property-based tests
data/
  demo_enzyme_kinetics.csv      # Synthetic biochemical demonstration dataset
assets/
  style.css                     # Streamlit custom CSS
.streamlit/
  config.toml                   # Theme configuration
```

## Module Design

### src/resurrection.py
Responsibilities: file parsing, column type inference, preview generation, synthetic dataset creation.

```python
parse_upload(file_object) -> pd.DataFrame
preview(df, n=100) -> dict   # {head: DataFrame, dtypes, shape, memory_mb}
load_demo_dataset() -> pd.DataFrame
validate_dataframe(df) -> list[str]  # list of warnings
```

The synthetic dataset represents 150 observations of enzyme kinetics: substrate concentration (mM), enzyme activity (U/mL), temperature (°C), pH, reaction time (min), and categorical columns for enzyme type (3 groups) and replicate ID. It has planted missing values (5%), one duplicate group, and 3 outliers to demonstrate diagnostics.

### src/autopsy.py
Responsibilities: non-destructive data quality analysis.

```python
missing_summary(df) -> pd.DataFrame     # column, count, pct
duplicate_rows(df) -> pd.DataFrame      # duplicated row indices
constant_columns(df) -> list[str]
outlier_flags(df, cols=None) -> pd.DataFrame  # column, index, value, lower_fence, upper_fence
invalid_numeric(df, cols=None, min_val=None) -> pd.DataFrame
full_autopsy(df) -> dict                # all diagnostics combined
```

No data is modified. All functions return diagnostic information only.

### src/reconstruction.py
Responsibilities: statistical tests with assumption checks and effect sizes.

```python
descriptive_stats(df, cols) -> pd.DataFrame
normality_test(series) -> dict          # statistic, p_value, test_name, passed
levene_test(groups) -> dict             # statistic, p_value, passed
welch_t_test(a, b) -> dict              # t, p, df, cohens_d, interpretation
one_way_anova(groups) -> dict           # F, p, eta_squared, interpretation
pearson_corr(a, b) -> dict              # r, p, ci_95
spearman_corr(a, b) -> dict             # rho, p
correlation_matrix(df, cols) -> dict    # matrix, p_matrix, method
run_assumption_checks(df, group_col, value_col) -> dict
```

All test functions validate inputs: minimum sample sizes (n≥3 per group), numeric types, NaN handling.

### src/evidence.py
Responsibilities: Europe PMC querying with caching and error handling.

```python
search_eupmc(query, max_results=10) -> list[dict]
# Returns: [{title, authors, journal, year, doi, pmid, source_url}, ...]
_format_citation(hit) -> dict
```

API endpoint: `https://www.ebi.ac.uk/europepmc/webservices/rest/search`

Request parameters: `query`, `format=json`, `pageSize`, `resultType=core`.

Timeout: 10 seconds. Session-level cache: `functools.lru_cache` on query string. Fallback: return empty list with error message on any exception.

### src/transforms.py
Responsibilities: explicit transformations that return a new DataFrame and an audit entry.

```python
class TransformAudit:
    entries: list[dict]  # {operation, params, rows_before, rows_after, timestamp}
    def add(operation, params, df_before, df_after) -> None
    def to_dict() -> list[dict]

remove_missing_rows(df, audit, cols=None) -> pd.DataFrame
remove_duplicates(df, audit) -> pd.DataFrame
drop_constant_columns(df, audit) -> pd.DataFrame
```

Original DataFrame is never mutated. Session state holds both original and working copy.

### src/reporter.py
Responsibilities: render HTML and Markdown reports.

```python
generate_html_report(dataset_name, df, autopsy_results, stats_results, literature, audit, limitations) -> str
generate_markdown_report(...) -> str
```

HTML template uses Jinja2 with inline CSS matching the app palette. No external CDN dependencies in report.

## Streamlit App Structure (app.py)

Five navigation pages in sidebar:

1. **🧬 Data Resurrection** – file upload, demo data loader, preview table, column type display.
2. **🔬 Data Autopsy** – per-column diagnostics, missing heatmap, outlier box plots, duplicate summary. Transformation panel with preview and explicit Apply buttons.
3. **⚗️ Statistical Reconstruction** – column selectors, group column selector, test selectors, results display, plots.
4. **📚 Evidence Fusion** – search field, results table with links, session cache indicator.
5. **📄 Research Report** – report preview, HTML and Markdown download buttons.

## Session State Keys
```
st.session_state:
  df_original         # unmodified uploaded DataFrame
  df_working          # current working copy
  dataset_name        # filename string
  audit               # TransformAudit instance
  autopsy_results     # dict from full_autopsy()
  stats_results       # list of test result dicts
  literature          # list of citation dicts
  demo_loaded         # bool
```

## Color Palette

| Token          | Hex      | Use                        |
|----------------|----------|----------------------------|
| Purple primary | #8B5CF6  | Headings, active sidebar   |
| Charcoal bg    | #1E1E2E  | App background             |
| Charcoal card  | #2D2D3F  | Cards, containers          |
| Emerald accent | #10B981  | Success, positive findings |
| Amber warning  | #F59E0B  | Warnings, flagged data     |
| Red alert      | #EF4444  | Errors, critical issues    |
| Light text     | #E2E8F0  | Primary text               |

## Statistical Methods Reference

| Situation                    | Test                | Effect Size  |
|-----------------------------|---------------------|--------------|
| 2 independent groups         | Welch's t-test      | Cohen's d    |
| ≥3 independent groups        | One-way ANOVA       | η²           |
| Linear relationship          | Pearson r           | r            |
| Monotonic relationship       | Spearman ρ          | ρ            |
| Normality (n<5000)           | Shapiro-Wilk        | —            |
| Variance homogeneity         | Levene's test       | —            |

Cohen's d = (mean1 - mean2) / pooled_SD
η² = SS_between / SS_total

## Error Handling Strategy

- File parsing errors: caught at load, returned as user-visible error strings.
- Missing numeric columns: validation before each test, error message with column list.
- Small sample sizes: warn if n<5, refuse t-test if n<3.
- API failures: catch `requests.exceptions.RequestException`, return empty list, show warning banner.
- Empty DataFrames after filtering: guard clause at every analysis entry point.

## Report Generation

HTML report uses Jinja2 template with:
- Inline CSS (no CDN dependencies, renders offline).
- Plotly figures exported as static base64 PNG via `plotly.io.to_image` if kaleido is available, otherwise omitted.
- Methods section: auto-populated from which tests were run.
- Limitations: standard statistical caveats plus any flagged by assumption checks.

Markdown report: same content as text; Plotly figure links replaced by captions.
