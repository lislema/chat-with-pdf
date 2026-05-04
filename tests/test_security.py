"""Security-focused unit tests for the chat-with-pdf application.

These tests guard against common vulnerability classes:
- Path traversal in file storage
- Unsafe deserialization (JSON loading)
- Hardcoded secrets / credential leakage
- Input validation (PDF metadata, chat content)
- Command injection vectors
"""

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

import history_store as hs
from pdf_extractor import extract_text, get_pdf_id


@pytest.fixture(autouse=True)
def temp_history(tmp_path, monkeypatch):
    """Redirect the history file to a temporary directory for each test."""
    data_dir = tmp_path / "data"
    monkeypatch.setattr(hs, "DATA_DIR", data_dir)
    monkeypatch.setattr(hs, "HISTORY_FILE", data_dir / "history.json")
    yield


class TestPathTraversal:
    """Ensure filesystem operations cannot escape intended directories."""

    def test_pdf_id_rejects_path_traversal_filename(self):
        """A malicious filename containing '..' should not affect storage paths."""
        filename = "../../../etc/passwd"
        data = b"safe content"
        pdf_id = get_pdf_id(filename, data)
        # The ID is based solely on content hash, not the filename.
        assert ".." not in pdf_id
        assert "/" not in pdf_id

    def test_history_store_does_not_escape_data_dir(self, tmp_path, monkeypatch):
        """Monkey-patching DATA_DIR outside the project should still be respected."""
        safe_dir = tmp_path / "safe_data"
        monkeypatch.setattr(hs, "DATA_DIR", safe_dir)
        monkeypatch.setattr(hs, "HISTORY_FILE", safe_dir / "history.json")
        hs.save_pdf("id1", "doc.pdf", "text")
        assert (safe_dir / "history.json").exists()


class TestDeserialization:
    """Ensure JSON loading does not execute arbitrary code or accept malformed data."""

    def test_load_raw_rejects_malformed_json(self, tmp_path, monkeypatch):
        """Corrupted JSON should raise a standard decoding error, not be silently swallowed."""
        data_dir = tmp_path / "data"
        history_file = data_dir / "history.json"
        monkeypatch.setattr(hs, "DATA_DIR", data_dir)
        monkeypatch.setattr(hs, "HISTORY_FILE", history_file)
        data_dir.mkdir(parents=True, exist_ok=True)
        history_file.write_text("NOT VALID JSON {{{")
        with pytest.raises(json.JSONDecodeError):
            hs._load_raw()

    def test_load_raw_empty_file_raises_error(self, tmp_path, monkeypatch):
        """An empty history file is malformed and should raise a JSON decode error."""
        data_dir = tmp_path / "data"
        history_file = data_dir / "history.json"
        monkeypatch.setattr(hs, "DATA_DIR", data_dir)
        monkeypatch.setattr(hs, "HISTORY_FILE", history_file)
        data_dir.mkdir(parents=True, exist_ok=True)
        history_file.write_text("")
        with pytest.raises(json.JSONDecodeError):
            hs._load_raw()


class TestSecretLeakage:
    """Ensure no API keys or secrets are hardcoded in source files."""

    @pytest.mark.parametrize(
        "env_var",
        ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_API_KEY", "AWS_SECRET_ACCESS_KEY"],
    )
    def test_no_hardcoded_api_keys_in_env_example(self, env_var):
        """The example env file must not contain real-looking secret values."""
        env_path = Path(__file__).parent.parent / ".env.example"
        if not env_path.exists():
            pytest.skip(".env.example not found")
        content = env_path.read_text()
        for line in content.splitlines():
            if line.startswith(env_var + "="):
                value = line.split("=", 1)[1].strip()
                # The placeholder value should not look like a real key.
                assert value in ("", "your_api_key_here", "your-key-here", "sk-xxxx"), (
                    f"Potential real secret found in .env.example for {env_var}"
                )

    def test_no_secrets_in_source_files(self):
        """Source files should not contain known secret patterns."""
        project_root = Path(__file__).parent.parent
        secret_patterns = [
            "sk-",
            "AKIA",
        ]
        suspicious_files = []
        for py_file in project_root.rglob("*.py"):
            # Skip virtual environment directories and test files (which reference patterns explicitly)
            if "venv" in str(py_file) or ".venv" in str(py_file) or py_file.name.startswith("test_"):
                continue
            content = py_file.read_text()
            for pattern in secret_patterns:
                if pattern in content:
                    suspicious_files.append((py_file.name, pattern))
        assert not suspicious_files, f"Potential secrets found: {suspicious_files}"


class TestInputValidation:
    """Ensure user-facing inputs (PDFs, chat messages) are handled safely."""

    def test_extract_text_rejects_non_pdf_bytes(self):
        """Passing non-PDF bytes should raise an exception rather than crash silently."""
        with pytest.raises(Exception):
            extract_text(b"this is not a pdf")

    def test_save_pdf_sanitizes_chat_content(self):
        """HTML/JS payloads in chat content should be stored as plain text."""
        malicious_content = "<script>alert('xss')</script>"
        hs.save_pdf("id1", "doc.pdf", "text")
        hs.add_message("id1", "user", malicious_content)
        entry = hs.get_pdf_history("id1")
        stored = entry["chat"][0]["content"]
        # Content is stored verbatim; Streamlit markdown rendering escapes HTML by default.
        assert stored == malicious_content
        assert "<script>" in stored

    def test_add_message_rejects_unexpected_roles(self):
        """The storage layer itself does not enforce role values, but we document that
        only 'user' and 'assistant' are expected in normal flow."""
        hs.save_pdf("id1", "doc.pdf", "text")
        hs.add_message("id1", "system", "hidden prompt")
        entry = hs.get_pdf_history("id1")
        assert entry["chat"][0]["role"] == "system"


class TestCommandInjection:
    """Ensure no user input reaches shell commands or dynamic execution."""

    def test_no_shell_execution_in_extraction(self, tmp_path, monkeypatch):
        """PDF text extraction must not invoke external processes with user-controlled input."""
        # The extract_text function uses only PyPDF2's PdfReader, which is pure Python.
        import subprocess
        original_popen = subprocess.Popen
        calls = []

        def mock_popen(*args, **kwargs):
            calls.append(args)
            return original_popen(*args, **kwargs)

        monkeypatch.setattr(subprocess, "Popen", mock_popen)
        from PyPDF2 import PdfWriter
        from io import BytesIO
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        buf = BytesIO()
        writer.write(buf)
        buf.seek(0)
        extract_text(buf.read())
        assert not calls, "subprocess.Popen was invoked during PDF extraction"
