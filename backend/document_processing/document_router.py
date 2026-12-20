"""Route supported documents through the appropriate extraction pipeline."""

from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from PIL import Image

from backend.document_processing.image_loader import (
    ImageLoadError,
    load_image_for_ocr,
)
from backend.document_processing.ocr_processor import (
    OCRProcessingError,
    process_image_with_ocr,
)
from backend.document_processing.pdf_loader import load_pdf
from backend.document_processing.schemas import (
    DocumentFormat,
    ExtractionMethod,
    ProcessedDocument,
    ProcessedPage,
    ProcessingStatus,
)
from backend.document_processing.table_extractor import (
    TableExtractionError,
    extract_pdf_tables,
)
from backend.document_processing.text_cleaner import clean_text


_IMAGE_FORMATS = {
    ".png": DocumentFormat.PNG,
    ".jpg": DocumentFormat.JPG,
    ".jpeg": DocumentFormat.JPEG,
}

# Pages with at least this much text and enough letters or digits are treated
# as having usable digital text and are not sent to OCR.
_MIN_TEXT_CHARACTERS = 20
_MIN_ALPHANUMERIC_CHARACTERS = 10
_PDF_RENDER_SCALE = 2


def _has_usable_digital_text(text: str) -> bool:
    """Decide whether a PDF page has enough embedded text to skip OCR."""

    stripped_text = text.strip()
    alphanumeric_count = sum(character.isalnum() for character in stripped_text)

    return (
        len(stripped_text) >= _MIN_TEXT_CHARACTERS
        and alphanumeric_count >= _MIN_ALPHANUMERIC_CHARACTERS
    )


def _process_pdf(source: Path) -> ProcessedDocument:
    """Extract PDF text and tables, using OCR on pages with little text."""

    result = load_pdf(source)
    if result.status == ProcessingStatus.FAILED:
        return result

    for page in result.pages:
        if _has_usable_digital_text(page.text):
            page.text = clean_text(page.text)

    try:
        tables_by_page = extract_pdf_tables(source)
        for page in result.pages:
            page.tables = tables_by_page.get(page.page_number, [])
    except TableExtractionError as exc:
        result.errors.append(str(exc))

    pages_needing_ocr = [
        page
        for page in result.pages
        if not _has_usable_digital_text(page.text)
    ]

    if pages_needing_ocr:
        try:
            with fitz.open(source) as pdf:
                for page_result in pages_needing_ocr:
                    try:
                        pdf_page = pdf.load_page(page_result.page_number - 1)
                        pixmap = pdf_page.get_pixmap(
                            matrix=fitz.Matrix(
                                _PDF_RENDER_SCALE,
                                _PDF_RENDER_SCALE,
                            ),
                            alpha=False,
                        )

                        image_bytes = pixmap.tobytes("png")
                        with Image.open(BytesIO(image_bytes)) as rendered_image:
                            rendered_image.load()
                            ocr_page = process_image_with_ocr(
                                rendered_image,
                                page_number=page_result.page_number,
                            )

                        digital_text = page_result.text.strip()
                        ocr_text = ocr_page.text.strip()

                        if ocr_text:
                            if digital_text:
                                page_result.text = clean_text(
                                    f"{digital_text}\n{ocr_text}"
                                )
                                page_result.extraction_method = (
                                    ExtractionMethod.MIXED
                                )
                            else:
                                page_result.text = clean_text(ocr_text)
                                page_result.extraction_method = (
                                    ExtractionMethod.OCR
                                )
                        else:
                            page_result.text = clean_text(digital_text)
                            if not digital_text:
                                page_result.extraction_method = (
                                    ExtractionMethod.NONE
                                )
                            result.warnings.append(
                                "OCR returned no text for page "
                                f"{page_result.page_number}."
                            )

                    except OCRProcessingError as exc:
                        result.errors.append(str(exc))
                    except Exception as exc:
                        result.errors.append(
                            "Could not render or process PDF page "
                            f"{page_result.page_number} for OCR: {exc}"
                        )

        except Exception as exc:
            result.errors.append(
                f"Could not open PDF for OCR rendering: {exc}"
            )

    if result.total_pages == 0:
        result.warnings.append("The PDF contains no pages.")

    result.status = (
        ProcessingStatus.PARTIAL
        if result.errors or result.warnings
        else ProcessingStatus.SUCCESS
    )
    return result


def _process_image(
    source: Path,
    document_format: DocumentFormat,
) -> ProcessedDocument:
    """Load and OCR a supported image document."""

    try:
        image = load_image_for_ocr(source)
    except ImageLoadError as exc:
        return ProcessedDocument(
            filename=source.name,
            document_format=document_format,
            total_pages=0,
            status=ProcessingStatus.FAILED,
            errors=[str(exc)],
        )

    try:
        page = process_image_with_ocr(image, page_number=1)
    except OCRProcessingError as exc:
        return ProcessedDocument(
            filename=source.name,
            document_format=document_format,
            total_pages=1,
            status=ProcessingStatus.FAILED,
            pages=[
                ProcessedPage(
                    page_number=1,
                    extraction_method=ExtractionMethod.NONE,
                )
            ],
            errors=[str(exc)],
        )

    page.text = clean_text(page.text)
    warnings: list[str] = []

    if not page.text:
        warnings.append("OCR returned no text for the image.")

    return ProcessedDocument(
        filename=source.name,
        document_format=document_format,
        total_pages=1,
        status=(
            ProcessingStatus.PARTIAL
            if warnings
            else ProcessingStatus.SUCCESS
        ),
        pages=[page],
        warnings=warnings,
    )


def process_document(file_path: str | Path) -> ProcessedDocument:
    """Process a supported PDF or image and return a standard result."""

    source = Path(file_path)
    suffix = source.suffix.lower()

    if suffix == ".pdf":
        return _process_pdf(source)

    document_format = _IMAGE_FORMATS.get(suffix)
    if document_format is not None:
        return _process_image(source, document_format)

    return ProcessedDocument(
        filename=source.name or str(file_path),
        document_format=DocumentFormat.UNKNOWN,
        total_pages=0,
        status=ProcessingStatus.FAILED,
        errors=[
            f"Unsupported document format '{suffix or 'unknown'}'. "
            "Supported formats are PDF, PNG, JPG, and JPEG."
        ],
    )