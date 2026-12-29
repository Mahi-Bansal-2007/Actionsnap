"""Material Design 3 Settings Dialog with keyring API key management and validation."""

from __future__ import annotations

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from actionsnap.core.win32_utils import set_window_dark_titlebar
from actionsnap.core.workers import HealthCheckWorker
from actionsnap.models.settings import (
    DEFAULT_GEMINI_MODELS,
    AppSettings,
    ThemeMode,
)
from actionsnap.ui.widgets import M3LanguagePicker, load_brand_icon


class SettingsDialog(QDialog):
    """Configure Gemini API key (Windows Credential Manager), model, language, and M3 theme."""

    settings_saved = Signal(object, object)  # AppSettings, new_api_key (str | None)

    def __init__(
        self,
        settings: AppSettings,
        current_api_key: str,
        *,
        is_dark: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("SettingsDialogRoot")
        self.setWindowTitle("ActionSnap Settings")
        self.setWindowIcon(load_brand_icon())
        self.setModal(True)
        self.setMinimumWidth(460)
        self._is_dark = is_dark
        self._base_settings = settings.model_copy(deep=True)
        self._initial_key = current_api_key
        self._dirty = False
        self._saving = False
        self._pool = QThreadPool.globalInstance()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(14)

        header = QLabel("Settings")
        header.setObjectName("TitleLarge")
        layout.addWidget(header)

        # ── Card 1: Gemma 4 / Gemini API Configuration ──────────────────
        api_card = QFrame()
        api_card.setObjectName("M3CardPrimary")
        api_layout = QVBoxLayout(api_card)
        api_layout.setContentsMargins(16, 14, 16, 14)
        api_layout.setSpacing(10)

        sec1 = QLabel("GOOGLE GEMINI API (GEMMA 4)")
        sec1.setObjectName("SectionTitle")
        api_layout.addWidget(sec1)

        key_lbl = QLabel("API Key (stored securely in Windows Credential Manager)")
        key_lbl.setObjectName("FieldLabel")
        api_layout.addWidget(key_lbl)

        key_row = QHBoxLayout()
        key_row.setSpacing(6)
        self._key_input = QLineEdit()
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.setPlaceholderText("Paste your Gemini API key (AIza…)")
        self._key_input.setText(current_api_key)
        self._key_input.textChanged.connect(self._mark_dirty)
        self._key_input.editingFinished.connect(self._validate_key_on_blur)
        key_row.addWidget(self._key_input, stretch=1)

        self._reveal_btn = QPushButton("Show")
        self._reveal_btn.setObjectName("M3OutlinedBtn")
        self._reveal_btn.setCheckable(True)
        self._reveal_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reveal_btn.toggled.connect(self._on_reveal_toggled)
        key_row.addWidget(self._reveal_btn)
        api_layout.addLayout(key_row)

        self._key_error = QLabel("")
        self._key_error.setObjectName("FieldError")
        self._key_error.hide()
        api_layout.addWidget(self._key_error)

        model_lbl = QLabel("Gemma 4 Model")
        model_lbl.setObjectName("FieldLabel")
        api_layout.addWidget(model_lbl)

        self._model_combo = QComboBox()
        self._model_combo.setEditable(True)
        for model_id in DEFAULT_GEMINI_MODELS:
            self._model_combo.addItem(model_id)
        if settings.gemini_model not in DEFAULT_GEMINI_MODELS:
            self._model_combo.addItem(settings.gemini_model)
        self._model_combo.setCurrentText(settings.gemini_model)
        self._model_combo.currentTextChanged.connect(self._mark_dirty)
        api_layout.addWidget(self._model_combo)

        test_row = QHBoxLayout()
        test_row.setSpacing(10)
        self._test_btn = QPushButton("Test Connection")
        self._test_btn.setObjectName("M3TonalBtn")
        self._test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._test_btn.clicked.connect(self._on_test_connection)
        test_row.addWidget(self._test_btn)

        self._test_status = QLabel("")
        self._test_status.setObjectName("BodyMuted")
        self._test_status.setWordWrap(True)
        test_row.addWidget(self._test_status, stretch=1)
        api_layout.addLayout(test_row)

        layout.addWidget(api_card)

        # ── Card 2: Language & Material 3 Appearance ────────────────────
        pref_card = QFrame()
        pref_card.setObjectName("M3Card")
        pref_layout = QVBoxLayout(pref_card)
        pref_layout.setContentsMargins(16, 14, 16, 14)
        pref_layout.setSpacing(10)

        sec2 = QLabel("LANGUAGE & APPEARANCE")
        sec2.setObjectName("SectionTitle")
        pref_layout.addWidget(sec2)

        lang_lbl = QLabel("Default Output Language")
        lang_lbl.setObjectName("FieldLabel")
        pref_layout.addWidget(lang_lbl)

        self._lang_picker = M3LanguagePicker()
        self._lang_picker.populate(
            recent=settings.recent_languages,
            current=settings.default_language,
        )
        self._lang_picker.language_selected.connect(lambda _lang: self._mark_dirty())
        pref_layout.addWidget(self._lang_picker)

        theme_lbl = QLabel("Material 3 Theme")
        theme_lbl.setObjectName("FieldLabel")
        pref_layout.addWidget(theme_lbl)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(8)
        self._theme_group = QButtonGroup(self)
        self._theme_buttons: dict[ThemeMode, QPushButton] = {}
        for mode, label in (("system", "System"), ("light", "Light"), ("dark", "Dark")):
            btn = QPushButton(label)
            btn.setObjectName("M3SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if settings.theme_mode == mode:
                btn.setChecked(True)
            btn.clicked.connect(self._mark_dirty)
            self._theme_group.addButton(btn)
            self._theme_buttons[mode] = btn
            theme_row.addWidget(btn)
        theme_row.addStretch()
        pref_layout.addLayout(theme_row)

        layout.addWidget(pref_card)

        # ── Footer Buttons ──────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setObjectName("M3TextBtn")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self._cancel_btn)

        self._save_btn = QPushButton("Save Settings")
        self._save_btn.setObjectName("M3FilledBtn")
        self._save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)

        layout.addLayout(btn_row)

    def showEvent(self, event: object) -> None:  # noqa: N802
        super().showEvent(event)
        set_window_dark_titlebar(int(self.winId()), self._is_dark)

    def _mark_dirty(self) -> None:
        self._dirty = True

    def _on_reveal_toggled(self, checked: bool) -> None:
        self._key_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        self._reveal_btn.setText("Hide" if checked else "Show")

    def _validate_key_on_blur(self) -> bool:
        key = self._key_input.text().strip()
        if key and len(key) < 12:
            self._key_input.setProperty("error", True)
            self._repolish(self._key_input)
            self._key_error.setText("That API key looks too short. Double-check it before saving.")
            self._key_error.show()
            return False
        self._key_input.setProperty("error", False)
        self._repolish(self._key_input)
        self._key_error.hide()
        return True

    def _selected_theme_mode(self) -> ThemeMode:
        for mode, btn in self._theme_buttons.items():
            if btn.isChecked():
                return mode
        return "system"

    def _on_test_connection(self) -> None:
        api_key = self._key_input.text().strip()
        model = self._model_combo.currentText().strip() or DEFAULT_GEMINI_MODELS[0]
        if not api_key:
            self._test_status.setText("Enter an API key first.")
            return
        self._test_btn.setEnabled(False)
        self._test_btn.setText("Testing…")
        self._test_status.setText(f"Pinging {model}…")

        worker = HealthCheckWorker(api_key=api_key, model=model)
        worker.signals.finished.connect(self._on_health_check_done)
        self._pool.start(worker)

    def _on_health_check_done(self, ok: bool, message: str) -> None:
        self._test_btn.setEnabled(True)
        self._test_btn.setText("Test Connection")
        prefix = "✓ " if ok else "✕ "
        self._test_status.setText(f"{prefix}{message}")

    def _on_save(self) -> None:
        if self._saving:
            return
        if not self._validate_key_on_blur():
            return
        self._saving = True
        self._save_btn.setEnabled(False)
        self._save_btn.setText("Saving…")

        updated = self._base_settings.model_copy(deep=True)
        updated.gemini_model = self._model_combo.currentText().strip() or DEFAULT_GEMINI_MODELS[0]
        updated.default_language = self._lang_picker.current_language()
        updated.record_recent_language(updated.default_language)
        updated.theme_mode = self._selected_theme_mode()

        new_key = self._key_input.text().strip()
        key_arg: str | None = new_key if new_key != self._initial_key else None

        self._dirty = False
        self.settings_saved.emit(updated, key_arg)
        self.accept()

    def reject(self) -> None:
        if self._dirty:
            reply = QMessageBox.question(
                self,
                "Discard changes?",
                "You have unsaved settings changes. Close without saving?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if reply != QMessageBox.StandardButton.Discard:
                return
        super().reject()

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
