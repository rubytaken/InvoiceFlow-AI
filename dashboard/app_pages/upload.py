from __future__ import annotations

import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.components import (
    document_edit_form,
    render_document_metrics,
    render_status,
    render_warnings,
)
from dashboard.i18n import t, translate_message
from dashboard.theme import page_hero, section_title


client = st.session_state.api_client

page_hero(
    icon=":material/upload_file:",
    title=t("upload.title"),
    subtitle=t("upload.subtitle"),
)

single_tab, batch_tab = st.tabs([t("upload.single_tab"), t("upload.batch_tab")])

# --------------------------------------------------------------------------
# Single document
# --------------------------------------------------------------------------
with single_tab:
    uploaded = st.file_uploader(
        t("upload.choose_file"),
        type=["pdf", "png", "jpg", "jpeg"],
        help=t("upload.max_size_help"),
        key="single_uploader",
    )
    if uploaded:
        preview, actions = st.columns([2, 1], vertical_alignment="top")
        with preview:
            with st.container(border=True):
                st.markdown(f"**{t('upload.preview')}**")
                if uploaded.type.startswith("image/"):
                    st.image(uploaded.getvalue(), width="stretch")
                else:
                    st.caption(
                        t(
                            "upload.file_size",
                            name=uploaded.name,
                            size=len(uploaded.getvalue()) / 1024,
                        )
                    )
                    st.pdf(uploaded.getvalue(), height=520)
        with actions:
            with st.container(border=True):
                st.markdown(f"**{t('upload.intelligence')}**")
                st.caption(t("upload.intelligence_help"))
                if st.button(
                    t("upload.run"),
                    type="primary",
                    icon=":material/document_scanner:",
                    width="stretch",
                ):
                    try:
                        with st.spinner(t("upload.processing")):
                            st.session_state.upload_document = client.upload(
                                uploaded.name,
                                uploaded.type or "application/octet-stream",
                                uploaded.getvalue(),
                            )
                        st.toast(t("upload.complete"), icon=":material/check_circle:")
                    except APIClientError as error:
                        st.error(translate_message(str(error)), icon=":material/error:")

    document = st.session_state.get("upload_document")
    if document:
        st.divider()
        section_title(t("upload.summary"))
        render_status(document.get("status", "needs_review"))
        render_document_metrics(document)
        render_warnings(document.get("warnings", []))
        if st.button(
            t("upload.rerun"),
            icon=":material/refresh:",
            help=t("upload.rerun_help"),
        ):
            try:
                with st.spinner(t("upload.reprocessing")):
                    st.session_state.upload_document = client.reprocess_document(document["id"])
                st.toast(t("upload.refreshed"), icon=":material/check_circle:")
                st.rerun()
            except APIClientError as error:
                st.error(translate_message(str(error)), icon=":material/error:")
        payload = document_edit_form(document, key_prefix=f"upload_{document['id']}")
        if payload:
            try:
                st.session_state.upload_document = client.update_document(document["id"], payload)
                st.toast(t("upload.corrected_saved"), icon=":material/save:")
                st.rerun()
            except APIClientError as error:
                st.error(translate_message(str(error)), icon=":material/error:")

# --------------------------------------------------------------------------
# Batch upload
# --------------------------------------------------------------------------
with batch_tab:
    st.caption(t("upload.batch_help"))
    batch_files = st.file_uploader(
        t("upload.choose_files"),
        type=["pdf", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
        key="batch_uploader",
    )
    if batch_files:
        st.caption(t("upload.files_ready", count=len(batch_files)))
        if st.button(
            t("upload.process_batch"),
            type="primary",
            icon=":material/batch_prediction:",
            width="content",
        ):
            payload = [
                (
                    file.name,
                    file.type or "application/octet-stream",
                    file.getvalue(),
                )
                for file in batch_files
            ]
            try:
                with st.spinner(t("upload.processing_batch", count=len(payload))):
                    st.session_state.batch_result = client.upload_batch(payload)
                st.toast(t("upload.batch_complete"), icon=":material/check_circle:")
            except APIClientError as error:
                st.error(translate_message(str(error)), icon=":material/error:")

    result = st.session_state.get("batch_result")
    if result:
        st.divider()
        summary_columns = st.columns(3)
        summary_columns[0].metric(t("upload.total"), result["total"], border=True)
        summary_columns[1].metric(
            t("upload.succeeded"), result["succeeded"], border=True
        )
        summary_columns[2].metric(t("upload.failed"), result["failed"], border=True)

        for item in result["items"]:
            if item["success"]:
                doc = item["document"]
                icon = ":material/check_circle:"
                title = t(
                    "upload.batch_success_title",
                    filename=item["filename"],
                    vendor=doc.get("vendor_name") or t("upload.unknown_vendor"),
                    number=(
                        doc.get("invoice_number")
                        or doc.get("receipt_number")
                        or t("upload.no_number")
                    ),
                )
            else:
                icon = ":material/error:"
                title = t("upload.batch_failed_title", filename=item["filename"])
            with st.expander(title, icon=icon):
                if item["success"]:
                    doc = item["document"]
                    render_status(doc.get("status", "needs_review"))
                    render_document_metrics(doc)
                    render_warnings(doc.get("warnings", []))
                else:
                    st.error(
                        translate_message(item.get("error") or t("upload.unknown_error")),
                        icon=":material/error:",
                    )
