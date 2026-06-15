from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import APIClientError
from dashboard.i18n import (
    confidence_bucket_label,
    status_label,
    t,
    translate_message,
)
from dashboard.theme import PALETTE, page_hero, section_title


client = st.session_state.api_client

page_hero(
    icon=":material/monitoring:",
    title=t("analytics.title"),
    subtitle=t("analytics.subtitle"),
)

try:
    summary = client.analytics()
    vendor_data = client.vendor_analytics()
except APIClientError as error:
    st.error(translate_message(str(error)), icon=":material/error:")
    st.stop()

with st.container(horizontal=True):
    st.metric(t("analytics.processed_documents"), summary["total_documents"], border=True)
    st.metric(
        t("analytics.invoice_value"),
        f"{float(summary['total_invoice_amount']):,.2f}",
        border=True,
    )
    st.metric(
        t("analytics.average_confidence"),
        f"{float(summary['average_confidence_score']):.0%}",
        border=True,
    )
    st.metric(t("analytics.review_required"), summary["needs_review_count"], border=True)
    st.metric(t("analytics.possible_duplicates"), summary["duplicate_count"], border=True)
    st.metric(t("analytics.failed_extractions"), summary["failed_count"], border=True)

overview_tab, vendor_tab = st.tabs(
    [t("analytics.overview_tab"), t("analytics.vendors_tab")]
)

with overview_tab:
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            section_title(t("analytics.monthly_spending"))
            frame = pd.DataFrame(summary["monthly_spending"])
            if frame.empty:
                st.caption(t("analytics.no_monthly_spending"))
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
                figure.update_traces(
                    line_color=PALETTE["primary"], fillcolor="rgba(37,99,235,0.12)"
                )
                st.plotly_chart(figure, width="stretch")
        with st.container(border=True):
            section_title(t("analytics.vendor_distribution"))
            frame = pd.DataFrame(summary["vendor_distribution"])
            if frame.empty:
                st.caption(t("analytics.no_vendor_data"))
            else:
                figure = px.bar(frame.head(12), x="value", y="label", orientation="h")
                figure.update_traces(marker_color=PALETTE["primary"])
                figure.update_layout(
                    yaxis_title=None,
                    xaxis_title=t("analytics.documents_axis"),
                )
                st.plotly_chart(figure, width="stretch")

    with right:
        with st.container(border=True):
            section_title(t("analytics.workflow_status"))
            frame = pd.DataFrame(summary["status_breakdown"])
            if frame.empty:
                st.caption(t("analytics.no_workflow_data"))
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
                    hole=0.55,
                    color="label",
                    color_discrete_map=color_map,
                )
                st.plotly_chart(figure, width="stretch")
        with st.container(border=True):
            section_title(t("analytics.confidence_distribution"))
            frame = pd.DataFrame(summary["confidence_distribution"])
            frame["label"] = frame["label"].map(confidence_bucket_label)
            figure = px.bar(frame, x="label", y="value")
            figure.update_traces(
                marker_color=[PALETTE["success"], PALETTE["warning"], PALETTE["danger"]]
            )
            figure.update_layout(
                xaxis_title=None,
                yaxis_title=t("analytics.documents_axis"),
            )
            st.plotly_chart(figure, width="stretch")

    with st.container(border=True):
        section_title(t("analytics.tax_over_time"))
        frame = pd.DataFrame(summary["tax_over_time"])
        if frame.empty:
            st.caption(t("analytics.no_tax_data"))
        else:
            frame["value"] = frame["value"].astype(float)
            figure = px.line(frame, x="label", y="value", markers=True)
            figure.update_traces(line_color=PALETTE["violet"])
            st.plotly_chart(figure, width="stretch")

with vendor_tab:
    vendors = vendor_data["vendors"]
    if not vendors:
        st.info(t("analytics.no_vendor_data_yet"), icon=":material/inbox:")
    else:
        frame = pd.DataFrame(vendors)
        frame["vendor_name"] = frame["vendor_name"].replace(
            {"Unknown": t("upload.unknown_vendor")}
        )
        frame["total_amount"] = frame["total_amount"].astype(float)
        frame["average_amount"] = frame["average_amount"].astype(float)
        frame["total_tax"] = frame["total_tax"].astype(float)
        frame["currencies"] = frame["currencies"].apply(
            lambda values: ", ".join(values) if values else "-"
        )

        top_columns = st.columns(3)
        top_columns[0].metric(t("analytics.distinct_vendors"), len(frame), border=True)
        top_columns[1].metric(
            t("analytics.top_vendor"),
            frame.iloc[0]["vendor_name"],
            border=True,
        )
        top_columns[2].metric(
            t("analytics.top_vendor_amount"),
            f"{frame.iloc[0]['total_amount']:,.2f}",
            border=True,
        )

        with st.container(border=True):
            section_title(
                t("analytics.spend_by_vendor"),
                t("analytics.top_15_vendors"),
            )
            figure = px.bar(
                frame.head(15).sort_values("total_amount"),
                x="total_amount",
                y="vendor_name",
                orientation="h",
            )
            figure.update_traces(marker_color=PALETTE["primary"])
            figure.update_layout(
                yaxis_title=None,
                xaxis_title=t("analytics.total_amount_axis"),
                height=440,
            )
            st.plotly_chart(figure, width="stretch")

        with st.container(border=True):
            section_title(t("analytics.vendor_detail"))
            st.dataframe(
                frame,
                hide_index=True,
                width="stretch",
                column_config={
                    "vendor_name": st.column_config.TextColumn(
                        t("common.vendor"), pinned=True
                    ),
                    "document_count": st.column_config.NumberColumn(t("common.docs")),
                    "total_amount": st.column_config.NumberColumn(
                        t("common.total"), format="%.2f"
                    ),
                    "average_amount": st.column_config.NumberColumn(
                        t("common.average"), format="%.2f"
                    ),
                    "total_tax": st.column_config.NumberColumn(
                        t("common.tax"), format="%.2f"
                    ),
                    "average_confidence": st.column_config.ProgressColumn(
                        t("common.average_confidence"),
                        min_value=0,
                        max_value=1,
                        format="percent",
                    ),
                    "last_invoice_date": st.column_config.DateColumn(
                        t("common.last_document")
                    ),
                    "currencies": st.column_config.TextColumn(t("common.currencies")),
                },
            )
