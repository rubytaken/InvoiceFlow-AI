from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.api_client import APIClient, APIClientError  # noqa: E402
from dashboard.i18n import t, translate_message  # noqa: E402
from dashboard.runtime import resolve_api_url  # noqa: E402
from dashboard.theme import apply_global_styles  # noqa: E402


load_dotenv()

st.set_page_config(
    page_title="InvoiceFlow AI",
    page_icon=":material/document_scanner:",
    layout="wide",
)


def get_api_client(base_url: str) -> APIClient:
    return APIClient(base_url)


@st.cache_resource(show_spinner=False)
def get_api_url(configured_url: str | None) -> str:
    return resolve_api_url(configured_url)


api_url = get_api_url(os.getenv("INVOICEFLOW_API_URL"))
st.session_state.api_client = get_api_client(api_url)
st.session_state.setdefault("upload_document", None)
st.session_state.setdefault("selected_document_id", None)
st.session_state.setdefault("lang", "en")

apply_global_styles()

pages = {
    t("nav.group_overview"): [
        st.Page(
            "app_pages/overview.py",
            title=t("nav.overview"),
            icon=":material/dashboard:",
            url_path="overview",
            default=True,
        ),
    ],
    t("nav.group_workspace"): [
        st.Page(
            "app_pages/upload.py",
            title=t("nav.upload"),
            icon=":material/upload_file:",
            url_path="upload",
        ),
        st.Page(
            "app_pages/documents.py",
            title=t("nav.documents"),
            icon=":material/table_view:",
            url_path="documents",
        ),
    ],
    t("nav.group_insights"): [
        st.Page(
            "app_pages/analytics.py",
            title=t("nav.analytics"),
            icon=":material/monitoring:",
            url_path="analytics",
        ),
        st.Page(
            "app_pages/anomalies.py",
            title=t("nav.anomalies"),
            icon=":material/release_alert:",
            url_path="anomalies",
        ),
        st.Page(
            "app_pages/export.py",
            title=t("nav.export"),
            icon=":material/download:",
            url_path="export",
        ),
    ],
}

page = st.navigation(pages, position="sidebar")

with st.sidebar:
    st.markdown("### :material/document_scanner: InvoiceFlow AI")
    st.caption(t("sidebar.tagline"))
    st.segmented_control(
        t("language.label"),
        ["en", "tr"],
        key="lang",
        format_func=str.upper,
        label_visibility="collapsed",
        width="stretch",
    )
    st.divider()
    try:
        health = st.session_state.api_client.health()
        st.badge(t("sidebar.api_connected"), color="green", icon=":material/cloud_done:")
        if health.get("ai_analysis") == "enabled":
            st.badge(t("sidebar.ai_enabled"), color="blue", icon=":material/psychology:")
        else:
            st.badge(t("sidebar.local_extraction"), color="gray", icon=":material/memory:")
    except APIClientError as error:
        st.badge(t("sidebar.api_unavailable"), color="red", icon=":material/cloud_off:")
        st.caption(translate_message(str(error)) or t("sidebar.api_hint"))
    st.divider()
    st.caption(t("sidebar.backend", url=api_url))

page.run()
