from __future__ import annotations

import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.i18n import t, translate_message
from dashboard.theme import page_hero


client = st.session_state.api_client

page_hero(
    icon=":material/download:",
    title=t("export.title"),
    subtitle=t("export.subtitle"),
)

try:
    documents = client.list_documents({"limit": 200})["items"]
except APIClientError as error:
    st.error(translate_message(str(error)), icon=":material/error:")
    st.stop()

options = {
    document["id"]: (
        f"#{document['id']} - "
        f"{document.get('vendor_name') or t('upload.unknown_vendor')} - "
        f"{document.get('invoice_number') or document.get('receipt_number') or document['filename']}"
    )
    for document in documents
}
selection_mode = st.segmented_control(
    t("export.scope"),
    ["all", "selected"],
    default="all",
    format_func=lambda value: t(f"export.{value}"),
)
selected_ids: list[int] = []
if selection_mode == "selected":
    selected_ids = st.multiselect(
        t("export.documents"),
        options=list(options),
        format_func=lambda document_id: options[document_id],
    )

file_format = st.segmented_control(
    t("export.file_format"),
    ["json", "csv", "excel"],
    default="excel",
    format_func=lambda value: value.upper(),
)
extension = {"json": "json", "csv": "csv", "excel": "xlsx"}[file_format]
mime = {
    "json": "application/json",
    "csv": "text/csv",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}[file_format]

if selection_mode == "selected" and not selected_ids:
    st.info(t("export.select_one"), icon=":material/info:")
else:
    try:
        data = client.export(file_format, selected_ids or None)
        st.download_button(
            t("export.download"),
            data=data,
            file_name=f"invoiceflow-export.{extension}",
            mime=mime,
            type="primary",
            icon=":material/download:",
        )
    except APIClientError as error:
        st.error(translate_message(str(error)), icon=":material/error:")
