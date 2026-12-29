"""ActionSnap desktop application entrypoint (Phase 1 — Core Vertical Slice)."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog

from actionsnap.core.controller import SnapController
from actionsnap.models.settings import AppSettings
from actionsnap.models.snap import SnapRecord
from actionsnap.services.capture_service import VirtualCapture
from actionsnap.ui.floating_widget import FloatingPillWidget
from actionsnap.ui.result_panel import ResultPanel
from actionsnap.ui.settings_dialog import SettingsDialog
from actionsnap.ui.snip_overlay import SnipOverlay
from actionsnap.ui.theme import M3Palette, build_qss, resolve_palette
from actionsnap.ui.widgets import load_brand_icon

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class ActionSnapApp:
    """Wires QApplication, Material Design 3 theme, controller, and Phase 1 windows."""

    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.controller = SnapController()
        self.palette: M3Palette = resolve_palette(self.controller.settings.theme_mode)
        self._active_overlay: SnipOverlay | None = None

        self.app.setApplicationName("ActionSnap")
        self.app.setOrganizationName("ActionSnap")
        self.app.setWindowIcon(load_brand_icon())
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setStyleSheet(build_qss(self.palette))

        self.pill = FloatingPillWidget()
        self.panel = ResultPanel(self.palette)
        self.panel.sync_languages(
            recent=self.controller.settings.recent_languages,
            current=self.controller.settings.default_language,
        )

        self._wire_signals()

    def _wire_signals(self) -> None:
        # Pill actions
        self.pill.snip_requested.connect(self.controller.start_region_snip)
        self.pill.upload_requested.connect(self._open_file_dialog)
        self.pill.paste_requested.connect(self._handle_paste)
        self.pill.toggle_panel_requested.connect(self._toggle_panel)
        self.pill.settings_requested.connect(self._open_settings)
        self.pill.file_dropped.connect(self.controller.analyze_file)
        self.pill.position_changed.connect(self.controller.save_pill_position)

        # Panel actions
        self.panel.snip_requested.connect(self.controller.start_region_snip)
        self.panel.upload_requested.connect(self._open_file_dialog)
        self.panel.paste_requested.connect(self._handle_paste)
        self.panel.reanalyze_requested.connect(
            lambda lang: self.controller.reanalyze(language=lang)
        )
        self.panel.cancel_requested.connect(self.controller.cancel_active_analysis)
        self.panel.open_settings_requested.connect(self._open_settings)
        self.panel.step_toggled.connect(self.controller.toggle_step_checked)

        # Controller events
        self.controller.snip_requested.connect(self._show_snip_overlay)
        self.controller.analysis_started.connect(self._on_analysis_started)
        self.controller.analysis_succeeded.connect(self._on_analysis_succeeded)
        self.controller.analysis_failed.connect(self._on_analysis_failed)
        self.controller.analysis_cancelled.connect(self._on_analysis_cancelled)
        self.controller.status_message.connect(self._on_status_message)
        self.controller.settings_changed.connect(self._on_settings_changed)

    def start(self) -> None:
        self.pill.restore_position(
            self.controller.settings.pill_pos_x,
            self.controller.settings.pill_pos_y,
        )
        self.pill.show()
        self.panel.show_empty()

        # First-run friendly prompt if backend is not configured yet
        if not self.controller.is_provider_configured():
            self.panel.position_near(self.pill.geometry())
            self.panel.show()
            if self.controller.settings.active_provider == "gemini":
                self.panel.show_toast("Tip: Open Settings (⚙) to add your Gemini API key.")
            else:
                self.panel.show_toast(
                    "Tip: Run colab/actionsnap_gemma4_colab.ipynb & paste the URL in Settings (⚙).",
                    duration_ms=5000,
                )

    def _toggle_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.hide()
        else:
            self.panel.position_near(self.pill.geometry())
            self.panel.show()
            self.panel.raise_()
            self.panel.activateWindow()

    def _show_panel(self) -> None:
        if not self.panel.isVisible():
            self.panel.position_near(self.pill.geometry())
            self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()

    def _show_snip_overlay(self, capture: object) -> None:
        if not isinstance(capture, VirtualCapture):
            return
        if self._active_overlay is not None:
            self._active_overlay.deleteLater()
            self._active_overlay = None

        overlay = SnipOverlay(capture, accent_hex=self.palette.primary)
        overlay.region_captured.connect(
            lambda img: self.controller.analyze_pil_image(img, source_label="Region Snip")
        )
        overlay.cancelled.connect(self._clear_overlay)
        overlay.destroyed.connect(self._clear_overlay)
        self._active_overlay = overlay
        overlay.show()
        overlay.raise_()
        overlay.activateWindow()

    def _clear_overlay(self) -> None:
        self._active_overlay = None

    def _open_file_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self.panel,
            "Choose an image to analyze",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if path:
            self.controller.analyze_file(path)

    def _handle_paste(self) -> None:
        self.controller.analyze_clipboard()

    def _open_settings(self) -> None:
        dialog = SettingsDialog(
            settings=self.controller.settings,
            current_api_key=self.controller.current_api_key(),
            current_colab_token=self.controller.current_colab_token(),
            is_dark=self.palette.is_dark,
            parent=self.panel if self.panel.isVisible() else None,
        )
        dialog.settings_saved.connect(self.controller.save_settings)
        dialog.exec()

    def _on_analysis_started(self, language: str, source_label: str) -> None:
        self.panel.show_loading(language, source_label)
        self._show_panel()

    def _on_analysis_succeeded(self, record: object) -> None:
        if isinstance(record, SnapRecord):
            self.panel.sync_languages(
                recent=self.controller.settings.recent_languages,
                current=record.analysis.language,
            )
            self.panel.show_record(record)
            self._show_panel()

    def _on_analysis_failed(self, error_code: str, message: str) -> None:
        self.panel.show_error(
            error_code,
            message,
            can_retry=self.controller.has_active_image,
        )
        self._show_panel()

    def _on_analysis_cancelled(self) -> None:
        self.panel.show_empty()
        self.panel.show_toast("Analysis cancelled.")

    def _on_status_message(self, message: str, level: str) -> None:
        self._show_panel()
        self.panel.show_toast(message, duration_ms=4200 if level == "error" else 3000)

    def _on_settings_changed(self, settings: object) -> None:
        if not isinstance(settings, AppSettings):
            return
        self.palette = resolve_palette(settings.theme_mode)
        self.app.setStyleSheet(build_qss(self.palette))
        self.panel.set_palette(self.palette)
        self.panel.sync_languages(
            recent=settings.recent_languages,
            current=settings.default_language,
        )
        self.panel.show_toast("Settings saved securely.")


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    actionsnap_app = ActionSnapApp(app)
    actionsnap_app.start()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
