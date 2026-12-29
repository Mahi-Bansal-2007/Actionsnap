"""Multi-monitor DPI-aware screen capture service powered by mss + Pillow."""

from __future__ import annotations

from dataclasses import dataclass

import mss
from PIL import Image


@dataclass(frozen=True, slots=True)
class VirtualCapture:
    """A frozen snapshot of the full virtual desktop in physical pixel coordinates."""

    image: Image.Image
    left: int
    top: int
    width: int
    height: int

    def crop_physical(self, left: int, top: int, right: int, bottom: int) -> Image.Image:
        """Crop a region given in global physical desktop coordinates."""
        rel_left = max(0, min(self.width, left - self.left))
        rel_top = max(0, min(self.height, top - self.top))
        rel_right = max(0, min(self.width, right - self.left))
        rel_bottom = max(0, min(self.height, bottom - self.top))
        if rel_right <= rel_left or rel_bottom <= rel_top:
            raise ValueError("Selected region is empty.")
        return self.image.crop((rel_left, rel_top, rel_right, rel_bottom))


class CaptureService:
    """Captures the full virtual desktop or rectangular regions cleanly."""

    def capture_virtual_desktop(self) -> VirtualCapture:
        """Grab all connected monitors as a single RGB PIL Image."""
        with mss.mss() as sct:
            virtual = sct.monitors[0]
            raw = sct.grab(virtual)
            image = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            return VirtualCapture(
                image=image,
                left=int(virtual["left"]),
                top=int(virtual["top"]),
                width=int(virtual["width"]),
                height=int(virtual["height"]),
            )

    def capture_region(self, left: int, top: int, width: int, height: int) -> Image.Image:
        """Grab a specific physical rectangle directly."""
        if width <= 0 or height <= 0:
            raise ValueError("Capture region width and height must be positive.")
        monitor = {"left": int(left), "top": int(top), "width": int(width), "height": int(height)}
        with mss.mss() as sct:
            raw = sct.grab(monitor)
            return Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
