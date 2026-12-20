"""OCR processing for prepared document images."""

from PIL import Image
import pytesseract

from backend.document_processing.schemas import (
    ExtractionMethod,
    ProcessedPage,
)
from core.config import settings


class OCRProcessingError(Exception):
    """Raised when Tesseract cannot process an image."""


# Use the configured executable path when one has been provided.
if settings.tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


def process_image_with_ocr(
    image: Image.Image,
    page_number: int,
) -> ProcessedPage:
    """Extract text from a prepared image and return it as a page result.

    The caller prepares the image with the image loader or renders a PDF page
    to an image before calling this function.
    """

    try:
        text = pytesseract.image_to_string(
            image,
            lang=settings.ocr_language,
        )
    except (
        pytesseract.pytesseract.TesseractNotFoundError,
        pytesseract.pytesseract.TesseractError,
        OSError,
        RuntimeError,
    ) as exc:
        raise OCRProcessingError(
            f"OCR failed for page {page_number}: {exc}"
        ) from exc

    return ProcessedPage(
        page_number=page_number,
        text=text,
        extraction_method=ExtractionMethod.OCR,
    )