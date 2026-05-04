"""Utilities for extracting text from PDF files and generating document identifiers."""

import hashlib
import io

import PyPDF2


def extract_text(file_bytes: bytes) -> str:
    """Extract text from a PDF provided as raw bytes.

    Args:
        file_bytes: The raw binary content of a PDF file.

    Returns:
        A single string containing all extracted text pages separated by two newlines.
    """
    reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n\n".join(pages)


def maybe_truncate(text: str, max_chars: int = 180_000) -> str:
    """Truncate text if it exceeds the maximum allowed character count.

    Args:
        text: The full extracted PDF text.
        max_chars: Maximum number of characters to retain before truncation.

    Returns:
        The original text if within bounds, otherwise a truncated version with a notice appended.
    """
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[Content truncated due to length]"


def get_pdf_id(filename: str, file_bytes: bytes) -> str:
    """Generate a short deterministic identifier for a PDF based on its content.

    Args:
        filename: The original filename (included for interface consistency but not used in hashing).
        file_bytes: The raw binary content of the PDF file.

    Returns:
        A 12-character hexadecimal MD5 digest of the file content.
    """
    # MD5 is used here solely as a fast content fingerprint for deduplication,
    # not for any cryptographic security purpose.
    return hashlib.md5(file_bytes, usedforsecurity=False).hexdigest()[:12]
