"""Unit tests for the history_store module using temporary JSON storage."""

from pathlib import Path

import pytest

import history_store as hs


@pytest.fixture(autouse=True)
def temp_history(tmp_path, monkeypatch):
    """Redirect the history file to a temporary directory for each test."""
    data_dir = tmp_path / "data"
    monkeypatch.setattr(hs, "DATA_DIR", data_dir)
    monkeypatch.setattr(hs, "HISTORY_FILE", data_dir / "history.json")
    yield


def test_save_pdf_creates_entry():
    """Saving a new PDF should create a record with the correct metadata and an empty chat list."""
    hs.save_pdf("id1", "doc.pdf", "some text")
    entry = hs.get_pdf_history("id1")
    assert entry is not None
    assert entry["filename"] == "doc.pdf"
    assert entry["extracted_text"] == "some text"
    assert entry["chat"] == []


def test_add_message_appends():
    """Adding messages should append them in order to the chat list."""
    hs.save_pdf("id1", "doc.pdf", "text")
    hs.add_message("id1", "user", "hello")
    hs.add_message("id1", "assistant", "hi")
    entry = hs.get_pdf_history("id1")
    assert len(entry["chat"]) == 2
    assert entry["chat"][0]["role"] == "user"
    assert entry["chat"][1]["role"] == "assistant"


def test_add_message_missing_pdf():
    """Adding a message to a nonexistent PDF should silently do nothing."""
    hs.add_message("missing", "user", "hello")
    assert hs.get_pdf_history("missing") is None


def test_list_pdfs():
    """list_pdfs should return every stored PDF with its identifier and filename."""
    hs.save_pdf("a", "a.pdf", "text a")
    hs.save_pdf("b", "b.pdf", "text b")
    pdfs = hs.list_pdfs()
    assert len(pdfs) == 2
    ids = {p["pdf_id"] for p in pdfs}
    assert ids == {"a", "b"}


def test_delete_pdf():
    """Deleting a PDF should remove it completely from storage."""
    hs.save_pdf("id1", "doc.pdf", "text")
    hs.delete_pdf("id1")
    assert hs.get_pdf_history("id1") is None
    assert hs.list_pdfs() == []


def test_save_pdf_updates_existing():
    """Re-saving a PDF with the same identifier should update its filename and text."""
    hs.save_pdf("id1", "old.pdf", "old text")
    hs.save_pdf("id1", "new.pdf", "new text")
    entry = hs.get_pdf_history("id1")
    assert entry["filename"] == "new.pdf"
    assert entry["extracted_text"] == "new text"
