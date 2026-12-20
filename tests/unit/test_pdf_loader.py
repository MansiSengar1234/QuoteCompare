"""Tests for page-by-page PDF text extraction."""

from pathlib import Path

import pymupdf

from backend.document_processing.pdf_loader import load_pdf
from backend.document_processing.schemas import (
    DocumentFormat,
    ExtractionMethod,
    ProcessingStatus,
)


def _create_pdf(path: Path, page_texts: list[str]) -> None:
    """Create a small controlled PDF for extraction tests."""

    document = pymupdf.open()

    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)

    document.set_metadata({"title": "Test quotation"})
    document.save(path)
    document.close()


def test_load_pdf_extracts_text_per_page_and_metadata(tmp_path: Path) -> None:
    pdf_path = tmp_path / "multi_page_quote.pdf"
    _create_pdf(
        pdf_path,
        [
            "Quotation Q-101\nItem A: 125.50",
            "Quotation Q-101\nTax: 18%",
        ],
    )

    result = load_pdf(pdf_path)

    assert result.document_format == DocumentFormat.PDF
    assert result.status == ProcessingStatus.SUCCESS
    assert result.total_pages == 2
    assert [page.page_number for page in result.pages] == [1, 2]
    assert "Item A: 125.50" in result.pages[0].text
    assert "Tax: 18%" in result.pages[1].text
    assert result.pages[0].extraction_method == ExtractionMethod.PDF_TEXT
    assert result.metadata["title"] == "Test quotation"


def test_load_pdf_keeps_empty_pages(tmp_path: Path) -> None:
    pdf_path = tmp_path / "quote_with_empty_page.pdf"
    _create_pdf(pdf_path, ["Quotation Q-102", ""])

    result = load_pdf(pdf_path)

    assert result.total_pages == 2
    assert len(result.pages) == 2
    assert result.pages[1].page_number == 2
    assert result.pages[1].text == ""
    assert result.pages[1].extraction_method == ExtractionMethod.NONE


def test_load_pdf_returns_failed_result_for_invalid_pdf(
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_bytes(b"this is not a PDF")

    result = load_pdf(pdf_path)

    assert result.document_format == DocumentFormat.PDF
    assert result.status == ProcessingStatus.FAILED
    assert result.total_pages == 0
    assert result.pages == []
    assert result.errors