"""Table extraction from PDF documents using pdfplumber."""

from pathlib import Path

import pdfplumber

from backend.document_processing.schemas import ExtractedTable


class TableExtractionError(Exception):
    """Raised when a PDF cannot be processed for table extraction."""


def extract_pdf_tables(
    file_path: str | Path,
) -> dict[int, list[ExtractedTable]]:
    """Extract tables from each PDF page.

    Returns a mapping from one-based page numbers to that page's tables.
    Pages without tables are included with an empty list.
    """

    source = Path(file_path)
    tables_by_page: dict[int, list[ExtractedTable]] = {}

    try:
        with pdfplumber.open(source) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                page_tables: list[ExtractedTable] = []

                for raw_table in page.extract_tables() or []:
                    if not raw_table:
                        continue

                    rows = [
                        [
                            cell.strip() if cell is not None else ""
                            for cell in row
                        ]
                        for row in raw_table
                    ]

                    column_count = max(
                        (len(row) for row in rows),
                        default=0,
                    )
                    if column_count == 0:
                        continue

                    # Pad short rows so every row has the same number of cells.
                    normalized_rows = [
                        row + [""] * (column_count - len(row))
                        for row in rows
                    ]

                    page_tables.append(
                        ExtractedTable(rows=normalized_rows)
                    )

                tables_by_page[page_number] = page_tables

    except Exception as exc:
        raise TableExtractionError(
            f"Could not extract tables from '{source.name}': {exc}"
        ) from exc

    return tables_by_page