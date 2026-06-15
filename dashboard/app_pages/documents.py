from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.api_client import APIClientError, MAX_DOCUMENT_LIST_LIMIT
from dashboard.components import (
    document_edit_form,
    render_document_metrics,
    render_status,
    render_warnings,
)
from dashboard.i18n import (
    document_type_label,
    status_label,
    t,
    translate_message,
)
from dashboard.theme import page_hero, section_title


client = st.session_state.api_client

page_hero(
    icon=":material/table_view:",
    title=t("documents.title"),
    subtitle=t("documents.subtitle"),
)

with st.container(border=True):
    section_title(t("documents.filters"))
    filter_columns = st.columns(4, vertical_alignment="bottom")
    with filter_columns[0]:
        search = st.text_input(
            t("documents.search"),
            placeholder=t("documents.search_placeholder"),
        )
    with filter_columns[1]:
        document_type = st.selectbox(
            t("documents.document_type"),
            ["all", "invoice", "receipt", "unknown"],
            format_func=lambda value: (
                t("common.all") if value == "all" else document_type_label(value)
            ),
        )
    with filter_columns[2]:
        status = st.selectbox(
            t("documents.status"),
            ["all", "processed", "needs_review", "failed"],
            format_func=lambda value: (
                t("common.all") if value == "all" else status_label(value)
            ),
        )
    with filter_columns[3]:
        minimum_confidence = st.slider(
            t("documents.minimum_confidence"), 0.0, 1.0, 0.0, 0.05
        )

    extra_columns = st.columns([2, 1, 1], vertical_alignment="bottom")
    with extra_columns[0]:
        date_range = st.date_input(
            t("documents.date_range"),
            value=(),
            help=t("documents.date_range_help"),
        )
    with extra_columns[1]:
        sort_field = st.selectbox(
            t("documents.sort_by"),
            ["created_at", "invoice_date", "total", "confidence_score", "vendor_name"],
            format_func=lambda value: {
                "created_at": t("documents.sort_created"),
                "invoice_date": t("documents.sort_date"),
                "total": t("documents.sort_total"),
                "confidence_score": t("documents.sort_confidence"),
                "vendor_name": t("documents.sort_vendor"),
            }[value],
        )
    with extra_columns[2]:
        sort_descending = st.toggle(t("documents.descending"), value=True)

date_from = date_range[0].isoformat() if len(date_range) == 2 else None
date_to = date_range[1].isoformat() if len(date_range) == 2 else None

try:
    response = client.list_documents(
        {
            "search": search,
            "document_type": None if document_type == "all" else document_type,
            "status": None if status == "all" else status,
            "min_confidence": minimum_confidence or None,
            "date_from": date_from,
            "date_to": date_to,
            "limit": MAX_DOCUMENT_LIST_LIMIT,
        }
    )
except APIClientError as error:
    st.error(translate_message(str(error)), icon=":material/error:")
    st.stop()

documents = response["items"]
st.caption(t("documents.match_count", count=response["total"]))
if not documents:
    st.info(t("documents.none"), icon=":material/inbox:")
    st.stop()

frame = pd.DataFrame(documents)

# Client-side sort for responsiveness across all returned rows.
if sort_field in frame.columns:
    sort_key = frame[sort_field]
    if sort_field in {"total", "confidence_score"}:
        sort_key = pd.to_numeric(sort_key, errors="coerce")
    frame = frame.assign(_sort=sort_key).sort_values(
        "_sort", ascending=not sort_descending, na_position="last"
    ).drop(columns="_sort")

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
view = frame[display_columns].copy()
view["document_type"] = view["document_type"].map(document_type_label)
view["status"] = view["status"].map(status_label)
event = st.dataframe(
    view,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    width="stretch",
    column_config={
        "id": st.column_config.NumberColumn(t("common.id"), width="small"),
        "vendor_name": st.column_config.TextColumn(t("common.vendor"), pinned=True),
        "invoice_number": st.column_config.TextColumn(t("common.invoice_number")),
        "document_type": st.column_config.TextColumn(t("common.type")),
        "invoice_date": st.column_config.DateColumn(t("common.document_date")),
        "currency": st.column_config.TextColumn(t("common.currency")),
        "total": st.column_config.NumberColumn(t("common.total"), format="%.2f"),
        "confidence_score": st.column_config.ProgressColumn(
            t("common.confidence"),
            min_value=0,
            max_value=1,
            format="percent",
        ),
        "status": st.column_config.TextColumn(t("common.status")),
    },
)
if event.selection.rows:
    st.session_state.selected_document_id = int(frame.iloc[event.selection.rows[0]]["id"])

document_id = st.session_state.get("selected_document_id")
if document_id:
    try:
        document = client.get_document(document_id)
    except APIClientError as error:
        st.error(translate_message(str(error)), icon=":material/error:")
        st.stop()
    st.divider()
    section_title(t("documents.review", document_id=document_id))
    render_status(document["status"])
    render_document_metrics(document)
    render_warnings(document.get("warnings", []))
    if st.button(
        t("upload.rerun"),
        icon=":material/refresh:",
        help=t("documents.rerun_help"),
        key=f"reprocess_{document_id}",
    ):
        try:
            with st.spinner(t("upload.reprocessing")):
                client.reprocess_document(document_id)
            st.toast(t("upload.refreshed"), icon=":material/check_circle:")
            st.rerun()
        except APIClientError as error:
            st.error(translate_message(str(error)), icon=":material/error:")
    payload = document_edit_form(document, key_prefix=f"documents_{document_id}")
    if payload:
        try:
            client.update_document(document_id, payload)
            st.toast(t("documents.updated"), icon=":material/save:")
            st.rerun()
        except APIClientError as error:
            st.error(translate_message(str(error)), icon=":material/error:")
    with st.expander(t("documents.history"), icon=":material/history:"):
        logs = document.get("correction_logs", [])
        if logs:
            st.dataframe(pd.DataFrame(logs), hide_index=True, width="stretch")
        else:
            st.caption(t("documents.no_history"))
    confirm = st.checkbox(
        t("documents.confirm_delete"),
        key=f"delete_confirm_{document_id}",
    )
    if st.button(
        t("documents.delete"),
        icon=":material/delete:",
        disabled=not confirm,
    ):
        try:
            client.delete_document(document_id)
            st.session_state.selected_document_id = None
            st.toast(t("documents.deleted"), icon=":material/delete:")
            st.rerun()
        except APIClientError as error:
            st.error(translate_message(str(error)), icon=":material/error:")
