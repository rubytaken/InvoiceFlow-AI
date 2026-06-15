from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.i18n import status_label, t, translate_message
from dashboard.theme import (
    PALETTE,
    page_hero,
    section_title,
    stat_card,
)


client = st.session_state.api_client

page_hero(
    icon=":material/dashboard:",
    title=t("overview.title"),
    subtitle=t("overview.subtitle"),
)

try:
    summary = client.analytics()
    anomaly_report = client.anomalies()
    recent = client.list_documents({"limit": 8})
except APIClientError as error:
    st.error(translate_message(str(error)), icon=":material/error:")
    st.stop()

total_documents = summary["total_documents"]
if total_documents == 0:
    st.info(
        t("overview.empty"),
        icon=":material/inbox:",
    )

# --- KPI row ---------------------------------------------------------------
columns = st.columns(4)
with columns[0]:
    stat_card(
        t("overview.documents"),
        f"{total_documents:,}",
        help_text=t("overview.total_processed"),
        accent="primary",
        icon=":material/description:",
    )
with columns[1]:
    stat_card(
        t("overview.invoice_value"),
        f"{float(summary['total_invoice_amount']):,.0f}",
        help_text=t("overview.invoice_value_help"),
        accent="success",
        icon=":material/payments:",
    )
with columns[2]:
    stat_card(
        t("overview.needs_review"),
        f"{summary['needs_review_count']:,}",
        help_text=t("overview.needs_review_help"),
        accent="warning",
        icon=":material/rate_review:",
    )
with columns[3]:
    stat_card(
        t("overview.open_anomalies"),
        f"{anomaly_report['total']:,}",
        help_text=t(
            "overview.high_severity_count",
            count=anomaly_report["high_count"],
        ),
        accent="danger" if anomaly_report["high_count"] else "primary",
        icon=":material/release_alert:",
    )

st.write("")

# --- Quick actions ---------------------------------------------------------
action_columns = st.columns(4)
with action_columns[0]:
    if st.button(
        t("overview.upload_documents"),
        icon=":material/upload_file:",
        width="stretch",
        type="primary",
    ):
        st.switch_page("app_pages/upload.py")
with action_columns[1]:
    if st.button(
        t("overview.browse_documents"),
        icon=":material/table_view:",
        width="stretch",
    ):
        st.switch_page("app_pages/documents.py")
with action_columns[2]:
    if st.button(
        t("overview.view_analytics"),
        icon=":material/monitoring:",
        width="stretch",
    ):
        st.switch_page("app_pages/analytics.py")
with action_columns[3]:
    if st.button(
        t("overview.review_anomalies"),
        icon=":material/release_alert:",
        width="stretch",
    ):
        st.switch_page("app_pages/anomalies.py")

st.divider()

# --- Trend + status --------------------------------------------------------
left, right = st.columns([3, 2])
with left:
    with st.container(border=True):
        section_title(
            t("overview.monthly_spend"),
            t("overview.monthly_spend_help"),
        )
        frame = pd.DataFrame(summary["monthly_spending"])
        if frame.empty:
            st.caption(t("overview.no_spend"))
        else:
            frame["value"] = frame["value"].astype(float)
            figure = px.area(
                frame,
                x="label",
                y="value",
                labels={
                    "label": t("analytics.month_axis"),
                    "value": t("analytics.spend_axis"),
                },
            )
            figure.update_traces(line_color=PALETTE["primary"], fillcolor="rgba(37,99,235,0.12)")
            figure.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=280)
            st.plotly_chart(figure, width="stretch")

with right:
    with st.container(border=True):
        section_title(
            t("overview.workflow_status"),
            t("overview.workflow_status_help"),
        )
        frame = pd.DataFrame(summary["status_breakdown"])
        if frame.empty:
            st.caption(t("overview.no_workflow"))
        else:
            color_map = {
                "processed": PALETTE["success"],
                "needs_review": PALETTE["warning"],
                "failed": PALETTE["danger"],
            }
            frame["label_clean"] = frame["label"].map(status_label)
            figure = px.pie(
                frame,
                names="label_clean",
                values="value",
                hole=0.6,
                color="label",
                color_discrete_map=color_map,
            )
            figure.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=280)
            st.plotly_chart(figure, width="stretch")

# --- Recent documents + top anomalies -------------------------------------
recent_col, anomaly_col = st.columns([3, 2])
with recent_col:
    with st.container(border=True):
        section_title(
            t("overview.recent_documents"),
            t("overview.recent_documents_help"),
        )
        items = recent["items"]
        if not items:
            st.caption(t("overview.no_documents"))
        else:
            frame = pd.DataFrame(items)
            view = frame[
                ["id", "vendor_name", "invoice_number", "total", "confidence_score", "status"]
            ].copy()
            view["status"] = view["status"].map(status_label)
            st.dataframe(
                view,
                hide_index=True,
                width="stretch",
                column_config={
                    "id": st.column_config.NumberColumn(
                        t("common.id"), width="small"
                    ),
                    "vendor_name": st.column_config.TextColumn(t("common.vendor")),
                    "invoice_number": st.column_config.TextColumn(
                        t("common.invoice_short")
                    ),
                    "total": st.column_config.NumberColumn(
                        t("common.total"), format="%.2f"
                    ),
                    "confidence_score": st.column_config.ProgressColumn(
                        t("common.confidence"),
                        min_value=0,
                        max_value=1,
                        format="percent",
                    ),
                    "status": st.column_config.TextColumn(t("common.status")),
                },
            )

with anomaly_col:
    with st.container(border=True):
        section_title(
            t("overview.top_anomalies"),
            t("overview.top_anomalies_help"),
        )
        anomalies = anomaly_report["anomalies"][:6]
        if not anomalies:
            st.success(t("overview.no_anomalies"), icon=":material/check_circle:")
        else:
            severity_icon = {
                "high": ":material/error:",
                "medium": ":material/warning:",
                "low": ":material/info:",
            }
            for anomaly in anomalies:
                st.markdown(
                    f"{severity_icon.get(anomaly['severity'], ':material/info:')} "
                    f"**#{anomaly['document_id']}** "
                    f"{anomaly.get('vendor_name') or t('upload.unknown_vendor')} - "
                    f"{translate_message(anomaly['message'])}"
                )
            if anomaly_report["total"] > len(anomalies):
                st.caption(
                    t(
                        "overview.more_anomalies",
                        count=anomaly_report["total"] - len(anomalies),
                    )
                )
