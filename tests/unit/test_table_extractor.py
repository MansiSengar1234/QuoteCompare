"""Tests for PDF table extraction."""

from pathlib import Path

import pymupdf
import pytest

from backend.document_processing.table_extractor import (
    TableExtractionError,
    extract_pdf_tables,
)


def _create_pdf_with_table(path: Path) -> None:
    """Create a PDF containing a simple bordered table and a blank page."""

    document = pymupdf.open()
    page = document.new_page(width=400, height=250)

    left, middle, right = 50, 200, 350
    top, row_boundary, bottom = 50, 100, 150

    page.draw_rect(
        pymupdf.Rect(left, top, right, bottom),
        color=(0, 0, 0),
        width=1,
    )
    page.draw_line(
        pymupdf.Point(middle, top),
        pymupdf.Point(middle, bottom),
        color=(0, 0, 0),
        width=1,
    )
    page.draw_line(
        pymupdf.Point(left, row_boundary),
        pymupdf.Point(right, row_boundary),
        color=(0, 0, 0),
        width=1,
    )

    page.insert_text((60, 80), "Item")
    page.insert_text((210, 80), "Quantity")
    page.insert_text((60, 130), "Widget")
    # The quantity cell for Widget is deliberately empty.

    document.new_page(width=400, height=250)
    document.save(path)
    document.close()


def test_extract_pdf_tables_preserves_rows_and_page_numbers(
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "quote_with_table.pdf"
    _create_pdf_with_table(pdf_path)

    tables_by_page = extract_pdf_tables(pdf_path)

    assert set(tables_by_page) == {1, 2}
    assert len(tables_by_page[1]) == 1
    assert tables_by_page[1][0].rows == [
        ["Item", "Quantity"],
        ["Widget", ""],
    ]
    assert tables_by_page[2] == []


def test_extract_pdf_tables_pads_rows_with_inconsistent_lengths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePage:
        def extract_tables(self) -> list[list[list[str | None]]]:
            return [[["Item", "Quantity"], ["Widget", None], ["Short"]]]

    class FakePdf:
        pages = [FakePage()]

        def __enter__(self) -> "FakePdf":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr(
        "backend.document_processing.table_extractor.pdfplumber.open",
        lambda _source: FakePdf(),
    )

    tables_by_page = extract_pdf_tables(tmp_path / "unused.pdf")

    assert tables_by_page[1][0].rows == [
        ["Item", "Quantity"],
        ["Widget", ""],
        ["Short", ""],
    ]


def test_extract_pdf_tables_raises_controlled_error_for_invalid_pdf(
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_bytes(b"this is not a PDF")

    with pytest.raises(TableExtractionError):
        extract_pdf_tables(pdf_path)