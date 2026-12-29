"""Multi-monitor DPI-aware Region Snip overlay with Material 3 selection chrome."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from actionsnap.services.capture_service import VirtualCapture

MIN_SELECTION_PX = 8


def _pil_to_qpixmap(capture: VirtualCapture) -> QPixmap:
    rgb = capture.image.convert("RGB")
    data = rgb.tobytes("raw", "RGB")
    qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


class SnipOverlay(QWidget):
    """Frozen virtual-desktop overlay allowing rubber-band region capture. Press Esc to cancel."""

    region_captured = Signal(object)  # PIL.Image.Image
    cancelled = Signal()

    def __init__(
        self,
        capture: VirtualCapture,
        accent_hex: str = "#5A85D7",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._capture = capture
        self._accent = QColor(accent_hex)
        self._pixmap = _pil_to_qpixmap(capture)

        self._origin: QPoint | None = None
        self._current: QPoint | None = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

        # Span full logical virtual desktop across all connected monitors
        virtual_geom = QRect()
        for screen in QGuiApplication.screens():
            virtual_geom = virtual_geom.united(screen.geometry())
        if virtual_geom.isEmpty():
            virtual_geom = QRect(0, 0, capture.width, capture.height)
        self.setGeometry(virtual_geom)

    def _selection_rect(self) -> QRect:
        if self._origin is None or self._current is None:
            return QRect()
        return QRect(self._origin, self._current).normalized()

    def paintEvent(self, event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Frozen desktop background
        painter.drawPixmap(self.rect(), self._pixmap)

        # Subtle M3 scrim overlay
        painter.fillRect(self.rect(), QColor(12, 14, 19, 115))

        rect = self._selection_rect()
        if not rect.isEmpty() and rect.width() >= 2 and rect.height() >= 2:
            # Reveal crisp un-dimmed pixels inside selection box
            scale_x = self._pixmap.width() / max(1, self.width())
            scale_y = self._pixmap.height() / max(1, self.height())
            src = QRect(
                round(rect.x() * scale_x),
                round(rect.y() * scale_y),
                round(rect.width() * scale_x),
                round(rect.height() * scale_y),
            )
            painter.drawPixmap(rect, self._pixmap, src)

            # M3 crisp rounded-feel selection frame
            pen = QPen(self._accent, 2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)

            # Live dimension pill (e.g., 640 × 380 px)
            phys_w = round(rect.width() * scale_x)
            phys_h = round(rect.height() * scale_y)
            badge_text = f"{phys_w} × {phys_h} px"
            badge_font = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
            painter.setFont(badge_font)
            fm = painter.fontMetrics()
            bw = fm.horizontalAdvance(badge_text) + 16
            bh = fm.height() + 8
            bx = max(8, min(self.width() - bw - 8, rect.x()))
            by = rect.y() - bh - 6 if rect.y() > bh + 12 else rect.bottom() + 6
            badge_rect = QRect(bx, by, bw, bh)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._accent)
            painter.drawRoundedRect(badge_rect, bh / 2, bh / 2)
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, badge_text)
        else:
            # Top-center subtle instruction pill before dragging
            hint = "Drag to capture a region  •  Esc to cancel"
            hint_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
            painter.setFont(hint_font)
            fm = painter.fontMetrics()
            hw = fm.horizontalAdvance(hint) + 28
            hh = fm.height() + 14
            primary = QGuiApplication.primaryScreen()
            anchor = primary.geometry().translated(-self.geometry().topLeft()) if primary else self.rect()
            hint_rect = QRect(anchor.center().x() - hw // 2, anchor.top() + 36, hw, hh)

            painter.setPen(QColor(255, 255, 255, 40))
            painter.setBrush(QColor(26, 27, 32, 225))
            painter.drawRoundedRect(hint_rect, hh / 2, hh / 2)
            painter.setPen(QColor("#E2E2E9"))
            painter.drawText(hint_rect, Qt.AlignmentFlag.AlignCenter, hint)

        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.RightButton:
            self._cancel()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            self._origin = pos
            self._current = pos
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._origin is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton or self._origin is None:
            return
        self._current = event.position().toPoint()
        rect = self._selection_rect()
        self._origin = None
        self._current = None

        if rect.width() < MIN_SELECTION_PX or rect.height() < MIN_SELECTION_PX:
            self._cancel()
            return

        scale_x = self._capture.width / max(1, self.width())
        scale_y = self._capture.height / max(1, self.height())
        phys_left = self._capture.left + round(rect.left() * scale_x)
        phys_top = self._capture.top + round(rect.top() * scale_y)
        phys_right = self._capture.left + round(rect.right() * scale_x)
        phys_bottom = self._capture.top + round(rect.bottom() * scale_y)

        self.hide()
        try:
            cropped = self._capture.crop_physical(phys_left, phys_top, phys_right, phys_bottom)
        except ValueError:
            self._cancel()
            return
        self.region_captured.emit(cropped)
        self.deleteLater()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self._cancel()
            return
        super().keyPressEvent(event)

    def _cancel(self) -> None:
        self.hide()
        self.cancelled.emit()
        self.deleteLater()
