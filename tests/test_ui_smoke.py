"""Headless Qt smoke tests verifying all Material Design 3 Phase 1 widgets build & switch states."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtWidgets import QApplication
import pytest

from actionsnap.models.settings import AppSettings
from actionsnap.models.snap import ChecklistItem, RiskItem, SnapAnalysis, SnapRecord
from actionsnap.services.capture_service import VirtualCapture
from actionsnap.ui.floating_widget import FloatingPillWidget
from actionsnap.ui.result_panel import ResultPanel
from actionsnap.ui.settings_dialog import SettingsDialog
from actionsnap.ui.snip_overlay import SnipOverlay
from actionsnap.ui.theme import DARK_PALETTE, LIGHT_PALETTE, build_qss


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def test_m3_qss_builds_for_light_and_dark() -> None:
    light_qss = build_qss(LIGHT_PALETTE)
    dark_qss = build_qss(DARK_PALETTE)
    assert "#3761B2" in light_qss
    assert "#B1C6FF" in dark_qss
    assert "FloatingPill" in light_qss
    assert "M3ChecklistBox" in dark_qss


def test_floating_pill_and_result_panel_states(qapp: QApplication) -> None:
    qapp.setStyleSheet(build_qss(LIGHT_PALETTE))
    pill = FloatingPillWidget()
    assert pill.width() > 0

    panel = ResultPanel(LIGHT_PALETTE)
    panel.show_empty()
    assert panel._stack.currentIndex() == panel.PAGE_EMPTY

    panel.show_loading("Spanish", "Region Snip")
    assert panel._stack.currentIndex() == panel.PAGE_LOADING
    assert not panel._loading_bar.isHidden()

    record = SnapRecord(
        provider="gemini",
        source_label="Region Snip",
        analysis=SnapAnalysis(
            readable=True,
            category="rental_legal",
            title="10-Day Lease Cure Notice",
            language="Spanish",
            what_it_says=["Your landlord says a lease rule was missed."],
            what_to_watch_out_for=[
                RiskItem(
                    title="10-Day Deadline",
                    detail="Fix the issue before this date to avoid eviction.",
                    severity="high",
                    kind="deadline",
                    extracted_value="Dec 10, 2026",
                )
            ],
            what_to_do_next=[
                ChecklistItem(step="Reply in writing today.", is_urgent=True),
                ChecklistItem(step="Keep a photo copy of the notice.", is_urgent=False),
            ],
        ),
    )
    panel.show_record(record)
    assert panel._stack.currentIndex() == panel.PAGE_RESULT
    assert len(panel._checkboxes) == 2

    # Optimistic checklist toggle
    panel._checkboxes[0].setChecked(True)
    assert 0 in record.checked_steps

    # Error state
    panel.show_error("missing_api_key", "Add API key", can_retry=False)
    assert panel._stack.currentIndex() == panel.PAGE_ERROR

    # Unreadable state
    unreadable_record = SnapRecord(
        provider="gemini",
        analysis=SnapAnalysis(
            readable=False,
            unreadable_reason="Too dark to read.",
        ),
    )
    panel.show_record(unreadable_record)
    assert panel._stack.currentIndex() == panel.PAGE_UNREADABLE

    pill.close()
    panel.close()


def test_settings_dialog_and_snip_overlay_construct(qapp: QApplication) -> None:
    dialog = SettingsDialog(
        settings=AppSettings(
            active_provider="colab",
            colab_base_url="https://demo.trycloudflare.com",
            default_language="Hindi",
            theme_mode="dark",
        ),
        current_api_key="",
        current_colab_token="as_demo",
        is_dark=True,
    )
    assert dialog._lang_picker.current_language() == "Hindi"
    assert dialog._selected_provider() == "colab"
    assert dialog._colab_url_input.text() == "https://demo.trycloudflare.com"
    assert dialog._selected_studio_model() == "gemini-2.5-flash-lite"
    dialog.close()

    cap = VirtualCapture(
        image=Image.new("RGB", (640, 480), (40, 60, 100)),
        left=0,
        top=0,
        width=640,
        height=480,
    )
    overlay = SnipOverlay(cap, accent_hex="#5A85D7")
    assert overlay.width() > 0
    overlay.close()
