from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import APIClientError


try:
    summary = st.session_state.api_client.analytics()
except APIClientError as error:
    st.error(str(error), icon=":material/error:")
    st.stop()

with st.container(horizontal=True):
    st.metric("Processed documents", summary["total_documents"], border=True)
    st.metric(
        "Invoice value",
        f"{float(summary['total_invoice_amount']):,.2f}",
        border=True,
    )
    st.metric(
        "Average confidence",
        f"{float(summary['average_confidence_score']):.0%}",
        border=True,
    )
    st.metric("Review required", summary["needs_review_count"], border=True)

with st.container(horizontal=True):
    st.metric("Possible duplicates", summary["duplicate_count"], border=True)
    st.metric("Failed extractions", summary["failed_count"], border=True)

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Monthly spending")
        frame = pd.DataFrame(summary["monthly_spending"])
        if frame.empty:
            st.caption("No dated spending data is available.")
        else:
            frame["value"] = frame["value"].astype(float)
            figure = px.area(
                frame, x="label", y="value", labels={"label": "Month", "value": "Spend"}
            )
            st.plotly_chart(figure, width="stretch")
    with st.container(border=True):
        st.subheader("Vendor distribution")
        frame = pd.DataFrame(summary["vendor_distribution"])
        if frame.empty:
            st.caption("No vendor data is available.")
        else:
            figure = px.bar(frame, x="value", y="label", orientation="h")
            st.plotly_chart(figure, width="stretch")

with right:
    with st.container(border=True):
        st.subheader("Workflow status")
        frame = pd.DataFrame(summary["status_breakdown"])
        if frame.empty:
            st.caption("No workflow data is available.")
        else:
            figure = px.pie(frame, names="label", values="value", hole=0.55)
            st.plotly_chart(figure, width="stretch")
    with st.container(border=True):
        st.subheader("Confidence distribution")
        frame = pd.DataFrame(summary["confidence_distribution"])
        figure = px.bar(frame, x="label", y="value")
        st.plotly_chart(figure, width="stretch")

with st.container(border=True):
    st.subheader("Tax amount over time")
    frame = pd.DataFrame(summary["tax_over_time"])
    if frame.empty:
        st.caption("No dated tax data is available.")
    else:
        frame["value"] = frame["value"].astype(float)
        figure = px.line(frame, x="label", y="value", markers=True)
        st.plotly_chart(figure, width="stretch")
