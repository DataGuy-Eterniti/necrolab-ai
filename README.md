# NecroLab AI

> **Dead Data. Living Discoveries.**

NecroLab AI is a CPU-only scientific data analysis platform built for **Kiroween 2026 — Frankenstein Category**.
It resurrects messy CSV/XLSX datasets through a five-step pipeline: quality diagnostics, statistical tests with assumption checks, live literature search, and reproducible report export.

---

## Features

| Step | Page | Capability |
|------|------|------------|
| 1 | Data Resurrection | Upload CSV/XLSX or load the built-in enzyme-kinetics demo |
| 2 | Data Autopsy | Missing values, duplicates, constant columns, IQR outliers |
| 3 | Reconstruction | Welch t-test, one-way ANOVA, Pearson/Spearman correlation, correlation matrix — all with assumption checks and effect sizes |
| 4 | Evidence Fusion | Live Europe PMC literature search (no fabrication) |
| 5 | Report | Self-contained HTML or Markdown report + JSON reproducibility manifest |

**Scientific hardening**
- SHA-256 dataset hash guards stale-state invalidation — re-uploading the same file never clears approved transforms
- Reproducibility manifests record dataset hash, transform history, test parameters, and software versions
- Zero-IQR columns are skipped (not spuriously flagged); zero-variance inputs return an explicit error
- All statistical tests report p-value, effect size, assumption check results, and limitations

**Branding**
- Near-black/silver/purple/emerald cinematic dark theme
- System sans-serif typography (`-apple-system`, `Segoe UI`, etc.) for body; monospace only for code

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/your-org/necrolab-ai
cd necrolab-ai

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch
streamlit run app.py
```

The app opens at `http://localhost:8501`.

---

## Demo Dataset

`data/demo_enzyme_kinetics.csv` — 152 rows, 9 columns  
Columns: `sample_id`, `enzyme_type`, `substrate_conc_mM`, `enzyme_activity_U_mL`, `temperature_C`, `pH`, `reaction_time_min`, `replicate`, `batch_id`  
Realistic imperfections: 4 missing values, 2 duplicate rows, 1 constant column (`batch_id`).

---

## Running Tests

```bash
# All tests (excluding live network tests)
python -m pytest tests/ -q --tb=short

# Include live Europe PMC connectivity test (requires internet)
python -m pytest tests/ -q --tb=short -m "network or not network"
```

Expected: **184+ passing**, 0 failing.

---

## Project Structure

```
necrolab-ai/
├── app.py                   # Streamlit application
├── requirements.txt         # Python dependencies
├── data/
│   └── demo_enzyme_kinetics.csv
├── assets/
│   └── style.css
├── src/
│   ├── resurrection.py      # Dataset loading & hashing
│   ├── autopsy.py           # Quality diagnostics
│   ├── transforms.py        # Explicit transforms with audit trail
│   ├── reconstruction.py    # Statistical tests
│   ├── evidence.py          # Europe PMC search
│   ├── reporter.py          # HTML/Markdown report generation
│   └── reproducibility.py  # Reproducibility manifest
└── tests/
    ├── test_resurrection.py
    ├── test_autopsy.py
    ├── test_transforms.py
    ├── test_reconstruction.py
    ├── test_evidence.py
    ├── test_reporter.py
    ├── test_properties.py   # Property-based tests (Hypothesis)
    ├── test_reproducibility.py
    ├── test_app.py          # Streamlit AppTest suite
    └── test_eupmc_live.py   # Live connectivity tests (network-marked)
```

---

## Dependencies

All CPU-only, no paid APIs, open-source:

| Package | Version | Purpose |
|---------|---------|---------|
| streamlit | 1.68+ | Web UI |
| pandas | 3.1+ | Data manipulation |
| numpy | 2.5+ | Numerics |
| scipy | 1.18+ | Statistical tests |
| plotly | 7.2+ | Interactive charts |
| openpyxl | 3.1+ | Excel read/write |
| requests | 2.34+ | Europe PMC API |
| hypothesis | 6.170+ | Property-based testing |
| jinja2 | 3.1+ | Report templating |

---

## Competition Context

Built for **Kiroween 2026 — Frankenstein Category** using [Kiro IDE](https://kiro.dev).
The `.kiro/` directory contains specs (requirements, design, tasks) generated and executed
with Kiro's spec-driven development workflow.

---

## License

MIT License — see [LICENSE](LICENSE).