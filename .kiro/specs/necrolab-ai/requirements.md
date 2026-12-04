# Requirements

## Functional Requirements

### FR1: Data Resurrection
- **FR1.1**: Accept CSV and XLSX file uploads up to 50 MB.
- **FR1.2**: Parse and validate data type inference for uploaded files.
- **FR1.3**: Display first 100 rows with summary statistics.
- **FR1.4**: Provide a reproducible synthetic biochemical dataset demonstrating enzyme kinetics or protein concentration data.

**Acceptance**: User can upload a CSV, see preview, column types, and row/column counts. Synthetic dataset loads and displays enzyme activity measurements with known ground truth.

### FR2: Data Autopsy
- **FR2.1**: Report missing value count per column and percentage.
- **FR2.2**: Flag exact duplicate rows.
- **FR2.3**: Identify constant columns with single unique value.
- **FR2.4**: Flag invalid numeric measurements (non-numeric, negative when biological constraints violated).
- **FR2.5**: Report IQR-based outlier candidates (Q1 - 1.5×IQR, Q3 + 1.5×IQR) without automatic removal.

**Acceptance**: For a 100-row dataset with 5 missing values, 2 duplicates, 1 constant column, and planted outliers, the diagnostic correctly identifies all issues. No data is modified without explicit user action.

### FR3: Scientific Reconstruction
- **FR3.1**: Descriptive statistics: mean, median, SD, min, max, Q1, Q3, IQR, skewness, kurtosis.
- **FR3.2**: Welch's t-test for two independent groups, returning t-statistic, p-value, degrees of freedom, Cohen's d.
- **FR3.3**: One-way ANOVA (Welch's or standard) for ≥3 groups, returning F-statistic, p-value, η².
- **FR3.4**: Pearson and Spearman correlation with p-values and confidence intervals where applicable.
- **FR3.5**: Display statistical assumptions: normality (Shapiro-Wilk if n<5000, else Anderson-Darling), variance homogeneity (Levene), sample size adequacy.
- **FR3.6**: Report limitations: test power, missing data impact, multiple comparison warnings.

**Acceptance**: For a synthetic two-group dataset (group A: n=30, mean=10, SD=2; group B: n=30, mean=12, SD=2), t-test returns p<0.05, Cohen's d ≈ 1.0 ±0.2. Normality and variance tests execute. Report includes method, assumptions, and interpretation guidance.

### FR4: Evidence Fusion
- **FR4.1**: Query Europe PMC REST API for literature relevant to user-specified terms.
- **FR4.2**: Return up to 10 results with title, authors, journal, publication year, DOI, PMID, and direct URL.
- **FR4.3**: Handle network timeouts, API rate limits, and malformed responses gracefully with user-visible warnings.
- **FR4.4**: Cache results during session to minimize redundant requests.

**Acceptance**: Query "enzyme kinetics NADH" returns ≥5 real publications with valid metadata. Network disconnect produces error message, not a crash. No fabricated DOIs or PMIDs.

### FR5: Research Report
- **FR5.1**: Generate HTML report with sections: Dataset Summary, Quality Diagnostics, Statistical Results, Evidence Sources, Methods, Limitations.
- **FR5.2**: Include transformation audit trail: operations applied, timestamp, parameters.
- **FR5.3**: Include references section with clickable DOI/PMID links.
- **FR5.4**: Offer Markdown export alternative.
- **FR5.5**: Report downloadable via Streamlit download button.

**Acceptance**: After running t-test and literature search, report contains dataset name, test results with effect size, literature table with ≥3 citations, methods description, and disclaimer about statistical assumptions. HTML renders correctly in browser.

### FR6: Streamlit Interface
- **FR6.1**: Halloween-inspired theme: purple (#8B5CF6), charcoal (#2D2D2D), emerald (#10B981) accents.
- **FR6.2**: Navigation sidebar: Data Upload, Quality Diagnostics, Statistical Analysis, Literature Search, Report Generation.
- **FR6.3**: Interactive plots: histograms, box plots, correlation heatmaps.
- **FR6.4**: Explicit transformation controls: "Remove Missing Rows," "Remove Duplicates," "Drop Constant Columns" with confirmation prompts.
- **FR6.5**: Session state persistence: uploaded dataset, transformations, analysis results.

**Acceptance**: User navigates between pages without losing uploaded data. Transformation buttons show preview and require explicit "Apply" action. Visual theme matches specified palette. No automatic data modification.

## Non-Functional Requirements

### NFR1: Performance
- Load 10,000-row dataset in <5 seconds.
- Statistical computations complete in <3 seconds for n=1000.

### NFR2: Reliability
- Graceful handling of malformed CSV, empty files, non-numeric columns in numeric tests.
- Zero fabricated scientific data or citations.
- Preserve original dataset in session state; transformations create new copies.

### NFR3: Usability
- Clear error messages for unsupported file formats, missing columns, insufficient sample sizes.
- Tooltips for statistical terms (p-value, effect size, IQR).
- Visual distinction between diagnostic findings and applied transformations.

### NFR4: Scientific Integrity
- Statistical assumptions explicitly checked and reported.
- Effect sizes and confidence intervals provided alongside p-values.
- Limitations and caveats documented in reports.
- No automatic outlier removal without user approval.
- Distinguish correlation from causation in UI text.

### NFR5: Resource Constraints
- CPU-only execution.
- RAM usage <1 GB for 10,000-row datasets.
- No model downloads or paid API dependencies.

## Out of Scope (MVP)
- Multi-file dataset merging.
- Advanced imputation methods (e.g., KNN, model-based).
- Machine learning model training.
- Real-time collaboration.
- Database persistence.
- User authentication.
- Non-parametric tests beyond Mann-Whitney or Kruskal-Wallis (future enhancement).
- Bayesian statistics.
- Survival analysis.
