"""Document extraction module (PyMuPDF, python-docx, PaddleOCR fallback)."""

from app.modules.document_extraction.extractors import MultiFormatDocumentExtractor
from app.modules.document_extraction.interfaces import DocumentExtractor, OCRProvider
from app.modules.document_extraction.ocr import PaddleOCRProvider
from app.modules.document_extraction.schemas import (
    ExtractedDocument,
    ExtractedTable,
    LayoutBlock,
)

__all__ = [
    "DocumentExtractor",
    "ExtractedDocument",
    "ExtractedTable",
    "LayoutBlock",
    "MultiFormatDocumentExtractor",
    "OCRProvider",
    "PaddleOCRProvider",
]
