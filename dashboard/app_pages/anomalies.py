from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.i18n import (
    anomaly_kind_label,
    severity_label,
    t,
    translate_message,
)
from dashboard.theme import page_hero, section_title, stat_card


client = st.session_state.api_client

page_hero(
    icon=":material/release_alert:",
    title=t("anomalies.title"),
    subtitle=t("anomalies.subtitle"),
)

try:
    report = client.anomalies()
except APIClientError as error:
    st.error(translate_message(str(error)), icon=":material/error:")
    st.stop()

columns = st.columns(4)
with columns[0]:
    stat_card(
        t("anomalies.open"),
        f"{report['total']:,}",
        accent="primary",
        icon=":material/release_alert:",
    )
with columns[1]:
    stat_card(
        t("anomalies.high"),
        f"{report['high_count']:,}",
        accent="danger",
        icon=":material/error:",
    )
with columns[2]:
    stat_card(
        t("anomalies.medium"),
        f"{report['medium_count']:,}",
        accent="warning",
        icon=":material/warning:",
    )
with columns[3]:
    stat_card(
        t("anomalies.low"),
        f"{report['low_count']:,}",
        accent="primary",
        icon=":material/info:",
    )

st.write("")

anomalies = report["anomalies"]
if not anomalies:
    st.success(
        t("anomalies.none"),
        icon=":material/check_circle:",
    )
    st.stop()

frame = pd.DataFrame(anomalies)

with st.container(border=True):
    section_title(t("anomalies.filter"))
    filter_columns = st.columns(2)
    with filter_columns[0]:
        severities = st.multiselect(
            t("anomalies.severity"),
            ["high", "medium", "low"],
            default=["high", "medium", "low"],
            format_func=severity_label,
        )
    with filter_columns[1]:
        kinds_present = sorted(frame["kind"].unique())
        kinds = st.multiselect(
            t("anomalies.type"),
            kinds_present,
            default=kinds_present,
            format_func=anomaly_kind_label,
        )

filtered = frame[frame["severity"].isin(severities) & frame["kind"].isin(kinds)]
st.caption(t("anomalies.showing", filtered=len(filtered), total=len(frame)))

if filtered.empty:
    st.info(t("anomalies.no_match"), icon=":material/inbox:")
    st.stop()

view = filtered.copy()
view["severity"] = view["severity"].map(severity_label)
view["kind"] = view["kind"].map(anomaly_kind_label)
view["message"] = view["message"].map(translate_message)

st.dataframe(
    view[
        ["document_id", "severity", "kind", "vendor_name", "invoice_number", "message"]
    ],
    hide_index=True,
    width="stretch",
    column_config={
        "document_id": st.column_config.NumberColumn(
            t("common.doc_id"), width="small"
        ),
        "severity": st.column_config.TextColumn(t("anomalies.severity")),
        "kind": st.column_config.TextColumn(t("anomalies.type")),
        "vendor_name": st.column_config.TextColumn(t("common.vendor")),
        "invoice_number": st.column_config.TextColumn(t("common.invoice_short")),
        "message": st.column_config.TextColumn(
            t("common.detail"), width="large"
        ),
    },
)

st.divider()
section_title(t("anomalies.jump"), t("anomalies.jump_help"))
document_ids = sorted(filtered["document_id"].unique())
selected = st.selectbox(
    t("anomalies.document"),
    document_ids,
    format_func=lambda value: f"#{value}",
)
if st.button(
    t("anomalies.open_document"),
    icon=":material/open_in_new:",
    type="primary",
):
    st.session_state.selected_document_id = int(selected)
    st.switch_page("app_pages/documents.py")
