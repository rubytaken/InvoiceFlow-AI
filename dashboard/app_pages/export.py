from __future__ import annotations

import streamlit as st

from dashboard.api_client import APIClientError


client = st.session_state.api_client
st.write("Download structured document data for accounting, audit, or downstream analysis.")

try:
    documents = client.list_documents({"limit": 200})["items"]
except APIClientError as error:
    st.error(str(error), icon=":material/error:")
    st.stop()

options = {
    document["id"]: (
        f"#{document['id']} - {document.get('vendor_name') or 'Unknown vendor'} - "
        f"{document.get('invoice_number') or document.get('receipt_number') or document['filename']}"
    )
    for document in documents
}
selection_mode = st.segmented_control(
    "Export scope",
    ["All documents", "Selected documents"],
    default="All documents",
)
selected_ids: list[int] = []
if selection_mode == "Selected documents":
    selected_ids = st.multiselect(
        "Documents",
        options=list(options),
        format_func=lambda document_id: options[document_id],
    )

file_format = st.segmented_control(
    "File format",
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

if selection_mode == "Selected documents" and not selected_ids:
    st.info("Select at least one document to enable the export.", icon=":material/info:")
else:
    try:
        data = client.export(file_format, selected_ids or None)
        st.download_button(
            "Download export",
            data=data,
            file_name=f"invoiceflow-export.{extension}",
            mime=mime,
            type="primary",
            icon=":material/download:",
        )
    except APIClientError as error:
        st.error(str(error), icon=":material/error:")
