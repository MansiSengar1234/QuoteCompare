"""Pydantic models for document-processing results.

These models describe the content read from a document. They are separate
from any future schema that extracts or validates quotation business fields.
"""

from enum import StrEnum
from typing import Any #Any is a Python type hint. It means that a variable can contain any Python data type.

from pydantic import BaseModel, ConfigDict, Field


class DocumentFormat(StrEnum): #It inherits from StrEnum
    """Supported input document formats."""

    PDF = "pdf"
    PNG = "png"
    JPG = "jpg"
    JPEG = "jpeg"
    UNKNOWN = "unknown"


class ProcessingStatus(StrEnum):
    """Overall result of processing a document."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class ExtractionMethod(StrEnum):
    """Method used to extract text from a page."""

    PDF_TEXT = "pdf_text"
    OCR = "ocr"
    MIXED = "mixed"
    NONE = "none"


class ExtractedTable(BaseModel):
    """A table extracted from a document page."""

    model_config = ConfigDict(extra="forbid") #forbid - Reject unexpected fields

    rows: list[list[str]] = Field(
        default_factory=list,
        description="Table contents represented as rows of cell values.",
    )


class ProcessedPage(BaseModel):
    """Extracted content and metadata for one page."""

    model_config = ConfigDict(extra="forbid") 
    page_number: int = Field(ge=1) #greater than or equal to 1
    text: str = ""
    tables: list[ExtractedTable] = Field(default_factory=list)
    extraction_method: ExtractionMethod = ExtractionMethod.NONE


class ProcessedDocument(BaseModel):
    """Standardized result returned by the document-processing engine."""

    model_config = ConfigDict(extra="forbid")

    filename: str
    document_format: DocumentFormat
    total_pages: int = Field(ge=0)
    status: ProcessingStatus
    pages: list[ProcessedPage] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Available source-document metadata, such as PDF properties.",
    )
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)