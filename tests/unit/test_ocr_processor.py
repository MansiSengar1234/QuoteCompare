"""Tests for OCR processing."""

from PIL import Image
import pytest
import pytesseract

from backend.document_processing.ocr_processor import (
    OCRProcessingError,
    process_image_with_ocr,
)
from backend.document_processing.schemas import ExtractionMethod
from core.config import settings


def test_process_image_with_ocr_returns_page_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = Image.new("L", (100, 40), color=255)
    calls: dict[str, object] = {}

    def fake_image_to_string(
        received_image: Image.Image,
        *,
        lang: str,
    ) -> str:
        calls["image"] = received_image
        calls["lang"] = lang
        return "Quote Q-205\nTotal: 250.00"

    monkeypatch.setattr(
        pytesseract,
        "image_to_string",
        fake_image_to_string,
    )

    result = process_image_with_ocr(image, page_number=3)

    assert calls["image"] is image
    assert calls["lang"] == settings.ocr_language
    assert result.page_number == 3
    assert result.text == "Quote Q-205\nTotal: 250.00"
    assert result.extraction_method == ExtractionMethod.OCR


def test_process_image_with_ocr_wraps_tesseract_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = Image.new("L", (100, 40), color=255)

    def fake_image_to_string(
        _image: Image.Image,
        *,
        lang: str,
    ) -> str:
        raise pytesseract.pytesseract.TesseractNotFoundError(
        )

    monkeypatch.setattr(
        pytesseract,
        "image_to_string",
        fake_image_to_string,
    )

    with pytest.raises(OCRProcessingError, match="page 2"):
        process_image_with_ocr(image, page_number=2)