from __future__ import annotations

import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.components import (
    document_edit_form,
    render_document_metrics,
    render_status,
    render_warnings,
)


client = st.session_state.api_client
st.write(
    "Upload an invoice or receipt to extract financial data, validate totals, "
    "and route uncertain fields for review."
)

uploaded = st.file_uploader(
    "Choose a PDF or image",
    type=["pdf", "png", "jpg", "jpeg"],
    help="Maximum upload size is controlled by the backend configuration.",
)
if uploaded:
    preview, actions = st.columns([2, 1], vertical_alignment="top")
    with preview:
        with st.container(border=True):
            st.markdown("**Document preview**")
            if uploaded.type.startswith("image/"):
                st.image(uploaded.getvalue(), width="stretch")
            else:
                st.caption(f"{uploaded.name} - {len(uploaded.getvalue()) / 1024:.1f} KB")
                st.pdf(uploaded.getvalue(), height=520)
    with actions:
        with st.container(border=True):
            st.markdown("**Document intelligence**")
            st.caption("OCR, field extraction, validation, and confidence scoring run together.")
            if st.button(
                "Run extraction",
                type="primary",
                icon=":material/document_scanner:",
                width="stretch",
            ):
                try:
                    with st.spinner("Processing document..."):
                        st.session_state.upload_document = client.upload(
                            uploaded.name,
                            uploaded.type or "application/octet-stream",
                            uploaded.getvalue(),
                        )
                    st.toast("Extraction complete", icon=":material/check_circle:")
                except APIClientError as error:
                    st.error(str(error), icon=":material/error:")

document = st.session_state.get("upload_document")
if document:
    st.subheader("Extraction summary")
    render_status(document.get("status", "needs_review"))
    render_document_metrics(document)
    render_warnings(document.get("warnings", []))
    if st.button(
        "Re-run extraction",
        icon=":material/refresh:",
        help="Run the current local OCR and optional NVIDIA AI analysis again.",
    ):
        try:
            with st.spinner("Reprocessing document..."):
                st.session_state.upload_document = client.reprocess_document(document["id"])
            st.toast("Extraction refreshed", icon=":material/check_circle:")
            st.rerun()
        except APIClientError as error:
            st.error(str(error), icon=":material/error:")
    payload = document_edit_form(document, key_prefix=f"upload_{document['id']}")
    if payload:
        try:
            st.session_state.upload_document = client.update_document(document["id"], payload)
            st.toast("Corrected result saved", icon=":material/save:")
            st.rerun()
        except APIClientError as error:
            st.error(str(error), icon=":material/error:")
