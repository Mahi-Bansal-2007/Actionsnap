"""Always-on-top draggable Material Design 3 floating mini-pill widget."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QGuiApplication, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from actionsnap.core.win32_utils import exclude_window_from_capture
from actionsnap.services.document_service import is_supported_image_path
from actionsnap.ui.widgets import render_brand_pixmap


class FloatingPillWidget(QWidget):
    """Compact M3 pill that stays above other windows and accepts drag-and-drop images."""

    snip_requested = Signal()
    upload_requested = Signal()
    paste_requested = Signal()
    toggle_panel_requested = Signal()
    settings_requested = Signal()
    file_dropped = Signal(str)
    position_changed = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ActionSnap")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)

        self._drag_offset: QPoint | None = None
        self._dragging = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        self._pill = QFrame()
        self._pill.setObjectName("FloatingPill")
        self._pill.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._pill.setFixedHeight(50)
        self._pill.setProperty("dragHover", False)

        shadow = QGraphicsDropShadowEffect(self._pill)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 68))
        self._pill.setGraphicsEffect(shadow)

        pill_layout = QHBoxLayout(self._pill)
        pill_layout.setContentsMargins(8, 6, 8, 6)
        pill_layout.setSpacing(4)

        # Brand mark (also acts as drag handle)
        self._brand = QLabel()
        self._brand.setPixmap(render_brand_pixmap(28))
        self._brand.setFixedSize(30, 30)
        self._brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._brand.setToolTip("ActionSnap — Drag to move pill")
        self._brand.setCursor(Qt.CursorShape.OpenHandCursor)
        pill_layout.addWidget(self._brand)

        # Primary Snip button (M3 Filled Pill)
        self._snip_btn = QPushButton("Snip")
        self._snip_btn.setObjectName("PillPrimaryBtn")
        self._snip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._snip_btn.setToolTip("Capture a screen region")
        self._snip_btn.clicked.connect(self.snip_requested.emit)
        pill_layout.addWidget(self._snip_btn)

        # Upload Image icon button
        self._upload_btn = QPushButton("↑")
        self._upload_btn.setObjectName("PillIconBtn")
        self._upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._upload_btn.setToolTip("Upload an image (or drop a file onto this pill)")
        self._upload_btn.clicked.connect(self.upload_requested.emit)
        pill_layout.addWidget(self._upload_btn)

        # Paste Clipboard icon button
        self._paste_btn = QPushButton("⎘")
        self._paste_btn.setObjectName("PillIconBtn")
        self._paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paste_btn.setToolTip("Paste screenshot from clipboard (Ctrl+V)")
        self._paste_btn.clicked.connect(self.paste_requested.emit)
        pill_layout.addWidget(self._paste_btn)

        # Toggle Result Panel icon button
        self._panel_btn = QPushButton("▤")
        self._panel_btn.setObjectName("PillIconBtn")
        self._panel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._panel_btn.setToolTip("Show / hide Result Panel")
        self._panel_btn.clicked.connect(self.toggle_panel_requested.emit)
        pill_layout.addWidget(self._panel_btn)

        # Settings icon button
        self._settings_btn = QPushButton("⚙")
        self._settings_btn.setObjectName("PillIconBtn")
        self._settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._settings_btn.setToolTip("Settings & Google Colab Backend")
        self._settings_btn.clicked.connect(self.settings_requested.emit)
        pill_layout.addWidget(self._settings_btn)

        outer.addWidget(self._pill)
        self.adjustSize()

    def apply_capture_exclusion(self) -> None:
        """Exclude the mini-pill from Windows screen captures via WDA_EXCLUDEFROMCAPTURE."""
        exclude_window_from_capture(int(self.winId()), exclude=True)

    def showEvent(self, event: object) -> None:  # noqa: N802
        super().showEvent(event)
        self.apply_capture_exclusion()

    def restore_position(self, x: int | None, y: int | None) -> None:
        """Place the pill at the saved coordinates or top-right of the primary screen."""
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        if x is not None and y is not None:
            # Verify saved position is still reachable on some screen
            for scr in QGuiApplication.screens():
                if scr.availableGeometry().contains(x + 20, y + 20):
                    self.move(x, y)
                    return

        default_x = avail.right() - self.width() - 24
        default_y = avail.top() + 28
        self.move(default_x, default_y)

    # ── Drag-to-move handling ───────────────────────────────────────────
    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._brand.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._dragging and self._drag_offset is not None:
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            self.move(new_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._drag_offset = None
            self._brand.setCursor(Qt.CursorShape.OpenHandCursor)
            self.position_changed.emit(self.x(), self.y())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # ── Drag-and-drop image files onto the pill ─────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile() and is_supported_image_path(Path(url.toLocalFile())):
                    self._set_drag_hover(True)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragLeaveEvent(self, event: object) -> None:  # noqa: N802
        self._set_drag_hover(False)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        self._set_drag_hover(False)
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile():
                    path = url.toLocalFile()
                    if is_supported_image_path(path):
                        self.file_dropped.emit(path)
                        event.acceptProposedAction()
                        return
        event.ignore()

    def _set_drag_hover(self, active: bool) -> None:
        self._pill.setProperty("dragHover", active)
        self._pill.style().unpolish(self._pill)
        self._pill.style().polish(self._pill)
        self._pill.update()
