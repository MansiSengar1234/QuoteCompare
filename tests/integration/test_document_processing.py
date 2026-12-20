"""Integration tests for the document-processing pipeline."""

from io import BytesIO
from pathlib import Path

import pymupdf
from PIL import Image
import pytest

import backend.document_processing.document_router as document_router
from backend.document_processing.schemas import (
    DocumentFormat,
    ExtractionMethod,
    ProcessedPage,
    ProcessingStatus,
)


def _create_digital_pdf(path: Path) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Quote Q-400 Total: 1250.00")
    document.save(path)
    document.close()


def _create_scanned_pdf(path: Path) -> None:
    image_bytes = BytesIO()
    Image.new("RGB", (200, 200), color="white").save(image_bytes, format="PNG")

    document = pymupdf.open()
    page = document.new_page(width=200, height=200)
    page.insert_image(page.rect, stream=image_bytes.getvalue())
    document.save(path)
    document.close()


def _fake_ocr(image: Image.Image, page_number: int) -> ProcessedPage:
    return ProcessedPage(
        page_number=page_number,
        text="Scanned quote Q-501 Total: 800.00",
        extraction_method=ExtractionMethod.OCR,
    )


def test_process_document_uses_digital_text_without_ocr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pdf_path = tmp_path / "digital_quote.pdf"
    _create_digital_pdf(pdf_path)

    def unexpected_ocr(*args: object, **kwargs: object) -> None:
        pytest.fail("OCR should not run for a page with usable digital text")

    monkeypatch.setattr(
        document_router,
        "process_image_with_ocr",
        unexpected_ocr,
    )

    result = document_router.process_document(pdf_path)

    assert result.document_format == DocumentFormat.PDF
    assert result.status == ProcessingStatus.SUCCESS
    assert result.total_pages == 1
    assert result.pages[0].extraction_method == ExtractionMethod.PDF_TEXT
    assert "Total: 1250.00" in result.pages[0].text


def test_process_document_routes_scanned_pdf_page_to_ocr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pdf_path = tmp_path / "scanned_quote.pdf"
    _create_scanned_pdf(pdf_path)
    monkeypatch.setattr(
        document_router,
        "process_image_with_ocr",
        _fake_ocr,
    )

    result = document_router.process_document(pdf_path)

    assert result.status == ProcessingStatus.SUCCESS
    assert result.total_pages == 1
    assert result.pages[0].page_number == 1
    assert result.pages[0].extraction_method == ExtractionMethod.OCR
    assert "Total: 800.00" in result.pages[0].text


def test_process_document_routes_image_through_loader_and_ocr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_path = tmp_path / "quote.png"
    Image.new("RGB", (100, 50), color="white").save(image_path)
    monkeypatch.setattr(
        document_router,
        "process_image_with_ocr",
        _fake_ocr,
    )

    result = document_router.process_document(image_path)

    assert result.document_format == DocumentFormat.PNG
    assert result.status == ProcessingStatus.SUCCESS
    assert result.total_pages == 1
    assert result.pages[0].extraction_method == ExtractionMethod.OCR
    assert "Total: 800.00" in result.pages[0].text


def test_process_document_reports_unsupported_format(
    tmp_path: Path,
) -> None:
    document_path = tmp_path / "quote.docx"
    document_path.write_bytes(b"unsupported format")

    result = document_router.process_document(document_path)

    assert result.document_format == DocumentFormat.UNKNOWN
    assert result.status == ProcessingStatus.FAILED
    assert result.errors