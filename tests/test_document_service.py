"""Tests for image validation, RGBA flattening, downscaling, and JPEG encoding."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image
import pytest

from actionsnap.services.document_service import (
    DocumentError,
    encode_image_jpeg,
    is_supported_image_path,
    load_image_file,
    normalize_image,
)


def test_supported_image_extensions() -> None:
    assert is_supported_image_path("photo.PNG") is True
    assert is_supported_image_path("scan.jpg") is True
    assert is_supported_image_path("shot.jpeg") is True
    assert is_supported_image_path("pic.webp") is True
    assert is_supported_image_path("old.bmp") is True
    assert is_supported_image_path("notes.txt") is False
    assert is_supported_image_path("archive.zip") is False


def test_normalize_downscales_and_flattens_rgba() -> None:
    img = Image.new("RGBA", (4000, 2000), (10, 120, 220, 128))
    out = normalize_image(img, max_edge=2048)
    assert out.mode == "RGB"
    assert max(out.size) == 2048
    assert out.size == (2048, 1024)


def test_encode_image_jpeg_returns_valid_jpeg() -> None:
    img = Image.new("RGB", (300, 200), (90, 133, 215))
    payload = encode_image_jpeg(img)
    assert payload[:2] == b"\xff\xd8"  # JPEG SOI marker
    with Image.open(io.BytesIO(payload)) as decoded:
        assert decoded.format == "JPEG"
        assert decoded.size == (300, 200)


def test_load_image_file_roundtrip_and_errors(tmp_path: Path) -> None:
    valid_path = tmp_path / "sample.png"
    Image.new("RGB", (120, 80), (200, 50, 50)).save(valid_path, format="PNG")
    loaded = load_image_file(valid_path)
    assert loaded.mode == "RGB"
    assert loaded.size == (120, 80)

    bad_ext = tmp_path / "file.txt"
    bad_ext.write_text("hello", encoding="utf-8")
    with pytest.raises(DocumentError, match="Unsupported file type"):
        load_image_file(bad_ext)

    with pytest.raises(DocumentError, match="File not found"):
        load_image_file(tmp_path / "missing.png")
