"""Unit tests for the pdf_extractor module."""

import hashlib

import pytest
from PyPDF2 import PdfWriter
from pdf_extractor import extract_text, get_pdf_id, maybe_truncate


@pytest.fixture
def sample_pdf_bytes():
    """Create a minimal in-memory PDF with a single blank page for testing."""
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    from io import BytesIO
    buf = BytesIO()
    writer.write(buf)
    buf.seek(0)
    return buf.read()


def test_extract_text_empty_pdf(sample_pdf_bytes):
    """Ensure extract_text returns a string even for a blank page PDF."""
    text = extract_text(sample_pdf_bytes)
    assert isinstance(text, str)


def test_get_pdf_id_is_consistent():
    """Verify that get_pdf_id produces a stable MD5-based identifier."""
    data = b"hello world"
    expected = hashlib.md5(data, usedforsecurity=False).hexdigest()[:12]
    assert get_pdf_id("doc.pdf", data) == expected
    assert get_pdf_id("doc.pdf", data) == expected


def test_maybe_truncate_short_text():
    """Confirm that short text is returned unchanged."""
    text = "short"
    assert maybe_truncate(text) == text


def test_maybe_truncate_long_text():
    """Confirm that oversized text is truncated and a notice is appended."""
    text = "a" * 200_000
    truncated = maybe_truncate(text)
    assert truncated.endswith("[Content truncated due to length]")
    assert len(truncated) < len(text)
