"""Unit tests for the Streamlit app module.

These tests mock Streamlit, Ollama, and the helper modules so the top-level UI
code in app.py can be imported and exercised without launching a browser.
"""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def _clean_modules():
    """Remove cached imports so each test gets a fresh app module."""
    for mod_name in list(sys.modules.keys()):
        if mod_name in ("app", "history_store", "pdf_extractor"):
            del sys.modules[mod_name]


class AttrDict(dict):
    """Dict subclass that supports attribute-style access for Streamlit session_state mocks."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):
        self[name] = value

    def __delattr__(self, name):
        try:
            del self[name]
        except KeyError:
            raise AttributeError(name)


@pytest.fixture
def app_module():
    """Import the app module with all external dependencies mocked.

    Yields:
        A tuple of (app_module, streamlit_mock) for the test to inspect.
    """
    _clean_modules()

    # Cache original modules so they can be restored after the test.
    original_history_store = sys.modules.get("history_store")
    original_pdf_extractor = sys.modules.get("pdf_extractor")

    # Mock Streamlit UI primitives.
    st_mock = MagicMock()
    st_mock.session_state = AttrDict(current_pdf_id="dummy-id")
    st_mock.file_uploader.return_value = None
    st_mock.columns.return_value = [MagicMock(), MagicMock()]
    sys.modules["streamlit"] = st_mock
    sys.modules["ollama"] = MagicMock()

    # Mock history_store with deterministic return values.
    history_store_ns = SimpleNamespace(
        add_message=MagicMock(),
        delete_pdf=MagicMock(),
        get_pdf_history=MagicMock(
            return_value={
                "filename": "dummy.pdf",
                "extracted_text": "dummy text",
                "chat": [],
            }
        ),
        list_pdfs=MagicMock(return_value=[]),
        save_pdf=MagicMock(),
    )
    sys.modules["history_store"] = history_store_ns

    # Mock pdf_extractor with deterministic return values.
    pdf_extractor_ns = SimpleNamespace(
        extract_text=MagicMock(return_value="extracted"),
        get_pdf_id=MagicMock(return_value="pdf123"),
        maybe_truncate=MagicMock(return_value="truncated"),
    )
    sys.modules["pdf_extractor"] = pdf_extractor_ns

    with patch.dict("os.environ", {"OLLAMA_MODEL": "test-model"}):
        import app as mod

    yield mod, st_mock

    # Restore original modules so subsequent tests see the real implementations.
    _clean_modules()
    if original_history_store is not None:
        sys.modules["history_store"] = original_history_store
    if original_pdf_extractor is not None:
        sys.modules["pdf_extractor"] = original_pdf_extractor


def test_model_env_override(app_module):
    """The app should read the OLLAMA_MODEL environment variable."""
    mod, _ = app_module
    assert mod.MODEL == "test-model"


def test_select_pdf_sets_session_state(app_module):
    """select_pdf should update the active PDF identifier and trigger a rerun."""
    mod, st_mock = app_module
    st_mock.rerun.reset_mock()
    st_mock.session_state.current_pdf_id = None
    mod.select_pdf("abc123")
    assert st_mock.session_state.current_pdf_id == "abc123"
    st_mock.rerun.assert_called_once()
