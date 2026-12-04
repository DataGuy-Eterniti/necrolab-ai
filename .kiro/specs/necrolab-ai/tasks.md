# Tasks

## T1: Project Scaffolding
Create directory structure, `.streamlit/config.toml`, `assets/style.css`, and `data/demo_enzyme_kinetics.csv`.
- **Done when**: directories exist, config loads, demo CSV has ≥100 rows and expected columns.

## T2: src/resurrection.py
Implement `parse_upload`, `preview`, `load_demo_dataset`, `validate_dataframe`.
- **Done when**: `test_resurrection.py` passes; demo dataset loads; CSV and XLSX parse without error.

## T3: src/autopsy.py
Implement `missing_summary`, `duplicate_rows`, `constant_columns`, `outlier_flags`, `invalid_numeric`, `full_autopsy`.
- **Done when**: `test_autopsy.py` passes; all planted issues in demo dataset are detected.

## T4: src/transforms.py
Implement `TransformAudit`, `remove_missing_rows`, `remove_duplicates`, `drop_constant_columns`.
- **Done when**: `test_transforms.py` passes; original DataFrame unchanged after transformation; audit entries recorded.

## T5: src/reconstruction.py
Implement all statistical functions with assumption checks.
- **Done when**: `test_reconstruction.py` passes; two-group synthetic test returns correct p and Cohen's d.

## T6: src/evidence.py
Implement `search_eupmc` with caching and error handling.
- **Done when**: `test_evidence.py` passes; live query returns valid structure; timeout handled without crash.

## T7: src/reporter.py
Implement `generate_html_report` and `generate_markdown_report`.
- **Done when**: `test_reporter.py` passes; generated HTML contains expected sections; Markdown contains methods and limitations.

## T8: app.py
Implement five-page Streamlit application with session state.
- **Done when**: app starts, all five pages render, file upload works, transformations require approval, download buttons work.

## T9: Tests
Implement `tests/test_*.py` and `tests/test_properties.py`.
- **Done when**: `pytest -q` reports 0 failures and ≥30 test cases passing.

## Priority Order
T1 → T2 → T3 → T4 → T5 → T6 → T7 → T8 → T9

## Deferred (Post-MVP)
- Mann-Whitney U and Kruskal-Wallis non-parametric tests.
- Bonferroni correction for multiple comparisons.
- Plotly figure embedding in HTML report (requires kaleido).
- Advanced imputation beyond mean/median/mode.
