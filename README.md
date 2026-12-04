<div align="center">

# NecroLab AI

<img src="assets/banner.png" alt="NecroLab AI — Dead Data. Living Discoveries." width="100%">

### Scientific Data Resurrection and Reproducible Computational Analysis

*Dead Data. Living Discoveries.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Framework-Streamlit-red.svg)](https://streamlit.io/)
[![Offline regression](https://img.shields.io/badge/Reported%20offline%20tests-231%20passed-brightgreen.svg)](#testing-and-validation)
[![Kiro](https://img.shields.io/badge/Built%20with-Kiro-8957e5.svg)](https://kiro.dev/)
[![Compute](https://img.shields.io/badge/Compute-CPU%20only-lightgrey.svg)](#technical-architecture)

Kiroween 2026 · Frankenstein Category

[Overview](#overview) · [Methodology](#scientific-methodology) · [Installation](#installation) · [Kiro](#kiro-integration) · [Research](#research-direction) · [Citation](#citation)

</div>

---

## Overview

NecroLab AI is an open-source, provenance-aware scientific software platform for transforming imperfect experimental datasets into transparent, interpretable and reproducible computational analyses. It combines data-quality diagnostics, human-approved preprocessing, statistical inference, scientific literature discovery and research reporting in a unified environment.

Developed at the intersection of biochemistry, computational biology and scientific software engineering, the platform runs on CPU-only infrastructure without paid application APIs.

## Demonstration

<!-- Add confirmed public deployment and YouTube URLs here before submission. -->

The application includes a synthetic enzyme-kinetics dataset for an end-to-end demonstration. Follow the installation instructions below to run it locally.

## Research Motivation and Objectives

Missing measurements, duplicate observations, extreme values and undocumented preprocessing decisions can influence scientific interpretation. Fragmented analytical workflows can further complicate independent reproduction.

The engineering objective is to provide an accessible analysis platform that preserves data provenance and supports responsible interpretation. Proposed research objectives include evaluating the impact of data-quality defects and preprocessing choices on statistical estimation, uncertainty and hypothesis testing. These are future investigations, not established research findings.

## Scientific Methodology

| Stage | Module | Function |
|---|---|---|
| I | Data Resurrection | CSV/XLSX ingestion, demonstration datasets and dataset fingerprinting |
| II | Data Autopsy | Missing values, duplicates, constant variables and IQR outlier diagnostics |
| III | Statistical Reconstruction | Statistical tests, assumption checks, effect sizes and visualizations |
| IV | Evidence Fusion | Traceable scientific literature retrieval through Europe PMC |
| V | Reproducible Research | HTML/Markdown reports and JSON reproducibility manifests |

### Data integrity and preprocessing

Original data are preserved. Approved transformations are recorded in an audit trail. SHA-256 dataset fingerprinting supports identification and state management; uploading identical data should not unnecessarily reset approved transformations.

The interquartile range (IQR) is Q3 − Q1. Potential outliers are flagged outside Q1 − 1.5 × IQR and Q3 + 1.5 × IQR. Zero-IQR columns are skipped. Flagged observations are not automatically invalid experimental measurements.

### Statistical reconstruction

| Method | Application |
|---|---|
| Descriptive statistics | Characterize distributions |
| Welch's t-test | Compare independent group means |
| One-way ANOVA | Compare multiple group means |
| Pearson correlation | Assess linear association |
| Spearman correlation | Assess rank-based monotonic association |
| Correlation matrix | Explore multivariable relationships |

Relevant test statistics, p-values, effect sizes, assumption checks and limitations are reported where applicable. Degenerate inputs are handled explicitly. Researchers remain responsible for selecting appropriate methods and interpreting results.

### Evidence and reporting

Europe PMC supplies traceable publication metadata and source links. External connectivity may affect availability. The platform does not fabricate references when retrieval fails.

Reports document analytical methods and results. Machine-readable manifests record dataset fingerprints, transformation histories, statistical parameters and software versions.

## Technical Architecture

```mermaid
flowchart TD
    A[CSV or XLSX data] --> B[Data Resurrection]
    B --> C[Data Autopsy]
    C --> D[Human review and approved transformations]
    D --> E[Statistical Reconstruction]
    E --> F[Research report]
    G[Europe PMC] --> H[Evidence Fusion]
    H --> F
    B --> I[Reproducibility manifest]
    D --> I
    E --> I
    F --> J[HTML and Markdown]
    I --> K[JSON export]
```

Scientific computation is separated from the Streamlit presentation layer.

## Installation

Python 3.12 is recommended. No dedicated GPU is required. Internet connectivity is needed for dependency installation and live literature retrieval.

```bash
git clone https://github.com/DataGuy-Eterniti/necrolab-ai.git
cd necrolab-ai
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501. Dependency specifications are maintained in [requirements.txt](requirements.txt).

## Demonstration Dataset

[data/demo_enzyme_kinetics.csv](data/demo_enzyme_kinetics.csv) contains 152 observations and nine variables, with deliberately introduced missing values, duplicates and a constant column.

| Variable | Description |
|---|---|
| sample_id | Sample identifier |
| enzyme_type | Enzyme category |
| substrate_conc_mM | Substrate concentration |
| enzyme_activity_U_mL | Enzyme activity |
| temperature_C | Temperature |
| pH | Experimental pH |
| reaction_time_min | Reaction duration |
| replicate | Replicate identifier |
| batch_id | Batch identifier |

This synthetic dataset is for software demonstration and validation, not evidence of biological discoveries. See [data provenance](research/DATA_PROVENANCE.md).

## Testing and Validation

Reported offline development regression: **231 passed, 0 failed, 1 skipped, 2 deselected network tests.** This is a historical result, not a live CI badge or validation of subsequent changes.

```bash
python -m pytest tests/ -q --tb=short -m "not network"
python -m pytest tests/test_app.py -q --tb=short
python -m pytest tests/test_properties.py -q --tb=short
```

Run external connectivity tests separately:

```bash
python -m pytest tests/test_eupmc_live.py -q --tb=short
```

The project uses unit tests, Hypothesis property-based tests and Streamlit AppTest integration tests. Tested properties include transformation idempotency, row-count monotonicity, hash stability, correlation bounds and audit-trail growth. Software tests do not independently establish biological validity.

## Repository Structure

```text
necrolab-ai/
├── .kiro/
│   ├── specs/necrolab-ai/
│   ├── steering/
│   └── hooks/
├── .streamlit/
├── assets/
├── data/
├── docs/KIRO_USAGE.md
├── research/
│   ├── PROTOCOL.md
│   ├── DATA_PROVENANCE.md
│   ├── LIMITATIONS.md
│   └── EXPERIMENT_LOG.md
├── src/
│   ├── resurrection.py
│   ├── autopsy.py
│   ├── transforms.py
│   ├── reconstruction.py
│   ├── evidence.py
│   ├── reporter.py
│   └── reproducibility.py
├── tests/
├── app.py
├── requirements.txt
├── requirements_deploy.txt
├── AI_USAGE.md
├── CITATION.cff
├── LICENSE
└── README.md
```

## Technology Stack

| Technology | Application |
|---|---|
| Python, Pandas, NumPy | Scientific computing and data manipulation |
| SciPy | Statistical inference |
| Streamlit, Plotly | Interactive analytical interface and charts |
| OpenPyXL | Excel support |
| Requests, Europe PMC | Scientific literature retrieval |
| Jinja2 | Report templating |
| Pytest, Hypothesis, Streamlit AppTest | Automated validation |
| Kiro IDE | Spec-driven AI-assisted development |
| Git and GitHub | Version control and distribution |

## Kiro Integration

NecroLab AI was initiated for Kiroween 2026 in a Kiro spec session. Kiro contributed to requirements, design, implementation tasks, scientific module development and testing.

- [Requirements](.kiro/specs/necrolab-ai/requirements.md): functional requirements and correctness properties.
- [Design](.kiro/specs/necrolab-ai/design.md): architecture, data flow and testing strategy.
- [Tasks](.kiro/specs/necrolab-ai/tasks.md): ordered implementation plan.
- [Steering](.kiro/steering/): product, technology and repository conventions.
- [Regression hook](.kiro/hooks/regression-on-save.json): configured to run regression tests after relevant source-file saves.
- [Property-based tests](tests/test_properties.py): executable correctness properties derived from the specifications using Hypothesis.

See [Kiro usage documentation](docs/KIRO_USAGE.md). ChatGPT assisted with planning, scientific review and later implementation refinements; see [AI usage](AI_USAGE.md).

## Research Direction

Proposed research question: How do data-quality defects and preprocessing strategies influence statistical inference in biochemical datasets?

Future experiments will assess missing-data mechanisms, duplicate and extreme-value contamination, alternative preprocessing methods, estimation bias, RMSE, Type I error, power, confidence interval coverage and computational requirements.

The proposed validation strategy includes controlled synthetic simulations, suitable real-world biochemical datasets, independent baselines, fixed random seeds, ablations, uncertainty quantification and publication-quality figures. Independent benchmarking is not yet complete.

## Research Documentation

| Document | Purpose |
|---|---|
| [Protocol](research/PROTOCOL.md) | Research methodology |
| [Data provenance](research/DATA_PROVENANCE.md) | Dataset origins |
| [Limitations](research/LIMITATIONS.md) | Scientific and technical constraints |
| [Experiment log](research/EXPERIMENT_LOG.md) | Development and validation history |
| [AI usage](AI_USAGE.md) | Development-tool disclosure |
| [Citation metadata](CITATION.cff) | Software citation information |

## Limitations

- Synthetic demonstration data are not biological evidence.
- Statistical validity depends on experimental design, assumptions and data quality.
- Flagged outliers require human scientific judgment.
- Available methods do not cover all experimental designs.
- Literature discovery depends on external connectivity.
- Large datasets may encounter memory or performance constraints.
- Independent scientific benchmarking remains proposed.

This software is not intended for clinical diagnosis or automated high-stakes medical decisions.

## Roadmap

- [x] Integrated scientific analysis workflows and reproducibility reporting.
- [x] Kiro specifications, steering and regression hook configuration.
- [x] Automated offline software validation (reported development run).
- [ ] Formal independent scientific benchmarking and sensitivity analyses.
- [ ] Real-world biochemical dataset validation.
- [ ] Versioned releases and archival research artifacts.
- [ ] Investigate DOI archiving and manuscript preparation, subject to sufficient evidence.

## AI Assistance and Accountability

Kiro and ChatGPT were used as development tools. Human project ownership, methodological decisions, interpretation and responsibility remain with the author. See [AI_USAGE.md](AI_USAGE.md).

## Citation

Suggested software citation:

Adeniji, E. A. (2026). *NecroLab AI: Scientific Data Resurrection and Reproducible Computational Analysis* [Computer software]. GitHub. https://github.com/DataGuy-Eterniti/necrolab-ai

Please identify the specific Git commit or released version used. See [CITATION.cff](CITATION.cff). No peer-reviewed publication or DOI is claimed.

## Author

Elijah Adetomiwa Adeniji — Biochemistry, computational biology, molecular bioinformatics and artificial intelligence.

[GitHub profile](https://github.com/DataGuy-Eterniti)

## Acknowledgements

Kiro, AWS, the Kiroween organizers, Europe PMC and the open-source scientific Python community.

## License

MIT License. See [LICENSE](LICENSE).

---

<div align="center">

*Dead Data. Living Discoveries.*

</div>
