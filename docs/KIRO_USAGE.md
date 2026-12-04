# NecroLab AI — Kiro Usage Documentation

This document describes how [Kiro IDE](https://kiro.dev) was used to design and build NecroLab AI for **Kiroween 2026 — Frankenstein Category**.

---

## What Is Kiro?

Kiro is an AI-powered development environment built on VS Code. It supports two primary modes:

- **Vibe sessions** — conversational coding and exploration
- **Spec sessions** — structured requirements → design → tasks workflow

NecroLab AI was built entirely within a Kiro spec session.

---

## Spec-Driven Development Workflow

### Phase A — Specification

Three spec documents were generated and refined interactively:

| File | Purpose |
|------|---------|
| `.kiro/specs/necrolab-ai/requirements.md` | Functional and non-functional requirements, user stories, acceptance criteria, correctness properties |
| `.kiro/specs/necrolab-ai/design.md` | Architecture, module design, data flow, property-based testing plan |
| `.kiro/specs/necrolab-ai/tasks.md` | Ordered implementation tasks with sub-tasks |

The requirements document specified **correctness properties** that the implementation must satisfy. These were encoded as property-based tests using [Hypothesis](https://hypothesis.readthedocs.io/).

### Phase B — Implementation

Kiro executed each task from `tasks.md` sequentially, implementing:

- 6 scientific modules (`src/`)
- Streamlit multi-page application (`app.py`)
- Demo dataset (`data/demo_enzyme_kinetics.csv`)
- CSS theme (`assets/style.css`)

After each module, Kiro ran the test suite and fixed failures before proceeding.

### Phase C — Testing

184 tests were written and passing before any UI work began:
- Unit tests for each module
- Property-based tests (Hypothesis) for round-trip, monotonicity, and type invariants
- Edge case tests for zero-IQR, zero-variance, empty inputs, and constant columns

### Phase 4 — Hardening

A fourth phase added:
- SHA-256 dataset hashing and stale-state invalidation
- `ReproducibilityManifest` for full provenance tracking
- Streamlit AppTest integration tests
- Live Europe PMC connectivity tests (network-marked)
- Cinematic UI refinements (system sans-serif font, single video render path, organizer logo slot)

---

## Kiro Features Used

### Steering Files

`.kiro/steering/` contains persistent project context injected into every Kiro session:

| File | Content |
|------|---------|
| `tech.md` | Technology stack, Python version, dependency constraints |
| `structure.md` | File layout conventions |
| `product.md` | Product vision, competition context, design principles |

### Agent Hooks

`.kiro/hooks/regression-on-save.json` — a `PostFileSave` hook that runs `pytest tests/ -q --tb=short -x` automatically whenever a `src/**/*.py` file is saved.

---

## Correctness Properties (Property-Based Tests)

The spec defined formal correctness properties encoded in `tests/test_properties.py`:

| Property | Description |
|----------|-------------|
| Row-count monotonicity | Removing rows never increases row count |
| Column-count monotonicity | Dropping columns never increases column count |
| Idempotency | Applying a remove-duplicates transform twice gives the same result as once |
| Hash stability | The same DataFrame always produces the same SHA-256 hash prefix |
| Descriptive stats range | Mean is always between min and max |
| Correlation bounds | Pearson r is always in [-1, 1] |
| Audit trail growth | Each transform adds exactly one entry to the audit log |

---

## Running the Full Stack with Kiro

1. Open the workspace in Kiro IDE
2. Open the spec: `.kiro/specs/necrolab-ai/tasks.md`
3. Click **Run All Tasks** to re-execute the full implementation plan
4. Or use the **Analyze Requirements** action to review and refine the spec

---

*NecroLab AI — Kiroween 2026 · Frankenstein Category*