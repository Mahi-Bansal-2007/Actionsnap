"""Reusable Google Material Design 3 widgets and pro-UX primitives for PySide6."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import (
    QPropertyAnimation,
    QRectF,
    QSize,
    QStringListModel,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from actionsnap.core.languages import (
    ALL_LANGUAGES,
    PINNED_LANGUAGES,
    get_language_entry,
)
from actionsnap.ui.theme import M3Palette, RADIUS_LG, RADIUS_SM

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_brand_pixmap(size: int = 24) -> QPixmap:
    """Render ActionSnap's logo.svg crisply at any logical size."""
    svg_path = ASSETS_DIR / "logo.svg"
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    if svg_path.exists():
        renderer = QSvgRenderer(str(svg_path))
        if renderer.isValid():
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(painter, QRectF(0, 0, size, size))
            painter.end()
            return pixmap

    # Fallback programmatic circular M3 badge
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#5A85D7"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(0, 0, size, size)
    painter.setPen(QColor("#FFFFFF"))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "A")
    painter.end()
    return pixmap


def load_brand_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128):
        icon.addPixmap(render_brand_pixmap(sz))
    return icon


class M3SkeletonBar(QWidget):
    """Animated rounded shimmer bar used inside geometry-matched skeleton cards."""

    def __init__(
        self,
        palette: M3Palette,
        height: int = 12,
        width_ratio: float = 1.0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._palette = palette
        self._width_ratio = width_ratio
        self._phase = 0.0
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_palette(self, palette: M3Palette) -> None:
        self._palette = palette
        self.update()

    def set_phase(self, phase: float) -> None:
        self._phase = phase
        self.update()

    def paintEvent(self, event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        base = QColor(self._palette.skeleton_base)
        hi = QColor(self._palette.skeleton_highlight)
        t = (self._phase if self._phase <= 1.0 else 2.0 - self._phase)
        color = QColor(
            round(base.red() + (hi.red() - base.red()) * t),
            round(base.green() + (hi.green() - base.green()) * t),
            round(base.blue() + (hi.blue() - base.blue()) * t),
        )
        bar_w = max(24.0, self.width() * self._width_ratio)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, bar_w, self.height()), 6.0, 6.0)
        painter.fillPath(path, color)
        painter.end()


class M3SkeletonCards(QWidget):
    """Geometry-matched 3-card skeleton loader mirroring the Result Panel layout."""

    def __init__(self, palette: M3Palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._palette = palette
        self._bars: list[M3SkeletonBar] = []
        self._phase = 0.0
        self._direction = 1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Status caption with subtle pulse
        self.status_label = QLabel("Analyzing with Gemma 4…")
        self.status_label.setObjectName("BodyMuted")
        layout.addWidget(self.status_label)

        # Mirror 3 tonal cards: What it says, What to watch out for, What to do next
        card_specs = [
            [(14, 0.35), (12, 0.95), (12, 0.88), (12, 0.62)],
            [(14, 0.42), (16, 0.92), (12, 0.72)],
            [(14, 0.38), (18, 0.85), (18, 0.78), (18, 0.65)],
        ]
        for rows in card_specs:
            card = QFrame()
            card.setObjectName("M3Card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 14, 14, 14)
            card_layout.setSpacing(10)
            for h, ratio in rows:
                bar = M3SkeletonBar(palette, height=h, width_ratio=ratio)
                self._bars.append(bar)
                card_layout.addWidget(bar)
            layout.addWidget(card)

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)

    def set_palette(self, palette: M3Palette) -> None:
        self._palette = palette
        for bar in self._bars:
            bar.set_palette(palette)

    def set_status_text(self, text: str) -> None:
        self.status_label.setText(text)

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def showEvent(self, event: object) -> None:  # noqa: N802
        super().showEvent(event)
        self.start()

    def hideEvent(self, event: object) -> None:  # noqa: N802
        self.stop()
        super().hideEvent(event)

    def _tick(self) -> None:
        self._phase += 0.08 * self._direction
        if self._phase >= 1.0:
            self._phase = 1.0
            self._direction = -1
        elif self._phase <= 0.0:
            self._phase = 0.0
            self._direction = 1
        for bar in self._bars:
            bar.set_phase(self._phase)


class M3LanguagePicker(QComboBox):
    """Searchable M3 dropdown with pinned Top 15 + recently used languages."""

    language_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.setMinimumWidth(148)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._updating = False
        self._search_names: list[str] = []

        self._completer = QCompleter(self)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.setCompleter(self._completer)

        self.activated.connect(self._on_activated)
        line_edit = self.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText("Search language…")
            line_edit.editingFinished.connect(self._on_editing_finished)

        self.populate(recent=[], current="English")

    def populate(self, *, recent: list[str], current: str) -> None:
        self._updating = True
        try:
            self.clear()
            seen: set[str] = set()
            searchable: list[str] = []

            if recent:
                self._add_header("Recent")
                for lang in recent:
                    if lang.lower() in seen:
                        continue
                    seen.add(lang.lower())
                    entry = get_language_entry(lang)
                    label = entry.name if entry else lang
                    self.addItem(label, userData=label)
                    searchable.append(label)

            self._add_header("Top 15 Languages")
            for entry in PINNED_LANGUAGES:
                label = entry.name
                self.addItem(f"{entry.name}  ({entry.native_name})" if entry.native_name != entry.name else entry.name, userData=label)
                if label.lower() not in seen:
                    searchable.append(label)
                    seen.add(label.lower())

            self._add_header("All Languages")
            for entry in ALL_LANGUAGES:
                if entry.pinned:
                    continue
                display = f"{entry.name}  ({entry.native_name})" if entry.native_name != entry.name else entry.name
                self.addItem(display, userData=entry.name)
                if entry.name.lower() not in seen:
                    searchable.append(entry.name)
                    seen.add(entry.name.lower())

            self._search_names = searchable
            self._completer.setModel(QStringListModel(searchable, self._completer))
            self.set_current_language(current)
        finally:
            self._updating = False

    def _add_header(self, text: str) -> None:
        self.addItem(f"— {text} —", userData=None)
        idx = self.count() - 1
        model = self.model()
        item = model.item(idx) if hasattr(model, "item") else None
        if item is not None:
            item.setEnabled(False)

    def current_language(self) -> str:
        data = self.currentData()
        if isinstance(data, str) and data.strip():
            return data.strip()
        text = self.currentText().split("  (")[0].strip()
        if text.startswith("—"):
            return "English"
        return text or "English"

    def set_current_language(self, language: str) -> None:
        self._updating = True
        try:
            target = language.strip().lower()
            for idx in range(self.count()):
                data = self.itemData(idx)
                if isinstance(data, str) and data.lower() == target:
                    self.setCurrentIndex(idx)
                    if self.lineEdit() is not None:
                        self.lineEdit().setText(data)
                    return
            if self.lineEdit() is not None:
                self.lineEdit().setText(language)
        finally:
            self._updating = False

    def _on_activated(self, index: int) -> None:
        if self._updating:
            return
        data = self.itemData(index)
        if isinstance(data, str) and data.strip():
            if self.lineEdit() is not None:
                self.lineEdit().setText(data)
            self.language_selected.emit(data)

    def _on_editing_finished(self) -> None:
        if self._updating:
            return
        typed = self.currentText().split("  (")[0].strip()
        if not typed or typed.startswith("—"):
            return
        entry = get_language_entry(typed)
        resolved = entry.name if entry else typed
        self.language_selected.emit(resolved)


class M3Snackbar(QFrame):
    """Material 3 inverse-surface snackbar/toast with optional action button."""

    action_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("M3Snackbar")
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 10, 8)
        layout.setSpacing(8)

        self._label = QLabel("")
        self._label.setObjectName("M3SnackbarText")
        self._label.setWordWrap(True)
        layout.addWidget(self._label, stretch=1)

        self._action_btn = QPushButton("")
        self._action_btn.setObjectName("M3SnackbarAction")
        self._action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._action_btn.clicked.connect(self._on_action)
        self._action_btn.hide()
        layout.addWidget(self._action_btn)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

        self._anim = QPropertyAnimation(self, b"windowOpacity", self)

    def show_message(
        self,
        text: str,
        *,
        action_label: str | None = None,
        duration_ms: int = 3200,
    ) -> None:
        self._label.setText(text)
        if action_label:
            self._action_btn.setText(action_label)
            self._action_btn.show()
        else:
            self._action_btn.hide()
        self.show()
        self._timer.start(duration_ms)

    def _on_action(self) -> None:
        self._timer.stop()
        self.hide()
        self.action_clicked.emit()


class M3ErrorCard(QFrame):
    """Inline component-level M3 error card with Retry and optional secondary action."""

    retry_clicked = Signal()
    secondary_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("M3CardError")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self._title = QLabel("Couldn't analyze this snap")
        self._title.setObjectName("TitleMedium")
        layout.addWidget(self._title)

        self._detail = QLabel("")
        self._detail.setObjectName("BodyText")
        self._detail.setWordWrap(True)
        layout.addWidget(self._detail)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self._primary_btn = QPushButton("Retry")
        self._primary_btn.setObjectName("M3FilledBtn")
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.clicked.connect(self.retry_clicked.emit)
        btn_row.addWidget(self._primary_btn)

        self._secondary_btn = QPushButton("Open Settings")
        self._secondary_btn.setObjectName("M3OutlinedBtn")
        self._secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._secondary_btn.clicked.connect(self.secondary_clicked.emit)
        btn_row.addWidget(self._secondary_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

    def configure(
        self,
        title: str,
        detail: str,
        *,
        show_retry: bool = True,
        secondary_label: str | None = "Open Settings",
    ) -> None:
        self._title.setText(title)
        self._detail.setText(detail)
        self._primary_btn.setVisible(show_retry)
        if secondary_label:
            self._secondary_btn.setText(secondary_label)
            self._secondary_btn.show()
        else:
            self._secondary_btn.hide()


class M3EmptyState(QFrame):
    """First-run friendly empty state with primary Snip CTA and secondary Upload/Paste actions."""

    snip_clicked = Signal()
    upload_clicked = Signal()
    paste_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("M3Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_label = QLabel()
        icon_label.setPixmap(render_brand_pixmap(44))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        title = QLabel("Snap anything confusing")
        title.setObjectName("TitleMedium")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel(
            "Capture a region of your screen, drop an image, or press Ctrl+V to get a "
            "plain-language summary, risks to watch for, and an action checklist."
        )
        desc.setObjectName("BodyMuted")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        snip_btn = QPushButton("Snip Screen")
        snip_btn.setObjectName("M3FilledBtn")
        snip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        snip_btn.clicked.connect(self.snip_clicked.emit)
        btn_row.addWidget(snip_btn)

        upload_btn = QPushButton("Upload Image")
        upload_btn.setObjectName("M3TonalBtn")
        upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        upload_btn.clicked.connect(self.upload_clicked.emit)
        btn_row.addWidget(upload_btn)

        paste_btn = QPushButton("Paste")
        paste_btn.setObjectName("M3OutlinedBtn")
        paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        paste_btn.clicked.connect(self.paste_clicked.emit)
        btn_row.addWidget(paste_btn)

        layout.addLayout(btn_row)


def make_severity_badge(severity: str) -> QLabel:
    """Create a color-coded M3 tonal badge for risk severity."""
    sev = severity.strip().lower()
    badge = QLabel(sev.upper())
    if sev == "high":
        badge.setObjectName("SeverityHigh")
    elif sev == "low":
        badge.setObjectName("SeverityLow")
    else:
        badge.setObjectName("SeverityMedium")
    badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return badge


def make_divider() -> QFrame:
    div = QFrame()
    div.setObjectName("M3Divider")
    return div


# Keep referenced constants clean
_SHAPE_ANCHOR = (RADIUS_LG, RADIUS_SM, QSize(16, 16))
