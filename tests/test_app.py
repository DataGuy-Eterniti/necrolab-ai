"""
Streamlit AppTest integration tests for NecroLab AI.

Navigation uses session_state.page (not radio on home page).
Workspace pages use sidebar_page radio with plain labels.
"""

from __future__ import annotations
from pathlib import Path

_APP_PATH = str(Path(__file__).parent.parent / "app.py")


def _make_at():
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(_APP_PATH, default_timeout=30)


def _go_to_workspace(at, page_key: str = "data_resurrection"):
    """Set session state page to a workspace page (bypasses home)."""
    if at.session_state["page"] == "home":
        at.button(key="home_launch").click().run()
    labels = {"data_resurrection": "Data Resurrection", "data_autopsy": "Data Autopsy",
              "reconstruction": "Reconstruction", "evidence_fusion": "Evidence Fusion", "report": "Report"}
    at.radio(key="sidebar_page").set_value(labels[page_key]).run()
    assert at.session_state["page"] == page_key
    assert not at.exception
    return at


def _navigate_sidebar(at, partial_label: str):
    """Set sidebar radio to option containing partial_label."""
    if at.radio:
        radio = at.radio[0]
        matching = [opt for opt in radio.options if partial_label in str(opt)]
        if matching:
            radio.set_value(matching[0])
            at.run()
    return at


def _load_demo(at=None):
    """Navigate to resurrection page and click Load Demo Dataset."""
    if at is None:
        at = _make_at()
        at.run()
    _go_to_workspace(at, "data_resurrection")
    demo_btns = [b for b in at.button if "Load Demo" in str(b.label)]
    if demo_btns:
        demo_btns[0].click()
        at.run()
    return at


class TestHomepageRendering:
    def test_app_runs_without_error(self):
        at = _make_at()
        at.run()
        assert not at.exception

    def test_home_page_has_necrolab_title(self):
        at = _make_at()
        at.run()
        all_md = " ".join(m.value for m in at.markdown)
        assert "NecroLab" in all_md

    def test_home_page_has_no_data_state_initially(self):
        at = _make_at()
        at.run()
        assert not at.exception
        assert at.session_state.get("df_working") is None

    def test_home_page_sidebar_hidden(self):
        """Sidebar should be suppressed on the home page."""
        at = _make_at()
        at.run()
        # On home page, radio is not rendered (sidebar hidden)
        assert len(at.radio) == 0

    def test_home_page_has_launch_and_demo_buttons(self):
        at = _make_at()
        at.run()
        labels = [b.label for b in at.button]
        assert any("Launch" in l for l in labels)
        assert any("Demo" in l for l in labels)

    def test_home_page_has_download_buttons(self):
        at = _make_at()
        at.run()
        # Home page has at least CSV and XLSX download buttons
        dl = at.get("download_button")
        labels = {b.proto.label for b in dl}
        assert {"Download CSV", "Download XLSX", "Download Demo CSV", "Download Demo XLSX"} <= labels


class TestDemoLoading:
    def test_load_demo_button_exists(self):
        at = _make_at()
        at.run()
        _go_to_workspace(at)
        demo_btns = [b for b in at.button if "Load Demo" in str(b.label)]
        assert len(demo_btns) >= 1

    def test_demo_loads_dataset_into_session(self):
        at = _load_demo()
        assert not at.exception
        df = at.session_state.get("df_working")
        assert df is not None
        assert len(df) > 0

    def test_demo_sets_dataset_name(self):
        at = _load_demo()
        assert "demo_enzyme_kinetics" in str(at.session_state.get("dataset_name", ""))

    def test_demo_sets_dataset_hash(self):
        at = _load_demo()
        h = at.session_state.get("dataset_hash")
        assert h is not None
        assert len(h) == 16


class TestNavigation:
    def test_workspace_sidebar_present(self):
        at = _make_at()
        at.run()
        _go_to_workspace(at)
        assert len(at.radio) == 1

    def test_navigate_to_resurrection(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "data_resurrection")
        assert not at.exception

    def test_navigate_to_autopsy(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "data_autopsy")
        assert not at.exception

    def test_navigate_to_reconstruction(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "reconstruction")
        assert not at.exception

    def test_navigate_to_evidence(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "evidence_fusion")
        assert not at.exception

    def test_navigate_to_report(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "report")
        assert not at.exception

    def test_no_data_pages_show_guidance(self):
        at = _make_at(); at.run()
        _go_to_workspace(at, "data_autopsy")
        assert not at.exception
        assert any("Upload a dataset" in str(i.value) for i in at.info)

    def test_back_to_home_button_present(self):
        at = _make_at(); at.run()
        _go_to_workspace(at)
        btns = [b.label for b in at.button]
        assert any("Home" in l for l in btns)


class TestDataWorkflow:
    def test_autopsy_page_with_data(self):
        at = _load_demo()
        _go_to_workspace(at, "data_autopsy")
        assert not at.exception

    def test_reconstruction_page_with_data(self):
        at = _load_demo()
        _go_to_workspace(at, "reconstruction")
        assert not at.exception

    def test_report_page_with_data(self):
        at = _load_demo()
        _go_to_workspace(at, "report")
        assert not at.exception

    def test_session_state_persists_across_navigation(self):
        at = _load_demo()
        df_original = at.session_state.get("df_working")
        # Navigate away and back
        _go_to_workspace(at, "evidence_fusion")
        _go_to_workspace(at, "data_resurrection")
        df_after = at.session_state.get("df_working")
        assert df_after is not None
        assert len(df_after) == len(df_original)

    def test_hash_guard_prevents_reset(self):
        """Loading the same dataset twice should not reset transforms."""
        at = _load_demo()
        original_hash = at.session_state.get("dataset_hash")
        # Simulate a second load with the same data
        from src.resurrection import load_demo_dataset
        df2, _ = load_demo_dataset()
        at.session_state["df_working"] = df2
        at.run()
        assert at.session_state.get("dataset_hash") == original_hash