# Chat with PDF

A lightweight **Streamlit** application that lets you upload PDF documents, extract their text, and chat with them using a local LLM via **Ollama**. Each PDF gets its own isolated conversation history, and you can rerun any past query at any time.

## Features

- **PDF Upload & Text Extraction** — Drag-and-drop a PDF; its text is extracted and stored automatically.
- **Per-PDF Chat History** — Every document gets its own chat thread. Switch between documents via the sidebar.
- **Rerun Past Queries** — Each user message has a **Rerun** button to re-execute it against the same PDF.
- **Local LLM via Ollama** — No cloud API keys or quotas required. Runs entirely on your machine.
- **Persistent JSON Storage** — Chat history survives between restarts.
- **Unit Tested** — Pytest coverage for core extraction, storage, and UI logic.
- **Security Hardened** — Bandit, pip-audit, and custom security tests running in CI.

## Project Structure

```
chat-with-pdf/
├── app.py                 # Streamlit UI and Ollama integration
├── pdf_extractor.py       # PDF text extraction and truncation
├── history_store.py       # JSON-backed per-PDF chat history
├── requirements.txt       # Python dependencies
├── .env.example           # Example environment variables
├── .bandit                # Bandit security linter config
├── .github/
│   └── workflows/
│       └── security.yml   # GitHub Actions CI (tests + security scans)
├── tests/
│   ├── test_app.py
│   ├── test_pdf_extractor.py
│   ├── test_history_store.py
│   └── test_security.py   # Security-focused unit tests
├── data/                  # Auto-created JSON history store
└── README.md              # This file
```

## Prerequisites

- **Python 3.10+**
- **Ollama** installed and running ([ollama.com](https://ollama.com))
- A local model pulled, e.g.:
  ```bash
  ollama pull llama3.2
  ```

## Installation

1. **Clone or navigate to the project:**
   ```bash
   cd /Users/markantonylisle/DEV/chat-with-pdf
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. *(Optional)* **Choose a different Ollama model:**
   ```bash
   cp .env.example .env
   # Edit .env and set OLLAMA_MODEL=your-model-name
   ```
   If `.env` is absent, the app defaults to `llama3.2`.

## Running the App

Ensure Ollama is running:

```bash
ollama serve
```

Then, in a separate terminal:

```bash
streamlit run app.py
```

Your browser should open automatically at `http://localhost:8501`.

## Usage

1. **Upload a PDF** via the sidebar.
2. **Ask questions** in the chat input box.
3. **View history** — previously uploaded PDFs appear in the sidebar; click any to switch back.
4. **Rerun queries** — next to each of your past questions, click **Rerun** to ask it again.
5. **Delete a PDF** — click **Del** in the sidebar to remove it and its history.

## Running Tests

```bash
source venv/bin/activate
python -m pytest tests/ -v
```

All 21 tests should pass in under a second.

## Continuous Integration

Every push and pull request automatically triggers four parallel GitHub Actions jobs:

1. **Unit Tests** — `pytest` for `app`, `pdf_extractor`, and `history_store`
2. **Security Tests** — `pytest` for `test_security.py`
3. **Bandit** — static Python security lint
4. **pip-audit** — dependency vulnerability scan

Reports are uploaded as artifacts and the weekly cron schedule catches newly disclosed CVEs.

## Environment Variables

| Variable        | Default      | Description                          |
|-----------------|--------------|--------------------------------------|
| `OLLAMA_MODEL`  | `llama3.2`   | Name of the Ollama model to use      |

## License

MIT — use, modify, and distribute freely.
