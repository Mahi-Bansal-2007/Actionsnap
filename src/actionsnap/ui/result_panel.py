"""Compact always-on-top Material Design 3 Result Panel."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from actionsnap.core.win32_utils import exclude_window_from_capture, set_window_dark_titlebar
from actionsnap.models.snap import CATEGORY_LABELS, SnapAnalysis, SnapRecord
from actionsnap.ui.theme import M3Palette
from actionsnap.ui.widgets import (
    M3EmptyState,
    M3ErrorCard,
    M3LanguagePicker,
    M3SkeletonCards,
    M3Snackbar,
    load_brand_icon,
    make_divider,
    make_severity_badge,
)


class ResultPanel(QWidget):
    """M3 structured 3-card panel: What it says, Watch out for, What to do next."""

    snip_requested = Signal()
    upload_requested = Signal()
    paste_requested = Signal()
    language_changed = Signal(str)
    reanalyze_requested = Signal(str)
    cancel_requested = Signal()
    open_settings_requested = Signal()
    step_toggled = Signal(int, bool)

    PAGE_EMPTY = 0
    PAGE_LOADING = 1
    PAGE_RESULT = 2
    PAGE_UNREADABLE = 3
    PAGE_ERROR = 4

    def __init__(self, palette: M3Palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ResultPanelRoot")
        self.setWindowTitle("ActionSnap")
        self.setWindowIcon(load_brand_icon())
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.resize(440, 640)
        self.setMinimumSize(380, 440)

        self._palette = palette
        self._current_record: SnapRecord | None = None
        self._checkboxes: list[QCheckBox] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # ── Top Toolbar ─────────────────────────────────────────────────
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self._lang_picker = M3LanguagePicker()
        self._lang_picker.setToolTip("Select output language")
        self._lang_picker.language_selected.connect(self._on_language_selected)
        top_row.addWidget(self._lang_picker, stretch=1)

        self._copy_btn = QPushButton("Copy")
        self._copy_btn.setObjectName("M3TonalBtn")
        self._copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_btn.setToolTip("Copy summary and checklist as Markdown (Ctrl+Shift+C)")
        self._copy_btn.clicked.connect(self._on_copy_clicked)
        self._copy_btn.setEnabled(False)
        top_row.addWidget(self._copy_btn)

        self._refresh_btn = QPushButton("↻")
        self._refresh_btn.setObjectName("M3IconBtn")
        self._refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_btn.setToolTip("Re-analyze current image")
        self._refresh_btn.clicked.connect(self._on_refresh_clicked)
        self._refresh_btn.setEnabled(False)
        top_row.addWidget(self._refresh_btn)

        self._settings_btn = QPushButton("⚙")
        self._settings_btn.setObjectName("M3IconBtn")
        self._settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._settings_btn.setToolTip("Settings & API key")
        self._settings_btn.clicked.connect(self.open_settings_requested.emit)
        top_row.addWidget(self._settings_btn)

        root.addLayout(top_row)

        # ── Indeterminate M3 progress bar shown only while analyzing ────
        self._loading_bar = QProgressBar()
        self._loading_bar.setObjectName("M3LoadingBar")
        self._loading_bar.setRange(0, 0)
        self._loading_bar.setTextVisible(False)
        self._loading_bar.hide()
        root.addWidget(self._loading_bar)

        # ── Scrollable Stacked Content ──────────────────────────────────
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._stack = QStackedWidget()
        self._stack.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        # Page 0: First-run Empty State
        empty_wrap = QWidget()
        empty_layout = QVBoxLayout(empty_wrap)
        empty_layout.setContentsMargins(0, 12, 0, 12)
        self._empty_state = M3EmptyState()
        self._empty_state.snip_clicked.connect(self.snip_requested.emit)
        self._empty_state.upload_clicked.connect(self.upload_requested.emit)
        self._empty_state.paste_clicked.connect(self.paste_requested.emit)
        empty_layout.addWidget(self._empty_state)
        empty_layout.addStretch()
        self._stack.addWidget(empty_wrap)

        # Page 1: Skeleton Loading State
        loading_wrap = QWidget()
        loading_layout = QVBoxLayout(loading_wrap)
        loading_layout.setContentsMargins(0, 4, 0, 4)
        loading_layout.setSpacing(12)
        self._skeleton = M3SkeletonCards(palette)
        loading_layout.addWidget(self._skeleton)
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()
        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setObjectName("M3OutlinedBtn")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.clicked.connect(self.cancel_requested.emit)
        cancel_row.addWidget(self._cancel_btn)
        loading_layout.addLayout(cancel_row)
        loading_layout.addStretch()
        self._stack.addWidget(loading_wrap)

        # Page 2: Result Content (3 structured M3 cards)
        self._result_container = QWidget()
        self._result_layout = QVBoxLayout(self._result_container)
        self._result_layout.setContentsMargins(0, 2, 2, 8)
        self._result_layout.setSpacing(12)
        self._stack.addWidget(self._result_container)

        # Page 3: Unreadable Image Guidance
        unreadable_wrap = QWidget()
        unreadable_layout = QVBoxLayout(unreadable_wrap)
        unreadable_layout.setContentsMargins(0, 12, 0, 12)
        self._unreadable_card = QFrame()
        self._unreadable_card.setObjectName("M3CardWarning")
        uc_layout = QVBoxLayout(self._unreadable_card)
        uc_layout.setContentsMargins(16, 16, 16, 16)
        uc_layout.setSpacing(10)
        uc_title = QLabel("Couldn't read that clearly")
        uc_title.setObjectName("TitleMedium")
        uc_layout.addWidget(uc_title)
        self._unreadable_reason = QLabel("")
        self._unreadable_reason.setObjectName("BodyText")
        self._unreadable_reason.setWordWrap(True)
        uc_layout.addWidget(self._unreadable_reason)
        uc_btn_row = QHBoxLayout()
        uc_snip_btn = QPushButton("Snip Again")
        uc_snip_btn.setObjectName("M3FilledBtn")
        uc_snip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        uc_snip_btn.clicked.connect(self.snip_requested.emit)
        uc_btn_row.addWidget(uc_snip_btn)
        uc_upload_btn = QPushButton("Upload Different Image")
        uc_upload_btn.setObjectName("M3OutlinedBtn")
        uc_upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        uc_upload_btn.clicked.connect(self.upload_requested.emit)
        uc_btn_row.addWidget(uc_upload_btn)
        uc_btn_row.addStretch()
        uc_layout.addLayout(uc_btn_row)
        unreadable_layout.addWidget(self._unreadable_card)
        unreadable_layout.addStretch()
        self._stack.addWidget(unreadable_wrap)

        # Page 4: Inline Error Card
        error_wrap = QWidget()
        error_layout = QVBoxLayout(error_wrap)
        error_layout.setContentsMargins(0, 12, 0, 12)
        self._error_card = M3ErrorCard()
        self._error_card.retry_clicked.connect(self._on_refresh_clicked)
        self._error_card.secondary_clicked.connect(self.open_settings_requested.emit)
        error_layout.addWidget(self._error_card)
        error_layout.addStretch()
        self._stack.addWidget(error_wrap)

        self._scroll.setWidget(self._stack)
        root.addWidget(self._scroll, stretch=1)

        # ── Footer Quick Actions & Shortcut Hints ───────────────────────
        root.addWidget(make_divider())
        footer = QHBoxLayout()
        footer.setSpacing(6)

        footer_snip = QPushButton("Snip")
        footer_snip.setObjectName("M3TextBtn")
        footer_snip.setCursor(Qt.CursorShape.PointingHandCursor)
        footer_snip.clicked.connect(self.snip_requested.emit)
        footer.addWidget(footer_snip)

        footer_upload = QPushButton("Upload")
        footer_upload.setObjectName("M3TextBtn")
        footer_upload.setCursor(Qt.CursorShape.PointingHandCursor)
        footer_upload.clicked.connect(self.upload_requested.emit)
        footer.addWidget(footer_upload)

        footer_paste = QPushButton("Paste")
        footer_paste.setObjectName("M3TextBtn")
        footer_paste.setCursor(Qt.CursorShape.PointingHandCursor)
        footer_paste.clicked.connect(self.paste_requested.emit)
        footer.addWidget(footer_paste)

        footer.addStretch()
        kbd = QLabel("Ctrl+V Paste • Esc Hide")
        kbd.setObjectName("KbdHint")
        footer.addWidget(kbd)
        root.addLayout(footer)

        # ── Snackbar Toast ──────────────────────────────────────────────
        self._snackbar = M3Snackbar(self)
        root.addWidget(self._snackbar)

        # ── Keyboard Shortcuts ──────────────────────────────────────────
        QShortcut(QKeySequence("Escape"), self, activated=self.hide)
        QShortcut(QKeySequence.StandardKey.Paste, self, activated=self.paste_requested.emit)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, activated=self._on_copy_clicked)

        # Progress bar reference kept for checklist updates
        self._checklist_progress: QProgressBar | None = None
        self._checklist_count_label: QLabel | None = None

    def set_palette(self, palette: M3Palette) -> None:
        self._palette = palette
        self._skeleton.set_palette(palette)
        set_window_dark_titlebar(int(self.winId()), palette.is_dark)

    def sync_languages(self, *, recent: list[str], current: str) -> None:
        self._lang_picker.populate(recent=recent, current=current)

    def showEvent(self, event: object) -> None:  # noqa: N802
        super().showEvent(event)
        exclude_window_from_capture(int(self.winId()), exclude=True)
        set_window_dark_titlebar(int(self.winId()), self._palette.is_dark)

    def position_near(self, anchor_rect: QRect) -> None:
        """Position the Result Panel near the floating pill without going off-screen."""
        screen = QGuiApplication.screenAt(anchor_rect.center()) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        gap = 12

        x = anchor_rect.right() - self.width()
        x = max(avail.left() + 12, min(avail.right() - self.width() - 12, x))

        y = anchor_rect.bottom() + gap
        if y + self.height() > avail.bottom() - 12:
            y = anchor_rect.top() - self.height() - gap
        y = max(avail.top() + 12, min(avail.bottom() - self.height() - 12, y))
        self.move(x, y)

    def show_loading(self, language: str, source_label: str) -> None:
        self._lang_picker.set_current_language(language)
        self._skeleton.set_status_text(f"Analyzing {source_label} in {language} with Gemma 4…")
        self._loading_bar.show()
        self._copy_btn.setEnabled(False)
        self._refresh_btn.setEnabled(False)
        self._stack.setCurrentIndex(self.PAGE_LOADING)
        self._scroll.verticalScrollBar().setValue(0)

    def show_empty(self) -> None:
        self._loading_bar.hide()
        self._copy_btn.setEnabled(False)
        self._refresh_btn.setEnabled(False)
        self._stack.setCurrentIndex(self.PAGE_EMPTY)

    def show_error(self, error_code: str, message: str, *, can_retry: bool = True) -> None:
        self._loading_bar.hide()
        self._copy_btn.setEnabled(False)
        self._refresh_btn.setEnabled(can_retry)

        title_map = {
            "missing_endpoint": "Colab server URL required",
            "missing_api_key": "Gemini API key required",
            "auth_error": "Authentication rejected",
            "rate_limit": "Rate limit reached",
            "network_error": "Connection problem",
            "model_not_found": "Model not found",
            "invalid_image": "Unsupported image",
        }
        title = title_map.get(error_code, "Couldn't analyze this snap")
        show_settings = error_code in (
            "missing_endpoint",
            "missing_api_key",
            "auth_error",
            "model_not_found",
            "network_error",
        )
        self._error_card.configure(
            title,
            message,
            show_retry=can_retry and error_code != "invalid_image",
            secondary_label="Open Settings" if show_settings else None,
        )
        self._stack.setCurrentIndex(self.PAGE_ERROR)

    def show_toast(self, message: str, duration_ms: int = 3200) -> None:
        self._snackbar.show_message(message, duration_ms=duration_ms)

    def show_record(self, record: SnapRecord) -> None:
        self._loading_bar.hide()
        self._current_record = record
        self._refresh_btn.setEnabled(True)
        analysis = record.analysis
        self._lang_picker.set_current_language(analysis.language)

        if not analysis.readable:
            self._copy_btn.setEnabled(False)
            self._unreadable_reason.setText(
                analysis.unreadable_reason
                or "This image was too blurry, cropped, or dark to read reliably. "
                "Try capturing a tighter region in brighter contrast."
            )
            self._stack.setCurrentIndex(self.PAGE_UNREADABLE)
            return

        self._copy_btn.setEnabled(True)
        self._render_analysis(analysis, record)
        self._stack.setCurrentIndex(self.PAGE_RESULT)
        self._scroll.verticalScrollBar().setValue(0)

    def _clear_result_layout(self) -> None:
        self._checkboxes.clear()
        self._checklist_progress = None
        self._checklist_count_label = None
        while self._result_layout.count():
            item = self._result_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _render_analysis(self, analysis: SnapAnalysis, record: SnapRecord) -> None:
        self._clear_result_layout()

        # ── Title + Category/Meta Chips ─────────────────────────────────
        title_label = QLabel(analysis.title)
        title_label.setObjectName("TitleLarge")
        title_label.setWordWrap(True)
        self._result_layout.addWidget(title_label)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(6)
        cat_chip = QLabel(CATEGORY_LABELS.get(analysis.category, "General"))
        cat_chip.setObjectName("CategoryChip")
        chip_row.addWidget(cat_chip)

        source_chip = QLabel(record.source_label)
        source_chip.setObjectName("MetaChip")
        chip_row.addWidget(source_chip)

        chip_row.addStretch()
        self._result_layout.addLayout(chip_row)

        # ── Domain Safety Disclaimer Banner (Medical / Legal / Finance) ─
        if analysis.disclaimer_needed and analysis.disclaimer_text:
            banner = QFrame()
            banner.setObjectName("M3DisclaimerBanner")
            b_layout = QHBoxLayout(banner)
            b_layout.setContentsMargins(12, 9, 12, 9)
            b_text = QLabel(f"Note: {analysis.disclaimer_text}")
            b_text.setObjectName("DisclaimerText")
            b_text.setWordWrap(True)
            b_layout.addWidget(b_text)
            self._result_layout.addWidget(banner)

        # ── Card 1: What it says ────────────────────────────────────────
        says_card = QFrame()
        says_card.setObjectName("M3CardPrimary")
        says_layout = QVBoxLayout(says_card)
        says_layout.setContentsMargins(14, 13, 14, 13)
        says_layout.setSpacing(7)

        says_heading = QLabel("WHAT IT SAYS")
        says_heading.setObjectName("SectionTitle")
        says_layout.addWidget(says_heading)

        if analysis.what_it_says:
            for bullet in analysis.what_it_says:
                row = QLabel(f"•  {bullet}")
                row.setObjectName("BodyText")
                row.setWordWrap(True)
                says_layout.addWidget(row)
        else:
            empty_b = QLabel("No key summary text was extracted.")
            empty_b.setObjectName("BodyMuted")
            says_layout.addWidget(empty_b)
        self._result_layout.addWidget(says_card)

        # ── Card 2: What to watch out for ───────────────────────────────
        risk_card = QFrame()
        risk_card.setObjectName("M3Card")
        risk_layout = QVBoxLayout(risk_card)
        risk_layout.setContentsMargins(14, 13, 14, 13)
        risk_layout.setSpacing(9)

        risk_heading = QLabel("WHAT TO WATCH OUT FOR")
        risk_heading.setObjectName("SectionTitleRisk")
        risk_layout.addWidget(risk_heading)

        if analysis.what_to_watch_out_for:
            for idx, item in enumerate(analysis.what_to_watch_out_for):
                if idx > 0:
                    risk_layout.addWidget(make_divider())
                item_box = QVBoxLayout()
                item_box.setSpacing(4)

                meta_row = QHBoxLayout()
                meta_row.setSpacing(6)
                meta_row.addWidget(make_severity_badge(item.severity))

                item_title = QLabel(item.title)
                item_title.setObjectName("TitleMedium")
                item_title.setWordWrap(True)
                meta_row.addWidget(item_title, stretch=1)

                if item.extracted_value:
                    val_badge = QLabel(item.extracted_value)
                    val_badge.setObjectName("ValueBadge")
                    val_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                    meta_row.addWidget(val_badge)

                item_box.addLayout(meta_row)

                if item.detail:
                    detail_lbl = QLabel(item.detail)
                    detail_lbl.setObjectName("BodyMuted")
                    detail_lbl.setWordWrap(True)
                    item_box.addWidget(detail_lbl)

                risk_layout.addLayout(item_box)
        else:
            calm = QLabel("No obvious fees, penalties, or urgent deadlines spotted.")
            calm.setObjectName("BodyMuted")
            calm.setWordWrap(True)
            risk_layout.addWidget(calm)
        self._result_layout.addWidget(risk_card)

        # ── Card 3: What to do next (Interactive Checklist) ─────────────
        action_card = QFrame()
        action_card.setObjectName("M3CardPrimary")
        action_layout = QVBoxLayout(action_card)
        action_layout.setContentsMargins(14, 13, 14, 13)
        action_layout.setSpacing(8)

        action_header = QHBoxLayout()
        action_heading = QLabel("WHAT TO DO NEXT")
        action_heading.setObjectName("SectionTitleAction")
        action_header.addWidget(action_heading)
        action_header.addStretch()

        total_steps = len(analysis.what_to_do_next)
        count_lbl = QLabel(f"0 of {total_steps} done")
        count_lbl.setObjectName("BodyMuted")
        self._checklist_count_label = count_lbl
        action_header.addWidget(count_lbl)
        action_layout.addLayout(action_header)

        progress = QProgressBar()
        progress.setObjectName("M3Progress")
        progress.setRange(0, max(1, total_steps))
        progress.setValue(0)
        progress.setTextVisible(False)
        self._checklist_progress = progress
        action_layout.addWidget(progress)

        for idx, step in enumerate(analysis.what_to_do_next):
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 2, 0, 2)
            row_layout.setSpacing(10)
            row_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

            box = QCheckBox()
            box.setObjectName("M3ChecklistBox")
            box.setCursor(Qt.CursorShape.PointingHandCursor)
            box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

            label_text = f"{step.step}  [Urgent]" if step.is_urgent else step.step
            step_lbl = QLabel(label_text)
            step_lbl.setObjectName("ChecklistStepLabel")
            step_lbl.setWordWrap(True)
            step_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
            step_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            step_lbl.mousePressEvent = lambda _e, cb=box: cb.toggle()  # type: ignore[method-assign]

            is_checked = idx in record.checked_steps
            box.setChecked(is_checked)
            self._apply_strike_style(step_lbl, is_checked)
            box.toggled.connect(
                lambda checked, step_idx=idx, lbl=step_lbl: self._on_step_toggled(
                    step_idx, lbl, checked
                )
            )

            row_layout.addWidget(box, alignment=Qt.AlignmentFlag.AlignTop)
            row_layout.addWidget(step_lbl, stretch=1)
            self._checkboxes.append(box)
            action_layout.addWidget(row_widget)

        self._update_checklist_progress()
        self._result_layout.addWidget(action_card)
        self._result_layout.addStretch()

    def _on_step_toggled(self, index: int, label: QLabel, checked: bool) -> None:
        self._apply_strike_style(label, checked)
        if self._current_record is not None:
            if checked:
                self._current_record.checked_steps.add(index)
            else:
                self._current_record.checked_steps.discard(index)
        self._update_checklist_progress()
        self.step_toggled.emit(index, checked)

    @staticmethod
    def _apply_strike_style(label: QLabel, checked: bool) -> None:
        font: QFont = label.font()
        font.setStrikeOut(checked)
        label.setFont(font)
        label.setProperty("checked", checked)
        label.style().unpolish(label)
        label.style().polish(label)
        label.update()

    def _update_checklist_progress(self) -> None:
        if self._checklist_progress is None or self._checklist_count_label is None:
            return
        total = len(self._checkboxes)
        done = sum(1 for cb in self._checkboxes if cb.isChecked())
        self._checklist_progress.setValue(done)
        self._checklist_count_label.setText(f"{done} of {total} done")

    def _on_language_selected(self, language: str) -> None:
        self.language_changed.emit(language)
        if self._current_record is not None and language.lower() != self._current_record.analysis.language.lower():
            self.reanalyze_requested.emit(language)

    def _on_refresh_clicked(self) -> None:
        self.reanalyze_requested.emit(self._lang_picker.current_language())

    def _on_copy_clicked(self) -> None:
        if self._current_record is None or not self._current_record.analysis.readable:
            return
        md = self._current_record.analysis.to_markdown(self._current_record.checked_steps)
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(md)
        self._copy_btn.setText("Copied!")
        self._snackbar.show_message("Copied plain-language summary & checklist to clipboard.")
        QTimer.singleShot(1500, lambda: self._copy_btn.setText("Copy"))
