"""Tests for image loading and preprocessing."""

from pathlib import Path

from PIL import Image
import pytest

from backend.document_processing.image_loader import (
    ImageLoadError,
    load_image_for_ocr,
)


def test_load_png_returns_grayscale_without_changing_source(
    tmp_path: Path,
) -> None:
    image_path = tmp_path / "quote.png"
    Image.new("RGB", (20, 10), color="white").save(image_path)
    original_bytes = image_path.read_bytes()

    processed = load_image_for_ocr(image_path)

    assert processed.mode == "L"
    assert processed.size == (20, 10)
    assert image_path.read_bytes() == original_bytes


def test_load_jpeg_corrects_exif_orientation(tmp_path: Path) -> None:
    image_path = tmp_path / "rotated_quote.jpg"
    source_image = Image.new("RGB", (20, 10), color="white")
    exif = source_image.getexif()
    exif[274] = 6  # Rotate 90 degrees clockwise.
    source_image.save(image_path, exif=exif)

    processed = load_image_for_ocr(image_path)

    assert processed.mode == "L"
    assert processed.size == (10, 20)


def test_load_image_rejects_corrupted_file(tmp_path: Path) -> None:
    image_path = tmp_path / "corrupted.png"
    image_path.write_bytes(b"not a valid image")

    with pytest.raises(ImageLoadError, match="Could not load image"):
        load_image_for_ocr(image_path)


def test_load_image_rejects_unsupported_extension(tmp_path: Path) -> None:
    image_path = tmp_path / "quote.gif"
    image_path.write_bytes(b"data")

    with pytest.raises(ImageLoadError, match="Unsupported image extension"):
        load_image_for_ocr(image_path)