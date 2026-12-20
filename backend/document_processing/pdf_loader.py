"""Page-by-page text and metadata extraction for PDF documents."""

from pathlib import Path

import pymupdf as fitz

from backend.document_processing.schemas import (
    DocumentFormat,
    ExtractionMethod,
    ProcessedDocument,
    ProcessedPage,
    ProcessingStatus,
)


def load_pdf(file_path: str | Path) -> ProcessedDocument:
    """Extract digitally available text and metadata from a PDF.

    Pages with no extractable text are kept in the result with the ``none``
    extraction method so a later routing step can decide whether to use OCR.
    Tables are handled separately by the table-extraction component.
    """

    source = Path(file_path)
    filename = source.name
    pages: list[ProcessedPage] = []
    errors: list[str] = []
    metadata: dict[str, str] = {}

    try:
        with fitz.open(source) as pdf:
            total_pages = pdf.page_count
            metadata = {
                key: value
                for key, value in (pdf.metadata or {}).items()
                if isinstance(value, str) and value
            }

            for page_index in range(total_pages):
                page_number = page_index + 1

                try:
                    pdf_page = pdf.load_page(page_index)
                    text = pdf_page.get_text("text")
                    method = (
                        ExtractionMethod.PDF_TEXT
                        if text.strip()
                        else ExtractionMethod.NONE
                    )
                    pages.append(
                        ProcessedPage(
                            page_number=page_number,
                            text=text,
                            extraction_method=method,
                        )
                    )
                except Exception as exc:
                    errors.append(
                        f"Page {page_number} text extraction failed: {exc}"
                    )
                    pages.append(
                        ProcessedPage(
                            page_number=page_number,
                            extraction_method=ExtractionMethod.NONE,
                        )
                    )

    except Exception as exc:
        return ProcessedDocument(
            filename=filename,
            document_format=DocumentFormat.PDF,
            total_pages=0,
            status=ProcessingStatus.FAILED,
            errors=[f"Could not read PDF: {exc}"],
        )

    status = ProcessingStatus.PARTIAL if errors else ProcessingStatus.SUCCESS

    return ProcessedDocument(
        filename=filename,
        document_format=DocumentFormat.PDF,
        total_pages=total_pages,
        status=status,
        pages=pages,
        metadata=metadata,
        errors=errors,
    )