"""Streamlit application for chatting with PDF documents using a local LLM via Ollama."""

import os

import ollama
import streamlit as st
from dotenv import load_dotenv

from history_store import (
    add_message,
    delete_pdf,
    get_pdf_history,
    list_pdfs,
    save_pdf,
)
from pdf_extractor import extract_text, get_pdf_id, maybe_truncate

# Load environment variables from a .env file if present.
load_dotenv()

st.set_page_config(page_title="Chat with PDF", layout="wide")

# Determine the Ollama model to use. Defaults to 'llama3.2' if not configured.
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Initialise session state for the currently selected PDF.
if "current_pdf_id" not in st.session_state:
    st.session_state.current_pdf_id = None


def select_pdf(pdf_id: str):
    """Switch the active PDF in the session state and refresh the app."""
    st.session_state.current_pdf_id = pdf_id
    st.rerun()


def remove_pdf(pdf_id: str):
    """Delete a PDF from storage and clear it from the session if active."""
    delete_pdf(pdf_id)
    if st.session_state.current_pdf_id == pdf_id:
        st.session_state.current_pdf_id = None
    st.rerun()


def rerun_query(pdf_id: str, query: str):
    """Queue a past query for re-execution against its original PDF."""
    st.session_state.rerun_query = query
    st.session_state.current_pdf_id = pdf_id
    st.rerun()


# Sidebar: PDF upload and history navigation.
with st.sidebar:
    st.title("PDFs")
    uploaded = st.file_uploader("Upload PDF", type=["pdf"])
    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        pdf_id = get_pdf_id(uploaded.name, file_bytes)
        # Only process the upload if it is a different file than the current one.
        if pdf_id != st.session_state.current_pdf_id:
            with st.spinner("Extracting text..."):
                text = extract_text(file_bytes)
                text = maybe_truncate(text)
                save_pdf(pdf_id, uploaded.name, text)
            st.session_state.current_pdf_id = pdf_id
            st.rerun()

    st.divider()
    st.subheader("History")
    pdfs = list_pdfs()
    for pdf in pdfs:
        col1, col2 = st.columns([4, 1])
        with col1:
            if st.button(pdf["filename"], key=f"select_{pdf['pdf_id']}", use_container_width=True):
                select_pdf(pdf["pdf_id"])
        with col2:
            if st.button("Del", key=f"del_{pdf['pdf_id']}"):
                remove_pdf(pdf["pdf_id"])

# Retrieve the active PDF's history.
pdf_id = st.session_state.current_pdf_id
pdf_data = get_pdf_history(pdf_id) if pdf_id else None

# If no PDF is active, show the welcome screen and halt execution.
if pdf_data is None:
    st.title("Chat with PDF")
    st.info("Upload a PDF from the sidebar to get started.")
    st.stop()

st.title(f"Chat: {pdf_data['filename']}")

# Render the existing conversation thread.
for msg in pdf_data.get("chat", []):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "user":
            ts = msg.get("timestamp", "")
            if ts:
                st.caption(f"{ts[:19]}")
            # Provide a rerun button for each user query.
            if st.button("Rerun", key=f"rerun_{msg['timestamp']}"):
                rerun_query(pdf_id, msg["content"])

# Determine the incoming query: either a rerun request or fresh user input.
query = None
if "rerun_query" in st.session_state:
    query = st.session_state.pop("rerun_query")
else:
    query = st.chat_input("Ask a question about this PDF...")

if query:
    # Persist the user message.
    add_message(pdf_id, "user", query)
    with st.chat_message("user"):
        st.markdown(query)

    # Build the message list for the LLM, injecting the PDF content as a system message.
    messages = [
        {"role": m["role"], "content": m["content"]}
        for m in pdf_data.get("chat", [])
        if m["role"] in ("user", "assistant")
    ]
    system_text = (
        "You are a helpful assistant. Use the following PDF content to answer the user's questions.\n\n"
        f"--- PDF CONTENT ---\n{pdf_data['extracted_text']}"
    )
    messages.insert(0, {"role": "system", "content": system_text})

    # Stream the assistant response from the local Ollama model.
    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        try:
            stream = ollama.chat(model=MODEL, messages=messages, stream=True)
            for chunk in stream:
                text = chunk["message"]["content"]
                full_response += text
                placeholder.markdown(full_response + "█")
            placeholder.markdown(full_response)
        except Exception as e:
            placeholder.error(f"Ollama error: {e}")
            full_response = f"Error: {e}"

    # Persist the assistant response and refresh the UI.
    add_message(pdf_id, "assistant", full_response)
    st.rerun()
