"""Image validation, normalization, downscaling, and encoding pipeline."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageOps

SUPPORTED_IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
)

MAX_IMAGE_EDGE_PX = 2048
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB safety limit
DEFAULT_JPEG_QUALITY = 88


class DocumentError(ValueError):
    """Raised when an input image or document cannot be loaded safely."""


def is_supported_image_path(path: str | Path) -> bool:
    """Return True if the file extension is a supported Phase 1 image format."""
    return Path(path).suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def load_image_file(path: str | Path) -> Image.Image:
    """Load, EXIF-orient, validate, and convert an image file to RGB in memory."""
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        raise DocumentError(f"File not found: {file_path.name}")
    if not is_supported_image_path(file_path):
        supported = ", ".join(sorted(SUPPORTED_IMAGE_EXTENSIONS))
        raise DocumentError(
            f"Unsupported file type '{file_path.suffix}'. Supported image formats: {supported}."
        )
    if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
        raise DocumentError("This image is larger than 25 MB. Please choose a smaller file.")

    try:
        with Image.open(file_path) as img:
            img.load()
            oriented = ImageOps.exif_transpose(img)
            return normalize_image(oriented)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"Could not read image '{file_path.name}': {exc}") from exc


def normalize_image(image: Image.Image, max_edge: int = MAX_IMAGE_EDGE_PX) -> Image.Image:
    """Convert any PIL Image to RGB and downscale preserving aspect ratio if oversize."""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        rgb = background
    elif image.mode != "RGB":
        rgb = image.convert("RGB")
    else:
        rgb = image.copy()

    width, height = rgb.size
    if width <= 0 or height <= 0:
        raise DocumentError("Image has invalid dimensions.")

    longest = max(width, height)
    if longest > max_edge:
        scale = max_edge / float(longest)
        new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
        rgb = rgb.resize(new_size, Image.Resampling.LANCZOS)

    return rgb


def encode_image_jpeg(
    image: Image.Image,
    *,
    max_edge: int = MAX_IMAGE_EDGE_PX,
    quality: int = DEFAULT_JPEG_QUALITY,
) -> bytes:
    """Normalize and encode a PIL Image to optimized JPEG bytes in memory."""
    normalized = normalize_image(image, max_edge=max_edge)
    buffer = io.BytesIO()
    normalized.save(buffer, format="JPEG", quality=quality, optimize=True)
    return buffer.getvalue()


def qimage_to_pil(qimage: object) -> Image.Image:
    """Convert a PySide6 QImage (e.g., from clipboard) into a normalized PIL RGB Image."""
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage

    if not isinstance(qimage, QImage) or qimage.isNull():
        raise DocumentError("Clipboard does not contain a valid image.")

    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    saved = qimage.save(buffer, "PNG")
    buffer.close()
    if not saved:
        raise DocumentError("Could not read image data from the clipboard.")

    raw = bytes(buffer.data())
    with Image.open(io.BytesIO(raw)) as img:
        img.load()
        return normalize_image(img)
