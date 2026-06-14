from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from dashboard.api_client import APIClient, APIClientError


load_dotenv()

st.set_page_config(
    page_title="InvoiceFlow AI",
    page_icon=":material/document_scanner:",
    layout="wide",
)


def get_api_client(base_url: str) -> APIClient:
    return APIClient(base_url)


api_url = os.getenv("INVOICEFLOW_API_URL", "http://localhost:8000")
st.session_state.api_client = get_api_client(api_url)
st.session_state.setdefault("upload_document", None)
st.session_state.setdefault("selected_document_id", None)

pages = [
    st.Page(
        "app_pages/upload.py",
        title="Upload document",
        icon=":material/upload_file:",
        default=True,
    ),
    st.Page(
        "app_pages/documents.py",
        title="Documents",
        icon=":material/table_view:",
    ),
    st.Page(
        "app_pages/analytics.py",
        title="Analytics",
        icon=":material/monitoring:",
    ),
    st.Page(
        "app_pages/export.py",
        title="Export center",
        icon=":material/download:",
    ),
]

page = st.navigation(pages, position="sidebar")
with st.sidebar:
    st.markdown("### InvoiceFlow AI")
    st.caption("Document intelligence for finance teams")
    try:
        health = st.session_state.api_client.health()
        st.badge("API connected", color="green", icon=":material/cloud_done:")
        if health.get("ai_analysis") == "enabled":
            st.badge("NVIDIA AI fallback enabled", color="blue", icon=":material/psychology:")
        else:
            st.badge("Local extraction", color="gray", icon=":material/memory:")
    except APIClientError:
        st.badge("API unavailable", color="red", icon=":material/cloud_off:")
    st.caption(f"Backend: {api_url}")

st.title(f"{page.icon} {page.title}")
page.run()
