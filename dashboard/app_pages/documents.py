from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.components import (
    document_edit_form,
    render_document_metrics,
    render_status,
    render_warnings,
)


client = st.session_state.api_client
with st.container(border=True):
    st.markdown("**Find processed documents**")
    filter_columns = st.columns(4, vertical_alignment="bottom")
    with filter_columns[0]:
        search = st.text_input("Search", placeholder="Vendor, invoice number, filename")
    with filter_columns[1]:
        document_type = st.selectbox("Document type", ["All", "invoice", "receipt", "unknown"])
    with filter_columns[2]:
        status = st.selectbox("Status", ["All", "processed", "needs_review", "failed"])
    with filter_columns[3]:
        minimum_confidence = st.slider("Minimum confidence", 0.0, 1.0, 0.0, 0.05)
    date_range = st.date_input(
        "Document date range",
        value=(),
        help="Leave empty to include all document dates.",
    )

date_from = date_range[0].isoformat() if len(date_range) == 2 else None
date_to = date_range[1].isoformat() if len(date_range) == 2 else None

try:
    response = client.list_documents(
        {
            "search": search,
            "document_type": None if document_type == "All" else document_type,
            "status": None if status == "All" else status,
            "min_confidence": minimum_confidence or None,
            "date_from": date_from,
            "date_to": date_to,
            "limit": 200,
        }
    )
except APIClientError as error:
    st.error(str(error), icon=":material/error:")
    st.stop()

documents = response["items"]
st.caption(f"{response['total']} document(s) match the current filters")
if not documents:
    st.info("No documents found. Upload a document to begin.", icon=":material/inbox:")
    st.stop()

frame = pd.DataFrame(documents)
display_columns = [
    "id",
    "vendor_name",
    "invoice_number",
    "document_type",
    "invoice_date",
    "currency",
    "total",
    "confidence_score",
    "status",
]
event = st.dataframe(
    frame[display_columns],
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    column_config={
        "id": st.column_config.NumberColumn("ID"),
        "vendor_name": st.column_config.TextColumn("Vendor", pinned=True),
        "invoice_number": st.column_config.TextColumn("Invoice number"),
        "document_type": st.column_config.TextColumn("Type"),
        "invoice_date": st.column_config.DateColumn("Document date"),
        "currency": st.column_config.TextColumn("Currency"),
        "total": st.column_config.NumberColumn("Total", format="%.2f"),
        "confidence_score": st.column_config.ProgressColumn(
            "Confidence",
            min_value=0,
            max_value=1,
            format="percent",
        ),
        "status": st.column_config.TextColumn("Status"),
    },
)
if event.selection.rows:
    st.session_state.selected_document_id = int(frame.iloc[event.selection.rows[0]]["id"])

document_id = st.session_state.get("selected_document_id")
if document_id:
    try:
        document = client.get_document(document_id)
    except APIClientError as error:
        st.error(str(error), icon=":material/error:")
        st.stop()
    st.subheader("Document review")
    render_status(document["status"])
    render_document_metrics(document)
    render_warnings(document.get("warnings", []))
    if st.button(
        "Re-run extraction",
        icon=":material/refresh:",
        help="Refresh OCR, deterministic rules, and optional NVIDIA AI analysis.",
        key=f"reprocess_{document_id}",
    ):
        try:
            with st.spinner("Reprocessing document..."):
                client.reprocess_document(document_id)
            st.toast("Extraction refreshed", icon=":material/check_circle:")
            st.rerun()
        except APIClientError as error:
            st.error(str(error), icon=":material/error:")
    payload = document_edit_form(document, key_prefix=f"documents_{document_id}")
    if payload:
        try:
            client.update_document(document_id, payload)
            st.toast("Document updated", icon=":material/save:")
            st.rerun()
        except APIClientError as error:
            st.error(str(error), icon=":material/error:")
    with st.expander("Document history", icon=":material/history:"):
        logs = document.get("correction_logs", [])
        if logs:
            st.dataframe(pd.DataFrame(logs), hide_index=True)
        else:
            st.caption("No manual corrections have been recorded.")
    confirm = st.checkbox("Confirm permanent deletion", key=f"delete_confirm_{document_id}")
    if st.button(
        "Delete document",
        icon=":material/delete:",
        disabled=not confirm,
    ):
        try:
            client.delete_document(document_id)
            st.session_state.selected_document_id = None
            st.toast("Document deleted", icon=":material/delete:")
            st.rerun()
        except APIClientError as error:
            st.error(str(error), icon=":material/error:")
