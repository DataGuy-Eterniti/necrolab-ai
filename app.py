"""
NecroLab AI -- Streamlit Application
Dead Data. Living Discoveries.
Kiroween 2026 -- Frankenstein Category
"""
from __future__ import annotations
import base64, hashlib, io, sys
from html import escape
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.autopsy import full_autopsy
from src.evidence import search_eupmc
from src.reconstruction import (
    correlation_matrix, descriptive_stats, one_way_anova,
    pearson_corr, run_assumption_checks, spearman_corr, welch_t_test,
)
from src.reporter import generate_html_report, generate_markdown_report
from src.reproducibility import ReproducibilityManifest
from src.resurrection import (
    dataframe_hash, demo_dataset_metadata, load_demo_dataset,
    parse_upload, preview,
)
from src.transforms import (
    TransformAudit, drop_constant_columns, remove_duplicates, remove_missing_rows,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NecroLab AI",
    page_icon="\U0001f9ec",
    layout="wide",
    initial_sidebar_state="auto",
)

_CSS_PATH = Path(__file__).parent / "assets" / "style.css"
if _CSS_PATH.exists():
    st.markdown(f"<style>{_CSS_PATH.read_text()}</style>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
_DEFAULTS: dict = {
    "df_original": None, "df_working": None, "dataset_name": "",
    "dataset_hash": None, "audit": None, "manifest": None,
    "autopsy_results": None, "stats_results": [], "literature": [],
    "demo_loaded": False,
    "page": "home",
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v
if st.session_state.audit is None:
    st.session_state.audit = TransformAudit()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_DATA_DIR   = Path(__file__).parent / "data"
_ASSETS_DIR = Path(__file__).parent / "assets"


def _has_data() -> bool:
    return st.session_state.df_working is not None


def _get_df() -> pd.DataFrame:
    return st.session_state.df_working


def _invalidate_analysis() -> None:
    st.session_state.autopsy_results = None
    st.session_state.stats_results = []
    if st.session_state.manifest is not None:
        st.session_state.manifest.statistical_tests.clear()


def _load_dataset(df: pd.DataFrame, name: str, is_demo: bool = False) -> None:
    new_hash = dataframe_hash(df)
    if (st.session_state.dataset_hash == new_hash
            and st.session_state.dataset_name == name):
        return
    st.session_state.df_original     = df.copy()
    st.session_state.df_working      = df.copy()
    st.session_state.dataset_name    = name
    st.session_state.dataset_hash    = new_hash
    st.session_state.audit           = TransformAudit()
    st.session_state.manifest        = ReproducibilityManifest(name, df)
    st.session_state.autopsy_results = None
    st.session_state.stats_results   = []
    st.session_state.literature      = []
    st.session_state.demo_loaded     = is_demo


def _require_data_msg() -> None:
    st.info("Upload a dataset or load the demo on the Data Resurrection page first.")


def _load_bytes(path: Path) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def _make_blank_csv() -> bytes:
    cols = ["sample_id", "group", "measurement_1", "measurement_2",
            "measurement_3", "temperature_C", "pH", "replicate"]
    return pd.DataFrame(columns=cols).to_csv(index=False).encode()


def _make_blank_xlsx() -> bytes:
    cols = ["sample_id", "group", "measurement_1", "measurement_2",
            "measurement_3", "temperature_C", "pH", "replicate"]
    buf = io.BytesIO()
    pd.DataFrame(columns=cols).to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def _page_header(eyebrow: str, title: str, sub: str) -> None:
    st.markdown(
        f"<div style=\"margin-bottom:1.5rem\">"
        f"<div class=\"ws-eyebrow\">{eyebrow}</div>"
        f"<div class=\"ws-title\">{title}</div>"
        f"<div class=\"ws-sub\">{sub}</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _footer() -> None:
    st.markdown(
        "<div class=\"nl-footer\">"
        "<div class=\"nl-footer-left\"><strong>NecroLab AI</strong><br>"
        "Kiroween 2026 &middot; Frankenstein Category &middot; "
        "CPU-only &middot; Zero paid APIs &middot; Open-source dependencies only</div>"
        "<div class=\"nl-footer-attr\">Built with Kiro</div>"
        "</div>",
        unsafe_allow_html=True,
    )



# ---------------------------------------------------------------------------
# Navigation — sidebar hidden on home, shown in workspace
# ---------------------------------------------------------------------------
_on_home = st.session_state.page == "home"

if _on_home:
    st.markdown(
        """<style>
        [data-testid="stSidebar"] { display: none !important; }
        [data-testid="stSidebarCollapsedControl"] { display: none !important; }
        [data-testid="stMainBlockContainer"] { padding-top: 1.8rem !important; padding-bottom: 2rem !important; }
        .nl-nav { height: 68px !important; padding: 0 1rem !important; }
        .nl-nav-brand { font-size: clamp(22px, 2.6vw, 36px) !important; font-weight: 800 !important; letter-spacing: -0.04em !important; }
        .nl-nav-links a { font-size: 15px !important; }
        @media(max-width: 768px) { .nl-nav {height: 58px !important;} }
        </style>""",
        unsafe_allow_html=True,
    )
    # Thin top nav
    _nav_html = (
        "<nav class=\"nl-nav\">"
        "<div class=\"nl-nav-brand\">Necro<em>Lab AI</em></div>"
        "<ul class=\"nl-nav-links\">"
        "<li><a href=\"#platform\">Platform</a></li>"
        "<li><a href=\"#research\">Research</a></li>"
        "<li><a href=\"#resources\">Resources</a></li>"
        "</ul>"
        "</nav>"
    )
    st.markdown(_nav_html, unsafe_allow_html=True)
else:
    with st.sidebar:
        st.markdown(
            "<div class=\"sidebar-brand\">"
            "<div class=\"brand-dot\"></div>"
            "<span style=\"font-weight:700;font-size:1rem;color:#F5F3FF;\">"
            "Necro<span style=\"color:#A78BFA;\">Lab AI</span></span>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.caption("Dead Data. Living Discoveries.")
        st.divider()

        _page_sel = st.radio(
            "Navigate",
            ["Data Resurrection", "Data Autopsy",
             "Reconstruction", "Evidence Fusion", "Report"],
            label_visibility="collapsed",
            key="sidebar_page",
        )
        st.session_state.page = _page_sel.lower().replace(" ", "_")
        if st.button("Back to Home", key="btn_back_home"):
            st.session_state.page = "home"
            st.rerun()

        st.divider()
        if _has_data():
            df_cur = _get_df()
            st.markdown(
                f"<div style=\"font-size:0.75rem;color:#A49BAF;line-height:1.9;\">"
                f"<b style=\"color:#F5F3FF;\">{escape(st.session_state.dataset_name)}</b><br>"
                f"{len(df_cur):,} rows \u00d7 {len(df_cur.columns)} cols<br>"
                f"<span style=\"font-family:monospace;font-size:0.68rem;color:#A78BFA;\">"
                f"#{st.session_state.dataset_hash}</span></div>",
                unsafe_allow_html=True,
            )
            st.caption(f"Transforms: {len(st.session_state.audit.entries)}")
        else:
            st.markdown(
                "<div style=\"font-size:0.78rem;color:#A49BAF;\">No dataset loaded.</div>",
                unsafe_allow_html=True,
            )

page = st.session_state.page


# ---------------------------------------------------------------------------
# HOME PAGE
# ---------------------------------------------------------------------------
if page == "home":
    _demo_mp4 = _ASSETS_DIR / "demo.mp4"
    _has_video = _demo_mp4.exists()

    # Cinematic hero: isolated HTML keeps the video and headline in one layer.
    if _has_video:
        from streamlit.components.v1 import html as component_html
        _video_b64 = base64.b64encode(_demo_mp4.read_bytes()).decode("ascii")
        _hero_document = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}html,body{margin:0;height:100%;background:#0D0B14;font-family:Arial,sans-serif;color:#F5F3FF}
.hero{height:100vh;position:relative;overflow:hidden;display:flex;align-items:center;background:#0D0B14}
.hero video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center;opacity:.92}
.shade{position:absolute;inset:0;background:linear-gradient(90deg,rgba(13,11,20,.94),rgba(13,11,20,.65) 40%,rgba(13,11,20,.08) 85%),linear-gradient(0deg,rgba(13,11,20,.60),transparent 35%);pointer-events:none}
.copy{position:relative;z-index:1;padding:clamp(20px,3vw,48px);max-width:800px;transform:translateY(-12px)}
.eyebrow{color:#C4B5FD;font-size:13px;font-weight:600;letter-spacing:.18em;text-transform:uppercase;margin-bottom:18px}
h1{font-size:clamp(34px,4.5vw,64px);line-height:1.08;letter-spacing:-.035em;margin:0 0 24px;font-weight:700}
p{font-size:clamp(16px,1.6vw,22px);line-height:1.5;color:#E0DAEA;margin:0;max-width:560px}
button{position:absolute;right:18px;bottom:18px;z-index:2;background:#171321;color:#F5F3FF;border:1px solid #A49BAF;border-radius:4px;padding:8px 12px;cursor:pointer}
</style></head><body><section class="hero">
<video id="film" muted loop playsinline preload="auto" aria-hidden="true" src="data:video/mp4;base64,__VIDEO__"></video>
<div class="shade"></div><div class="copy"><div class="eyebrow">NecroLab AI · Scientific research</div><h1>Dead data.<br>Living discoveries.</h1><p>Transform experimental data into reproducible science.</p></div>
<button id="toggle" type="button" aria-label="Play or pause background video">Play</button></section>
<script>
const v=document.getElementById('film'), b=document.getElementById('toggle');
v.muted=true;
function sync(){b.textContent=v.paused?'Play':'Pause';}
v.addEventListener('play',sync);v.addEventListener('pause',sync);
b.addEventListener('click',()=>{if(v.paused){v.play().catch(sync)}else{v.pause()}});
if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches){v.autoplay=true;v.play().catch(sync)}
sync();
</script></body></html>"""
        component_html(_hero_document.replace("__VIDEO__", _video_b64), height=460, scrolling=False)
    else:
        st.markdown(
            '<div class="nl-hero"><div class="nl-hero-static"></div>'
            '<div class="nl-hero-overlay"></div><div class="nl-hero-content">'
            '<div class="nl-eyebrow">NecroLab AI · Scientific research</div>'
            '<h1 class="nl-wordmark">Dead data.<br>Living discoveries.</h1>'
            '<p class="nl-descriptor">Transform experimental data into reproducible science.</p>'
            '</div></div>', unsafe_allow_html=True)


    # Launch workspace button via Streamlit (JS anchor won't navigate pages)
    _lc1, _lc2, _lc3 = st.columns([1, 1, 3])
    with _lc1:
        if st.button("Launch Workspace", type="primary", use_container_width=True, key="home_launch"):
            st.session_state.page = "data_resurrection"
            st.rerun()
    with _lc2:
        if st.button("Try Demo", use_container_width=True, key="home_demo"):
            st.session_state.page = "data_resurrection"
            df_demo, _ = load_demo_dataset()
            _load_dataset(df_demo, "demo_enzyme_kinetics.csv", is_demo=True)
            st.rerun()

    # --- Platform section ---
    st.markdown(
        "<div class=\"nl-section\" id=\"platform\">"
        "<div class=\"nl-section-eyebrow\">The Platform</div>"
        "<h2 class=\"nl-section-title\">A five-step pipeline from raw data to reproducible science</h2>"
        "<p class=\"nl-section-body\">NecroLab AI guides you from dataset ingestion "
        "through quality diagnostics, rigorous statistical analysis, and live literature retrieval "
        "to a fully provenance-tracked research report.</p>"
        "<div class=\"nl-pipeline\">"
        "<div class=\"nl-pipeline-step\"><div class=\"nl-pipeline-num\">01</div>"
        "<div class=\"nl-pipeline-name\">Resurrect</div>"
        "<div class=\"nl-pipeline-desc\">Upload CSV or XLSX, or load the built-in enzyme-kinetics dataset.</div></div>"
        "<div class=\"nl-pipeline-step\"><div class=\"nl-pipeline-num\">02</div>"
        "<div class=\"nl-pipeline-name\">Autopsy</div>"
        "<div class=\"nl-pipeline-desc\">Diagnose missing values, duplicates, constant columns, and IQR outliers.</div></div>"
        "<div class=\"nl-pipeline-step\"><div class=\"nl-pipeline-num\">03</div>"
        "<div class=\"nl-pipeline-name\">Reconstruct</div>"
        "<div class=\"nl-pipeline-desc\">Welch t-test, ANOVA, Pearson and Spearman correlation with effect sizes.</div></div>"
        "<div class=\"nl-pipeline-step\"><div class=\"nl-pipeline-num\">04</div>"
        "<div class=\"nl-pipeline-name\">Evidence</div>"
        "<div class=\"nl-pipeline-desc\">Search Europe PMC for peer-reviewed literature. No citations are fabricated.</div></div>"
        "<div class=\"nl-pipeline-step\"><div class=\"nl-pipeline-num\">05</div>"
        "<div class=\"nl-pipeline-name\">Report</div>"
        "<div class=\"nl-pipeline-desc\">Export HTML or Markdown with a full provenance manifest and dataset hash.</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    # --- Research section ---
    st.markdown(
        "<div class=\"nl-section\" id=\"research\">"
        "<div class=\"nl-section-eyebrow\">Research Principles</div>"
        "<h2 class=\"nl-section-title\">Scientific integrity at every step</h2>"
        "<div class=\"nl-principles\">"
        "<div class=\"nl-principle\">"
        "<div class=\"nl-principle-title\">Honest Statistics</div>"
        "<div class=\"nl-principle-body\">Every test reports assumption checks, effect sizes, "
        "and explicit limitations. p-values are presented in context, never in isolation.</div></div>"
        "<div class=\"nl-principle\">"
        "<div class=\"nl-principle-title\">Reproducibility</div>"
        "<div class=\"nl-principle-body\">SHA-256 dataset hashing, transformation audit trails, "
        "and versioned provenance manifests support reproducibility and review.</div></div>"
        "<div class=\"nl-principle\">"
        "<div class=\"nl-principle-title\">No Fabrication</div>"
        "<div class=\"nl-principle-body\">Literature references come from live Europe PMC queries. "
        "Statistical results are computed, not invented. Synthetic data is explicitly labelled.</div></div>"
        "<div class=\"nl-principle\">"
        "<div class=\"nl-principle-title\">Human Oversight</div>"
        "<div class=\"nl-principle-body\">Every transformation requires deliberate confirmation. "
        "Original datasets remain immutable throughout the session.</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    # --- Resources section (downloads) ---
    st.markdown(
        "<div class=\"nl-section\" id=\"resources\">"
        "<div class=\"nl-section-eyebrow\">Resources</div>"
        "<h2 class=\"nl-section-title\">Dataset templates</h2>"
        "<p class=\"nl-section-body\">Download a blank template to structure your data "
        "before uploading, or start with the included enzyme-kinetics demo dataset.</p>"
        "<div class=\"nl-dl-row\">",
        unsafe_allow_html=True,
    )

    _dl1, _dl2, _dl3, _dl4 = st.columns(4)
    with _dl1:
        st.markdown(
            "<div class=\"nl-dl-cell\">"
            "<div class=\"nl-dl-label\">CSV Template</div>"
            "<div class=\"nl-dl-name\">blank_template.csv</div>"
            "<div class=\"nl-dl-desc\">Eight-column starter template with standard scientific headers.</div>",
            unsafe_allow_html=True,
        )
        st.download_button("Download CSV", data=_make_blank_csv(),
                           file_name="blank_template.csv", mime="text/csv",
                           use_container_width=True, key="dl_blank_csv")
        st.markdown("</div>", unsafe_allow_html=True)

    with _dl2:
        st.markdown(
            "<div class=\"nl-dl-cell\">"
            "<div class=\"nl-dl-label\">XLSX Template</div>"
            "<div class=\"nl-dl-name\">blank_template.xlsx</div>"
            "<div class=\"nl-dl-desc\">Same structure as the CSV template in Excel format.</div>",
            unsafe_allow_html=True,
        )
        st.download_button("Download XLSX", data=_make_blank_xlsx(),
                           file_name="blank_template.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True, key="dl_blank_xlsx")
        st.markdown("</div>", unsafe_allow_html=True)

    with _dl3:
        _demo_csv_path = _DATA_DIR / "demo_enzyme_kinetics.csv"
        st.markdown(
            "<div class=\"nl-dl-cell\">"
            "<div class=\"nl-dl-label\">Demo Dataset</div>"
            "<div class=\"nl-dl-name\">demo_enzyme_kinetics.csv</div>"
            "<div class=\"nl-dl-desc\">Synthetic enzyme-kinetics dataset. "
            "152 rows, 9 columns. Includes missing values, duplicates, and an outlier.</div>",
            unsafe_allow_html=True,
        )
        if _demo_csv_path.exists():
            st.download_button("Download Demo CSV",
                               data=_load_bytes(_demo_csv_path),
                               file_name="demo_enzyme_kinetics.csv",
                               mime="text/csv",
                               use_container_width=True, key="dl_demo_csv")
        st.markdown("</div>", unsafe_allow_html=True)

    with _dl4:
        st.markdown(
            "<div class=\"nl-dl-cell\">"
            "<div class=\"nl-dl-label\">Excel Demo</div>"
            "<div class=\"nl-dl-name\">demo_enzyme_kinetics.xlsx</div>"
            "<div class=\"nl-dl-desc\">Same synthetic demo dataset in Excel format.</div>",
            unsafe_allow_html=True,
        )
        _make_demo_xlsx = lambda: (
            lambda buf: (pd.read_csv(_DATA_DIR / "demo_enzyme_kinetics.csv")
                           .to_excel(buf, index=False, engine="openpyxl") or buf.getvalue())
        )(io.BytesIO())
        try:
            _demo_xlsx_data = _make_demo_xlsx()
            st.download_button("Download Demo XLSX",
                               data=_demo_xlsx_data,
                               file_name="demo_enzyme_kinetics.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               use_container_width=True, key="dl_demo_xlsx")
        except Exception:
            st.caption("Demo XLSX not available.")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div></div>", unsafe_allow_html=True)

    # --- Demo video section ---
    st.markdown(
        "<div class=\"nl-section\" id=\"demo-video\">"
        "<div class=\"nl-section-eyebrow\">Walkthrough</div>"
        "<h2 class=\"nl-section-title\">From raw data to reproducible science</h2>"
        "</div>",
        unsafe_allow_html=True,
    )
    _demo_mp4_path = _ASSETS_DIR / "walkthrough.mp4"
    if _demo_mp4_path.exists():
        st.caption("Illustrated workflow using synthetic demonstration data; not a live screen recording.")
        st.video(str(_demo_mp4_path), autoplay=True, muted=True, loop=True)
    else:
        st.markdown(
            "<div style=\"background:#171321;border:1px solid rgba(167,139,250,0.14);border-radius:4px;"
            "padding:3rem 2rem;text-align:center;max-width:700px;margin:0 auto;\">"
            "<p style=\"font-size:0.9rem;color:#A49BAF;\">"
            "Explore the interactive sample dataset using Try Demo above.</p>"
            "</div>",
            unsafe_allow_html=True,
        )

    # --- Footer ---
    st.markdown(
        "<div class=\"nl-footer\">"
        "<div class=\"nl-footer-left\"><strong>NecroLab AI</strong><br>"
        "Kiroween 2026 &middot; Frankenstein Category &middot; "
        "CPU-only &middot; Zero paid APIs &middot; Open-source dependencies only</div>"
        "<div class=\"nl-footer-attr\">Built with Kiro</div>"
        "</div>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# DATA RESURRECTION
# ---------------------------------------------------------------------------
elif page == "data_resurrection":
    _page_header("Step 1", "Data Resurrection", "Upload your dataset or load the built-in demo to begin.")

    upload_tab, demo_tab = st.tabs(["📂 Upload Dataset", "🧪 Load Demo"])

    with upload_tab:
        uploaded = st.file_uploader(
            "Upload CSV or XLSX",
            type=["csv", "xlsx"],
            help="CSV or XLSX files only. Max recommended size: 50 MB.",
        )
        if uploaded is not None:
            try:
                df_up, upload_warnings = parse_upload(uploaded.getvalue(), uploaded.name)
                for warning in upload_warnings:
                    st.warning(warning)
                _load_dataset(df_up, uploaded.name)
                st.success(f"Loaded **{uploaded.name}** — {len(df_up):,} rows × {len(df_up.columns)} columns.")
            except ValueError as exc:
                st.error(f"Could not parse file: {exc}")

    with demo_tab:
        st.markdown(
            "<div class='panel'>"
            "<div class='panel-title'>🧪 Demo: Enzyme Kinetics</div>"
            "A synthetic enzyme-kinetics dataset with realistic missing values, duplicates, and an outlier. "
            "Ideal for exploring every NecroLab AI feature end-to-end."
            "</div>",
            unsafe_allow_html=True,
        )
        meta = demo_dataset_metadata()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Rows", f"{meta['rows']:,}")
        m2.metric("Columns", meta["cols"])
        m3.metric("Missing values", meta["total_missing"])
        m4.metric("Duplicate rows", meta["duplicate_rows"])

        if meta.get("constant_cols"):
            st.caption(f"Constant columns: {', '.join(meta['constant_cols'])}")

        if st.button("⚡ Load Demo Dataset", type="primary"):
            df_demo, _demo_warns = load_demo_dataset()
            _load_dataset(df_demo, "demo_enzyme_kinetics.csv", is_demo=True)
            st.success("Demo dataset loaded. Proceed to **Data Autopsy**.")
            st.rerun()

    # Dataset preview
    if _has_data():
        st.divider()
        st.markdown("### Dataset Preview")
        df_prev = _get_df()
        prev_meta = preview(df_prev)
        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Rows", f"{prev_meta['shape'][0]:,}")
        p2.metric("Columns", prev_meta["shape"][1])
        p3.metric("Numeric cols", len(prev_meta["numeric_cols"]))
        p4.metric("Missing cells", f"{int(df_prev.isna().sum().sum()):,}")
        st.dataframe(df_prev.head(20), use_container_width=True)

        with st.expander("Column dtypes"):
            dtype_df = pd.DataFrame(
                [(c, str(t)) for c, t in df_prev.dtypes.items()],
                columns=["Column", "dtype"],
            )
            st.dataframe(dtype_df, use_container_width=True, hide_index=True)

    _footer()

# ---------------------------------------------------------------------------
# DATA AUTOPSY
# ---------------------------------------------------------------------------
elif page == "data_autopsy":
    _page_header("Step 2", "Data Autopsy", "Non-destructive quality diagnostics — missing values, duplicates, outliers, and more.")

    if not _has_data():
        _require_data_msg()
    else:
        df_aut = _get_df()

        # Run autopsy (cached in session state to avoid recompute)
        if st.session_state.autopsy_results is None:
            with st.spinner("Running autopsy..."):
                st.session_state.autopsy_results = full_autopsy(df_aut)
        ar = st.session_state.autopsy_results

        # Summary metrics
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Total rows", f"{ar['total_rows']:,}")
        m2.metric("Columns", ar["total_cols"])
        m3.metric("Complete rows", f"{ar['complete_rows']:,}")
        m4.metric("Completeness", f"{ar['completeness_pct']}%")
        m5.metric("Outlier candidates", len(ar["outliers"]))

        tab_miss, tab_dup, tab_const, tab_out, tab_tf = st.tabs(
            ["Missing Values", "Duplicates", "Constant Columns", "Outliers", "Transforms"]
        )

        with tab_miss:
            st.markdown("#### Missing Value Summary")
            miss_df = ar["missing"]
            if miss_df["missing_count"].sum() == 0:
                st.success("No missing values found.")
            else:
                st.dataframe(miss_df[miss_df["missing_count"] > 0], use_container_width=True, hide_index=True)
                fig_miss = px.bar(
                    miss_df[miss_df["missing_count"] > 0],
                    x="column", y="missing_pct",
                    color="missing_pct",
                    color_continuous_scale=["#8B5CF6", "#EF4444"],
                    labels={"missing_pct": "Missing %"},
                    title="Missing % by Column",
                )
                fig_miss.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#E2E8F0")
                st.plotly_chart(fig_miss, use_container_width=True)

            if st.button("Remove rows with missing values", key="btn_remove_missing"):
                n_before = len(df_aut)
                new_df = remove_missing_rows(df_aut, st.session_state.audit)
                removed = n_before - len(new_df)
                st.session_state.df_working = new_df

                _invalidate_analysis()
                st.success(f"Removed {removed} rows with missing values. {len(new_df):,} rows remain.")
                st.rerun()

        with tab_dup:
            st.markdown("#### Duplicate Rows")
            dup_df = ar["duplicates"]
            if dup_df.empty:
                st.success("No duplicate rows found.")
            else:
                st.warning(f"{len(dup_df)} duplicate row(s) detected.")
                st.dataframe(dup_df, use_container_width=True)
            if not dup_df.empty:
                if st.button("Remove duplicate rows", key="btn_remove_dups"):
                    n_before = len(df_aut)
                    new_df = remove_duplicates(df_aut, st.session_state.audit)
                    removed = n_before - len(new_df)
                    st.session_state.df_working = new_df

                    _invalidate_analysis()
                    st.success(f"Removed {removed} duplicate row(s). {len(new_df):,} rows remain.")
                    st.rerun()

        with tab_const:
            st.markdown("#### Constant Columns")
            const_cols = ar["constant_cols"]
            if not const_cols:
                st.success("No constant columns found.")
            else:
                st.warning(f"Constant columns: {', '.join(const_cols)}")
                st.caption("These columns have no observed variation but may contain important experimental context. Review before dropping.")
                if st.button("Drop constant columns", key="btn_drop_const"):
                    new_df = drop_constant_columns(df_aut, st.session_state.audit)
                    dropped = (st.session_state.audit.entries[-1]["params"]["dropped"] if st.session_state.audit.entries else [])
                    st.session_state.df_working = new_df

                    _invalidate_analysis()
                    st.success(f"Dropped: {dropped}")
                    st.rerun()

        with tab_out:
            st.markdown("#### IQR Outlier Candidates")
            out_df = ar["outliers"]
            if out_df.empty:
                st.success("No IQR outlier candidates detected.")
            else:
                st.info(f"{len(out_df)} outlier candidate(s). Review before removal — these may be valid extreme values.")
                st.dataframe(out_df, use_container_width=True, hide_index=True)

                # Scatter for each flagged column
                flagged_cols = out_df["column"].unique().tolist()
                if flagged_cols:
                    sel_col = st.selectbox("Visualise column", flagged_cols, key="outlier_col_sel")
                    fig_out = px.strip(
                        df_aut, y=sel_col, title=f"Value distribution: {sel_col}",
                        color_discrete_sequence=["#8B5CF6"],
                    )
                    hi = out_df.loc[out_df["column"] == sel_col, "upper_fence"].iloc[0]
                    lo = out_df.loc[out_df["column"] == sel_col, "lower_fence"].iloc[0]
                    fig_out.add_hline(y=hi, line_dash="dash", line_color="#EF4444", annotation_text="Upper fence")
                    fig_out.add_hline(y=lo, line_dash="dash", line_color="#EF4444", annotation_text="Lower fence")
                    fig_out.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#E2E8F0")
                    st.plotly_chart(fig_out, use_container_width=True)

        with tab_tf:
            st.markdown("#### Transformation Audit Trail")
            audit = st.session_state.audit
            if not audit.entries:
                st.info("No transforms applied yet.")
            else:
                st.markdown(audit.to_markdown())
            if audit.entries:
                if st.button("Reset to original dataset", key="btn_reset_transforms"):
                    orig = st.session_state.df_original
                    st.session_state.df_working = orig.copy()
                    st.session_state.audit = TransformAudit()
                    _invalidate_analysis()
                    st.success("Dataset reset to original. All transforms cleared.")
                    st.rerun()

    _footer()

# ---------------------------------------------------------------------------
# RECONSTRUCTION (STATISTICAL ANALYSIS)
# ---------------------------------------------------------------------------
elif page == "reconstruction":
    _page_header("Step 3", "Reconstruction", "Run statistical tests with assumption checks and effect sizes.")

    if not _has_data():
        _require_data_msg()
    else:
        df_rec = _get_df()
        num_cols = df_rec.select_dtypes(include="number").columns.tolist()
        cat_cols = df_rec.select_dtypes(exclude="number").columns.tolist()

        if not num_cols:
            st.warning("No numeric columns in the current dataset. Transforms may have removed them.")
        else:
            analysis_type = st.selectbox(
                "Select analysis",
                ["Descriptive Statistics", "Welch's t-test", "One-way ANOVA",
                 "Pearson Correlation", "Spearman Correlation", "Correlation Matrix"],
                key="rec_analysis_type",
            )

            st.divider()

            # --- Descriptive Statistics ---
            if analysis_type == "Descriptive Statistics":
                sel_cols = st.multiselect(
                    "Columns to summarise", num_cols, default=num_cols[:4], key="desc_cols"
                )
                if sel_cols and st.button("Run Descriptive Statistics", type="primary", key="btn_desc"):
                    result_df = descriptive_stats(df_rec, sel_cols)
                    st.session_state.stats_results.append(
                        {"test": "Descriptive Statistics", "table": result_df, "error": None}
                    )

            # --- Welch t-test ---
            elif analysis_type == "Welch's t-test":
                if not cat_cols:
                    st.warning("Need at least one categorical grouping column for t-test.")
                else:
                    group_col = st.selectbox("Grouping column (categorical)", cat_cols, key="tt_group")
                    value_col = st.selectbox("Value column (numeric)", num_cols, key="tt_value")
                    groups_avail = df_rec[group_col].dropna().unique().tolist()
                    if len(groups_avail) < 2:
                        st.warning("Need at least 2 groups.")
                    else:
                        g1 = st.selectbox("Group A", groups_avail, index=0, key="tt_g1")
                        g2 = st.selectbox("Group B", groups_avail,
                                          index=min(1, len(groups_avail) - 1), key="tt_g2")
                        if st.button("Run Welch's t-test", type="primary", key="btn_tt"):
                            series_a = df_rec.loc[df_rec[group_col] == g1, value_col]
                            series_b = df_rec.loc[df_rec[group_col] == g2, value_col]
                            result = welch_t_test(series_a, series_b, str(g1), str(g2))
                            st.session_state.stats_results.append(result)
                            if st.session_state.manifest:
                                st.session_state.manifest.record_test(result)

            # --- One-way ANOVA ---
            elif analysis_type == "One-way ANOVA":
                if not cat_cols:
                    st.warning("Need at least one categorical grouping column for ANOVA.")
                else:
                    group_col = st.selectbox("Grouping column", cat_cols, key="anova_group")
                    value_col = st.selectbox("Value column", num_cols, key="anova_value")
                    if st.button("Run One-way ANOVA", type="primary", key="btn_anova"):
                        groups_dict = {
                            str(name): grp[value_col]
                            for name, grp in df_rec.groupby(group_col)
                        }
                        result = one_way_anova(groups_dict)
                        st.session_state.stats_results.append(result)
                        if st.session_state.manifest:
                            st.session_state.manifest.record_test(result)

            # --- Pearson Correlation ---
            elif analysis_type == "Pearson Correlation":
                col_x = st.selectbox("Variable X", num_cols, index=0, key="pearson_x")
                col_y = st.selectbox("Variable Y", num_cols,
                                     index=min(1, len(num_cols) - 1), key="pearson_y")
                if st.button("Run Pearson Correlation", type="primary", key="btn_pearson"):
                    result = pearson_corr(df_rec[col_x], df_rec[col_y], col_x, col_y)
                    st.session_state.stats_results.append(result)
                    if st.session_state.manifest:
                        st.session_state.manifest.record_test(result)

            # --- Spearman Correlation ---
            elif analysis_type == "Spearman Correlation":
                col_x = st.selectbox("Variable X", num_cols, index=0, key="spearman_x")
                col_y = st.selectbox("Variable Y", num_cols,
                                     index=min(1, len(num_cols) - 1), key="spearman_y")
                if st.button("Run Spearman Correlation", type="primary", key="btn_spearman"):
                    result = spearman_corr(df_rec[col_x], df_rec[col_y], col_x, col_y)
                    st.session_state.stats_results.append(result)
                    if st.session_state.manifest:
                        st.session_state.manifest.record_test(result)

            # --- Correlation Matrix ---
            elif analysis_type == "Correlation Matrix":
                method = st.radio("Method", ["pearson", "spearman"], horizontal=True, key="corrmat_method")
                sel_cols = st.multiselect(
                    "Columns", num_cols, default=num_cols[:5], key="corrmat_cols"
                )
                if sel_cols and len(sel_cols) >= 2 and st.button("Run Correlation Matrix", type="primary", key="btn_corrmat"):
                    result = correlation_matrix(df_rec, sel_cols, method)
                    st.session_state.stats_results.append(result)

            # ---- Assumption checks helper ----
            st.divider()
            with st.expander("🔎 Assumption Checks (normality + variance)", expanded=False):
                if cat_cols and num_cols:
                    ac_group = st.selectbox("Grouping column", cat_cols, key="ac_group")
                    ac_value = st.selectbox("Value column", num_cols, key="ac_value")
                    if st.button("Run Assumption Checks", key="btn_ac"):
                        checks = run_assumption_checks(df_rec, ac_group, ac_value)
                        for grp, norm in checks["group_normality"].items():
                            icon = "✅" if norm.get("passed") else ("⚠️" if norm.get("passed") is False else "—")
                            st.markdown(f"**{grp}** {icon} {norm['interpretation']}")
                        lev = checks["levene"]
                        icon = "✅" if lev.get("passed") else "⚠️"
                        st.markdown(f"**Levene** {icon} {lev['interpretation']}")

            # ---- Results display ----
            if st.session_state.stats_results:
                st.divider()
                st.markdown("### Results")
                for i, res in enumerate(reversed(st.session_state.stats_results)):
                    with st.expander(f"Result {len(st.session_state.stats_results) - i}: {res.get('test', 'Analysis')}", expanded=(i == 0)):
                        if res.get("error"):
                            st.error(res["error"])
                        elif res.get("test") == "Descriptive Statistics":
                            st.dataframe(res["table"], use_container_width=True)
                        elif res.get("test") in ("Pearson correlation", "Spearman correlation"):
                            coef_key = "r" if res["test"] == "Pearson correlation" else "rho"
                            coef_lbl = "r" if res["test"] == "Pearson correlation" else "ρ"
                            rc1, rc2, rc3 = st.columns(3)
                            rc1.metric(coef_lbl, f"{res[coef_key]:.4f}")
                            rc2.metric("p-value", f"{res['p_value']:.4f}")
                            rc3.metric("n", res["n"])
                            sig_icon = "✅ Significant" if res.get("significant") else "— Not significant"
                            st.caption(f"{sig_icon} · {res.get('magnitude', '')} effect · {res.get('label_a','')} × {res.get('label_b','')}")
                            st.info(res.get("interpretation", ""))
                        elif res.get("test") == "Welch's t-test":
                            rc1, rc2, rc3, rc4 = st.columns(4)
                            rc1.metric("t", f"{res['t']:.4f}")
                            rc2.metric("p-value", f"{res['p_value']:.4f}")
                            rc3.metric("Cohen's d", f"{res['cohens_d']:.4f}")
                            rc4.metric("Significant", "Yes" if res.get("significant") else "No")
                            st.info(res.get("interpretation", ""))
                            with st.expander("Limitations"):
                                for lim in res.get("limitations", []):
                                    st.markdown(f"- {lim}")
                        elif res.get("test") == "One-way ANOVA":
                            rc1, rc2, rc3 = st.columns(3)
                            rc1.metric("F", f"{res['F']:.4f}")
                            rc2.metric("p-value", f"{res['p_value']:.4f}")
                            rc3.metric("η²", f"{res['eta_squared']:.4f}")
                            st.info(res.get("interpretation", ""))
                            st.dataframe(
                                pd.DataFrame({"Group": list(res["group_means"].keys()),
                                              "Mean": list(res["group_means"].values()),
                                              "n": list(res["group_ns"].values())}),
                                hide_index=True, use_container_width=True,
                            )
                        elif "corr_matrix" in res:
                            cmat = res["corr_matrix"]
                            fig_hm = px.imshow(
                                cmat, text_auto=".2f",
                                color_continuous_scale="RdBu_r",
                                zmin=-1, zmax=1,
                                title=f"{res['method'].title()} Correlation Matrix (n={res['n']})",
                            )
                            fig_hm.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#E2E8F0")
                            st.plotly_chart(fig_hm, use_container_width=True)
                        else:
                            st.json(res)

                if st.button("Clear all results", key="btn_clear_results"):
                    st.session_state.stats_results = []
                    if st.session_state.manifest is not None:
                        st.session_state.manifest.statistical_tests.clear()
                    st.rerun()

    _footer()

# ---------------------------------------------------------------------------
# EVIDENCE FUSION
# ---------------------------------------------------------------------------
elif page == "evidence_fusion":
    _page_header("Step 4", "Evidence Fusion", "Search Europe PMC for peer-reviewed literature relevant to your analysis.")

    st.markdown(
        "<div class='panel'><div class='panel-title'>ℹ️ About This Search</div>"
        "Queries the live Europe PMC REST API. No citations are fabricated. "
        "Results are cached for 5 minutes to minimise repeated requests. "
        "Requires an internet connection.</div>",
        unsafe_allow_html=True,
    )

    # Pre-fill query from dataset name if available
    default_query = ""
    if _has_data():
        name = st.session_state.dataset_name.replace("_", " ").replace("-", " ").replace(".csv", "").replace(".xlsx", "")
        default_query = name

    query = st.text_input(
        "Search query",
        value=default_query,
        placeholder="e.g. enzyme kinetics temperature pH",
        key="pmc_query",
    )
    max_results = st.slider("Max results", 3, 25, 10, key="pmc_max")

    col_srch, col_clear = st.columns([1, 4])
    with col_srch:
        search_clicked = st.button("🔍 Search Europe PMC", type="primary", key="btn_pmc_search")
    with col_clear:
        if st.button("Clear results", key="btn_pmc_clear"):
            st.session_state.literature = []
            st.rerun()

    if search_clicked and query.strip():
        with st.spinner("Searching Europe PMC..."):
            results, error = search_eupmc(query.strip(), max_results)
        if error:
            st.error(f"Search failed: {error}")
        elif not results:
            st.warning("No results returned. Try a broader query.")
        else:
            st.session_state.literature = results
            st.success(f"Found {len(results)} result(s).")

    # Display results
    if st.session_state.literature:
        st.divider()
        for i, ref in enumerate(st.session_state.literature, 1):
            with st.expander(f"{i}. {ref['title'][:90]}{'...' if len(ref['title']) > 90 else ''}", expanded=(i == 1)):
                lc1, lc2 = st.columns([3, 1])
                with lc1:
                    st.markdown(f"**Authors:** {ref.get('authors', 'Unknown')}")
                    st.markdown(f"**Journal:** {ref.get('journal', '—')} · **Year:** {ref.get('year', '—')}")
                    if ref.get("doi"):
                        st.markdown(f"**DOI:** [{ref['doi']}](https://doi.org/{ref['doi']})")
                with lc2:
                    st.link_button("Open Article", ref["source_url"])

    _footer()

# ---------------------------------------------------------------------------
# REPORT
# ---------------------------------------------------------------------------
elif page == "report":
    _page_header("Step 5", "Report", "Export a reproducible research report with full provenance.")

    if not _has_data():
        _require_data_msg()
    else:
        df_rep = _get_df()

        st.markdown(
            "<div class='panel'><div class='panel-title'>📋 Report Contents</div>"
            "The report includes: dataset summary · descriptive statistics · "
            "quality diagnostics · all statistical results · literature citations · "
            "transformation audit trail · limitations · reproducibility manifest."
            "</div>",
            unsafe_allow_html=True,
        )

        # Optional extra limitations
        extra_lims_raw = st.text_area(
            "Additional limitations or notes (one per line, optional)",
            height=80,
            key="report_extra_lims",
            placeholder="e.g. Data collected from a single laboratory.\nSample size limits generalisability.",
        )
        extra_lims = [l.strip() for l in extra_lims_raw.splitlines() if l.strip()]

        # Build audit markdown
        audit_md = st.session_state.audit.to_markdown() if st.session_state.audit.entries else "_No transformations applied._"

        rc1, rc2 = st.columns(2)

        with rc1:
            if st.button("Generate HTML Report", type="primary", key="btn_html_report"):
                with st.spinner("Generating report..."):
                    html = generate_html_report(
                        dataset_name=st.session_state.dataset_name,
                        df=df_rep,
                        autopsy_results=st.session_state.autopsy_results,
                        stats_results=st.session_state.stats_results,
                        literature=st.session_state.literature,
                        audit_markdown=audit_md,
                        limitations=extra_lims,
                    )
                st.download_button(
                    "⬇ Download HTML Report",
                    data=html.encode(),
                    file_name=f"necrolab_report_{st.session_state.dataset_name}.html",
                    mime="text/html",
                    key="dl_html_report",
                )

        with rc2:
            if st.button("Generate Markdown Report", type="secondary", key="btn_md_report"):
                with st.spinner("Generating report..."):
                    md = generate_markdown_report(
                        dataset_name=st.session_state.dataset_name,
                        df=df_rep,
                        autopsy_results=st.session_state.autopsy_results,
                        stats_results=st.session_state.stats_results,
                        literature=st.session_state.literature,
                        audit_markdown=audit_md,
                        limitations=extra_lims,
                    )
                st.download_button(
                    "⬇ Download Markdown Report",
                    data=md.encode(),
                    file_name=f"necrolab_report_{st.session_state.dataset_name}.md",
                    mime="text/markdown",
                    key="dl_md_report",
                )

        # Reproducibility manifest
        st.divider()
        st.markdown("### Reproducibility Manifest")
        st.caption("Dataset hash prefix + transform history + recorded test results + software versions.")
        if st.session_state.manifest is not None:
            manifest_json = st.session_state.manifest.to_json(
                audit_entries=[e.__dict__ if hasattr(e, "__dict__") else e
                                for e in st.session_state.audit.entries]
            )
            st.code(manifest_json, language="json")
            st.download_button(
                "⬇ Download Manifest (JSON)",
                data=manifest_json.encode(),
                file_name=f"necrolab_manifest_{st.session_state.dataset_name}.json",
                mime="application/json",
                key="dl_manifest",
            )
        else:
            st.info("Load a dataset to generate a manifest.")

        # Stats summary
        if st.session_state.stats_results:
            st.divider()
            st.markdown(f"**{len(st.session_state.stats_results)} statistical test(s)** will be included in the report.")
        if st.session_state.literature:
            st.caption(f"{len(st.session_state.literature)} literature citation(s) will be included.")

    _footer()