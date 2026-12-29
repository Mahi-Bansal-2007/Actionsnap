"""Material Design 3 Settings Dialog supporting Google Colab (Gemma 4) and Gemini API."""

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
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from actionsnap.core.win32_utils import set_window_dark_titlebar
from actionsnap.core.workers import HealthCheckWorker, ModelListWorker
from actionsnap.models.settings import (
    DEFAULT_COLAB_MODEL,
    DEFAULT_COLAB_MODELS,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GEMINI_MODELS,
    GEMINI_MODEL_OPTIONS,
    AppSettings,
    ProviderKind,
    ThemeMode,
)
from actionsnap.ui.widgets import M3LanguagePicker, load_brand_icon


class SettingsDialog(QDialog):
    """Configure Google Colab Gemma 4 URL/token, optional Gemini API key, language, and M3 theme."""

    # AppSettings, new_api_key (str | None), new_colab_token (str | None)
    settings_saved = Signal(object, object, object)

    def __init__(
        self,
        settings: AppSettings,
        current_api_key: str,
        current_colab_token: str = "",
        *,
        is_dark: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("SettingsDialogRoot")
        self.setWindowTitle("ActionSnap Settings")
        self.setWindowIcon(load_brand_icon())
        self.setModal(True)
        self.setMinimumWidth(480)
        self._is_dark = is_dark
        self._base_settings = settings.model_copy(deep=True)
        self._initial_key = current_api_key
        self._initial_colab_token = current_colab_token
        self._dirty = False
        self._saving = False
        self._pool = QThreadPool.globalInstance()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(14)

        header = QLabel("Settings")
        header.setObjectName("TitleLarge")
        layout.addWidget(header)

        # ── Card 1: Gemma 4 Backend (Google Colab default | Gemini API) ──
        backend_card = QFrame()
        backend_card.setObjectName("M3CardPrimary")
        backend_layout = QVBoxLayout(backend_card)
        backend_layout.setContentsMargins(16, 14, 16, 14)
        backend_layout.setSpacing(10)

        sec1 = QLabel("AI BACKEND & MODEL")
        sec1.setObjectName("SectionTitle")
        backend_layout.addWidget(sec1)

        provider_row = QHBoxLayout()
        provider_row.setSpacing(8)
        self._provider_group = QButtonGroup(self)
        self._provider_buttons: dict[ProviderKind, QPushButton] = {}
        for kind, label in (
            ("colab", "Google Colab (Free GPU)"),
            ("gemini", "Google AI Studio (API)"),
        ):
            btn = QPushButton(label)
            btn.setObjectName("M3SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if settings.active_provider == kind or (
                settings.active_provider not in ("colab", "gemini") and kind == "colab"
            ):
                btn.setChecked(True)
            btn.clicked.connect(self._on_provider_switched)
            self._provider_group.addButton(btn)
            self._provider_buttons[kind] = btn
            provider_row.addWidget(btn)
        provider_row.addStretch()
        backend_layout.addLayout(provider_row)

        self._provider_stack = QStackedWidget()

        # ── Page 0: Google Colab Backend ────────────────────────────────
        colab_page = QWidget()
        colab_layout = QVBoxLayout(colab_page)
        colab_layout.setContentsMargins(0, 4, 0, 0)
        colab_layout.setSpacing(8)

        colab_hint = QLabel(
            "Run colab/actionsnap_gemma4_colab.ipynb in Google Colab, then paste the "
            "public tunnel URL and access token printed in Step 5."
        )
        colab_hint.setObjectName("BodyMuted")
        colab_hint.setWordWrap(True)
        colab_layout.addWidget(colab_hint)

        url_lbl = QLabel("Colab Server URL")
        url_lbl.setObjectName("FieldLabel")
        colab_layout.addWidget(url_lbl)

        self._colab_url_input = QLineEdit()
        self._colab_url_input.setPlaceholderText("https://xxxx-xxxx.trycloudflare.com")
        self._colab_url_input.setText(settings.colab_base_url)
        self._colab_url_input.textChanged.connect(self._mark_dirty)
        self._colab_url_input.editingFinished.connect(self._validate_colab_url_on_blur)
        colab_layout.addWidget(self._colab_url_input)

        self._colab_url_error = QLabel("")
        self._colab_url_error.setObjectName("FieldError")
        self._colab_url_error.hide()
        colab_layout.addWidget(self._colab_url_error)

        token_lbl = QLabel("Access Token (optional, stored in Windows Credential Manager)")
        token_lbl.setObjectName("FieldLabel")
        colab_layout.addWidget(token_lbl)

        token_row = QHBoxLayout()
        token_row.setSpacing(6)
        self._colab_token_input = QLineEdit()
        self._colab_token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._colab_token_input.setPlaceholderText("as_… (leave blank if auth is disabled)")
        self._colab_token_input.setText(current_colab_token)
        self._colab_token_input.textChanged.connect(self._mark_dirty)
        token_row.addWidget(self._colab_token_input, stretch=1)

        self._reveal_token_btn = QPushButton("Show")
        self._reveal_token_btn.setObjectName("M3OutlinedBtn")
        self._reveal_token_btn.setCheckable(True)
        self._reveal_token_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reveal_token_btn.toggled.connect(self._on_reveal_token_toggled)
        token_row.addWidget(self._reveal_token_btn)
        colab_layout.addLayout(token_row)

        colab_model_lbl = QLabel("Gemma 4 Model (Ollama tag in Colab)")
        colab_model_lbl.setObjectName("FieldLabel")
        colab_layout.addWidget(colab_model_lbl)

        self._colab_model_combo = QComboBox()
        self._colab_model_combo.setEditable(True)
        for model_id in DEFAULT_COLAB_MODELS:
            self._colab_model_combo.addItem(model_id)
        if settings.colab_model not in DEFAULT_COLAB_MODELS:
            self._colab_model_combo.addItem(settings.colab_model)
        self._colab_model_combo.setCurrentText(settings.colab_model)
        self._colab_model_combo.currentTextChanged.connect(self._mark_dirty)
        colab_layout.addWidget(self._colab_model_combo)

        self._provider_stack.addWidget(colab_page)

        # ── Page 1: Google AI Studio (Paid / Free API) ──────────────────
        gemini_page = QWidget()
        gemini_layout = QVBoxLayout(gemini_page)
        gemini_layout.setContentsMargins(0, 4, 0, 0)
        gemini_layout.setSpacing(8)

        studio_hint = QLabel(
            "Use your Google AI Studio API key (paid or free tier) to access Gemini & Gemma "
            "models. Defaults to gemini-2.5-flash-lite (lowest cost)."
        )
        studio_hint.setObjectName("BodyMuted")
        studio_hint.setWordWrap(True)
        gemini_layout.addWidget(studio_hint)

        key_lbl = QLabel("Google AI Studio API Key (stored in Windows Credential Manager)")
        key_lbl.setObjectName("FieldLabel")
        gemini_layout.addWidget(key_lbl)

        key_row = QHBoxLayout()
        key_row.setSpacing(6)
        self._key_input = QLineEdit()
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.setPlaceholderText("Paste your AI Studio (AIza…) or Vertex AI (AQ.…) API key")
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
        gemini_layout.addLayout(key_row)

        self._key_error = QLabel("")
        self._key_error.setObjectName("FieldError")
        self._key_error.hide()
        gemini_layout.addWidget(self._key_error)

        model_lbl = QLabel("Model (defaults to cheapest: gemini-2.5-flash-lite)")
        model_lbl.setObjectName("FieldLabel")
        gemini_layout.addWidget(model_lbl)

        model_row = QHBoxLayout()
        model_row.setSpacing(6)
        self._model_combo = QComboBox()
        self._model_combo.setEditable(True)
        self._populate_studio_models(settings.gemini_model)
        self._model_combo.currentTextChanged.connect(self._mark_dirty)
        model_row.addWidget(self._model_combo, stretch=1)

        self._load_models_btn = QPushButton("Load Models")
        self._load_models_btn.setObjectName("M3OutlinedBtn")
        self._load_models_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._load_models_btn.setToolTip("Fetch all models available on your Google AI Studio API key")
        self._load_models_btn.clicked.connect(self._on_load_studio_models)
        model_row.addWidget(self._load_models_btn)
        gemini_layout.addLayout(model_row)

        gemini_layout.addStretch()
        self._provider_stack.addWidget(gemini_page)

        self._provider_stack.setCurrentIndex(
            1 if settings.active_provider == "gemini" else 0
        )
        backend_layout.addWidget(self._provider_stack)

        # Shared async Test Connection row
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
        backend_layout.addLayout(test_row)

        layout.addWidget(backend_card)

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

    def _selected_provider(self) -> ProviderKind:
        if self._provider_buttons["gemini"].isChecked():
            return "gemini"
        return "colab"

    def _on_provider_switched(self) -> None:
        self._mark_dirty()
        self._test_status.setText("")
        self._provider_stack.setCurrentIndex(
            1 if self._selected_provider() == "gemini" else 0
        )

    def _on_reveal_toggled(self, checked: bool) -> None:
        self._key_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        self._reveal_btn.setText("Hide" if checked else "Show")

    def _on_reveal_token_toggled(self, checked: bool) -> None:
        self._colab_token_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        self._reveal_token_btn.setText("Hide" if checked else "Show")

    def _validate_colab_url_on_blur(self) -> bool:
        url = self._colab_url_input.text().strip()
        if url and not (url.startswith("http://") or url.startswith("https://")):
            self._colab_url_input.setProperty("error", True)
            self._repolish(self._colab_url_input)
            self._colab_url_error.setText(
                "URL must start with https:// (for example https://xxxx.trycloudflare.com)."
            )
            self._colab_url_error.show()
            return False
        self._colab_url_input.setProperty("error", False)
        self._repolish(self._colab_url_input)
        self._colab_url_error.hide()
        return True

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

    def _populate_studio_models(
        self, selected_model: str, extra_models: list[str] | None = None
    ) -> None:
        self._model_combo.blockSignals(True)
        try:
            self._model_combo.clear()
            seen: set[str] = set()
            for model_id, label in GEMINI_MODEL_OPTIONS:
                self._model_combo.addItem(label, userData=model_id)
                seen.add(model_id)
            for model_id in extra_models or []:
                if model_id not in seen:
                    self._model_combo.addItem(model_id, userData=model_id)
                    seen.add(model_id)
            target = (selected_model or DEFAULT_GEMINI_MODEL).strip()
            if target not in seen:
                self._model_combo.addItem(target, userData=target)
            for idx in range(self._model_combo.count()):
                if self._model_combo.itemData(idx) == target:
                    self._model_combo.setCurrentIndex(idx)
                    break
            if self._model_combo.lineEdit() is not None:
                self._model_combo.lineEdit().setCursorPosition(0)
        finally:
            self._model_combo.blockSignals(False)

    def _selected_studio_model(self) -> str:
        text = self._model_combo.currentText().strip()
        if " — " in text:
            return text.split(" — ", 1)[0].strip() or DEFAULT_GEMINI_MODEL
        return text or DEFAULT_GEMINI_MODEL

    def _on_load_studio_models(self) -> None:
        api_key = self._key_input.text().strip()
        if not api_key:
            self._test_status.setText("Enter your Google AI Studio API key first.")
            return
        self._load_models_btn.setEnabled(False)
        self._load_models_btn.setText("Loading…")
        self._test_status.setText("Fetching available models from Google AI Studio…")
        worker = ModelListWorker(api_key=api_key)
        worker.signals.finished.connect(self._on_models_loaded)
        self._pool.start(worker)

    def _on_models_loaded(self, ok: bool, models: object, message: str) -> None:
        self._load_models_btn.setEnabled(True)
        self._load_models_btn.setText("Load Models")
        if ok and isinstance(models, list):
            current = self._selected_studio_model()
            self._populate_studio_models(current, extra_models=models)
            self._test_status.setText(f"✓ {message}")
        else:
            self._test_status.setText(f"✕ {message}")

    def _on_test_connection(self) -> None:
        provider = self._selected_provider()
        if provider == "colab":
            if not self._validate_colab_url_on_blur():
                return
            url = self._colab_url_input.text().strip()
            if not url:
                self._test_status.setText("Paste your Google Colab Server URL first.")
                return
            model = self._colab_model_combo.currentText().strip() or DEFAULT_COLAB_MODEL
            token = self._colab_token_input.text().strip()
            self._test_btn.setEnabled(False)
            self._test_btn.setText("Testing…")
            self._test_status.setText("Checking Colab /health endpoint…")
            worker = HealthCheckWorker(
                provider_kind="colab",
                colab_url=url,
                colab_token=token,
                model=model,
            )
        else:
            api_key = self._key_input.text().strip().strip('"').strip("'")
            model = self._selected_studio_model()
            if not api_key:
                self._test_status.setText("Enter your Google AI Studio API key first.")
                return
            self._test_btn.setEnabled(False)
            self._test_btn.setText("Testing…")
            self._test_status.setText(f"Pinging {model}…")
            worker = HealthCheckWorker(
                provider_kind="gemini",
                api_key=api_key,
                model=model,
            )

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
        if not self._validate_colab_url_on_blur() or not self._validate_key_on_blur():
            return

        self._saving = True
        self._save_btn.setEnabled(False)
        self._save_btn.setText("Saving…")

        updated = self._base_settings.model_copy(deep=True)
        updated.active_provider = self._selected_provider()
        updated.colab_base_url = self._colab_url_input.text().strip().rstrip("/")
        updated.colab_model = (
            self._colab_model_combo.currentText().strip() or DEFAULT_COLAB_MODEL
        )
        updated.gemini_model = self._selected_studio_model()
        updated.default_language = self._lang_picker.current_language()
        updated.record_recent_language(updated.default_language)
        updated.theme_mode = self._selected_theme_mode()

        new_key = self._key_input.text().strip().strip('"').strip("'")
        key_arg: str | None = new_key if new_key != self._initial_key else None

        new_token = self._colab_token_input.text().strip()
        token_arg: str | None = (
            new_token if new_token != self._initial_colab_token else None
        )

        self._dirty = False
        self.settings_saved.emit(updated, key_arg, token_arg)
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
