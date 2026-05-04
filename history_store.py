"""Persistent JSON-backed storage for per-PDF chat history."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Directory and file used to store history on disk.
DATA_DIR = Path(__file__).parent / "data"
HISTORY_FILE = DATA_DIR / "history.json"


def _ensure_data_dir() -> None:
    """Create the data directory if it does not already exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_raw() -> dict[str, Any]:
    """Load the raw history dictionary from disk.

    Returns:
        The parsed JSON content of the history file, or an empty dictionary if the file is missing.
    """
    _ensure_data_dir()
    if not HISTORY_FILE.exists():
        return {}
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_raw(data: dict[str, Any]) -> None:
    """Persist the raw history dictionary to disk as formatted JSON.

    Args:
        data: The history dictionary to serialize and write.
    """
    _ensure_data_dir()
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def list_pdfs() -> list[dict[str, Any]]:
    """Return a list of all stored PDF entries with their identifiers and filenames.

    Returns:
        A list of dictionaries, each containing 'pdf_id' and 'filename' keys.
    """
    data = _load_raw()
    return [
        {"pdf_id": pdf_id, "filename": info.get("filename", "Unknown")}
        for pdf_id, info in data.items()
    ]


def get_pdf_history(pdf_id: str) -> dict[str, Any] | None:
    """Retrieve the full history record for a specific PDF.

    Args:
        pdf_id: The unique identifier of the PDF.

    Returns:
        The history dictionary for the PDF, or None if it does not exist.
    """
    data = _load_raw()
    return data.get(pdf_id)


def save_pdf(pdf_id: str, filename: str, extracted_text: str) -> None:
    """Store or update a PDF's metadata and extracted text.

    If the PDF identifier already exists, its filename and text are updated while
    preserving the existing chat history.

    Args:
        pdf_id: Unique identifier for the PDF.
        filename: Original filename of the uploaded PDF.
        extracted_text: Text content extracted from the PDF.
    """
    data = _load_raw()
    if pdf_id not in data:
        data[pdf_id] = {
            "pdf_id": pdf_id,
            "filename": filename,
            "extracted_text": extracted_text,
            "chat": [],
        }
    else:
        data[pdf_id]["filename"] = filename
        data[pdf_id]["extracted_text"] = extracted_text
    _save_raw(data)


def add_message(pdf_id: str, role: str, content: str) -> None:
    """Append a chat message to a PDF's conversation history.

    The message is timestamped in UTC. If the PDF identifier is not found, the
    operation is silently skipped.

    Args:
        pdf_id: Unique identifier of the PDF.
        role: Message role, expected to be 'user' or 'assistant'.
        content: Text content of the message.
    """
    data = _load_raw()
    if pdf_id not in data:
        return
    entry = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    data[pdf_id]["chat"].append(entry)
    _save_raw(data)


def delete_pdf(pdf_id: str) -> None:
    """Remove a PDF and its entire chat history from persistent storage.

    Args:
        pdf_id: Unique identifier of the PDF to delete.
    """
    data = _load_raw()
    data.pop(pdf_id, None)
    _save_raw(data)
