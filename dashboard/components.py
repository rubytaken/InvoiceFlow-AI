from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st


STATUS_STYLES = {
    "processed": ("Processed", "green", ":material/check_circle:"),
    "needs_review": ("Review required", "orange", ":material/rate_review:"),
    "failed": ("Failed", "red", ":material/error:"),
}


def render_status(status: str) -> None:
    label, color, icon = STATUS_STYLES.get(
        status,
        (status.replace("_", " ").title(), "gray", ":material/info:"),
    )
    st.badge(label, color=color, icon=icon)


def confidence_label(score: float) -> str:
    if score >= 0.85:
        return "High confidence"
    if score >= 0.65:
        return "Medium confidence"
    return "Low confidence"


def render_document_metrics(document: dict[str, Any]) -> None:
    score = float(document.get("confidence_score") or 0)
    with st.container(horizontal=True):
        st.metric(
            "Processing confidence",
            f"{score:.0%}",
            confidence_label(score),
            border=True,
        )
        st.metric(
            "Document type",
            str(document.get("document_type", "unknown")).title(),
            border=True,
        )
        st.metric(
            "Total amount",
            format_money(document.get("total"), document.get("currency", "UNKNOWN")),
            border=True,
        )
        st.metric(
            "Line items",
            len(document.get("line_items", [])),
            border=True,
        )


def render_warnings(warnings: list[str]) -> None:
    if not warnings:
        st.success("Financial validation passed.", icon=":material/check_circle:")
        return
    with st.expander(
        f"Financial validation: {len(warnings)} item(s) require attention",
        expanded=True,
        icon=":material/warning:",
    ):
        for warning in warnings:
            st.markdown(f"- {warning}")


def document_edit_form(document: dict[str, Any], key_prefix: str) -> dict[str, Any] | None:
    with st.form(f"{key_prefix}_document_form", border=True):
        left, right = st.columns(2)
        with left:
            vendor_name = st.text_input(
                "Vendor or merchant", value=document.get("vendor_name") or ""
            )
            invoice_number = st.text_input(
                "Invoice number",
                value=document.get("invoice_number") or "",
            )
            receipt_number = st.text_input(
                "Receipt number",
                value=document.get("receipt_number") or "",
            )
            invoice_date = st.date_input(
                "Invoice date",
                value=_date_value(document.get("invoice_date")),
            )
            due_date = st.date_input(
                "Due date",
                value=_date_value(document.get("due_date")),
            )
            currency = st.text_input("Currency", value=document.get("currency") or "UNKNOWN")
        with right:
            subtotal = st.number_input(
                "Subtotal",
                value=float(document.get("subtotal") or 0),
                min_value=0.0,
                format="%.2f",
            )
            tax = st.number_input(
                "Tax / VAT",
                value=float(document.get("tax") or 0),
                min_value=0.0,
                format="%.2f",
            )
            discount = st.number_input(
                "Discount",
                value=float(document.get("discount") or 0),
                min_value=0.0,
                format="%.2f",
            )
            total = st.number_input(
                "Total amount",
                value=float(document.get("total") or 0),
                min_value=0.0,
                format="%.2f",
            )
            payment_method = st.text_input(
                "Payment method",
                value=document.get("payment_method") or "",
            )
            customer_name = st.text_input(
                "Customer name",
                value=document.get("customer_name") or "",
            )

        address_left, address_right = st.columns(2)
        with address_left:
            vendor_address = st.text_area(
                "Vendor address",
                value=document.get("vendor_address") or "",
                height=90,
            )
        with address_right:
            customer_address = st.text_area(
                "Customer address",
                value=document.get("customer_address") or "",
                height=90,
            )

        st.markdown("**Line items**")
        frame = pd.DataFrame(
            document.get("line_items", []),
            columns=["description", "quantity", "unit_price", "tax", "line_total"],
        )
        if "id" in frame.columns:
            frame = frame.drop(columns=["id", "document_id"], errors="ignore")
        edited_items = st.data_editor(
            frame,
            key=f"{key_prefix}_line_items",
            num_rows="dynamic",
            hide_index=True,
            column_config={
                "description": st.column_config.TextColumn("Description", required=True),
                "quantity": st.column_config.NumberColumn("Quantity", min_value=0.0),
                "unit_price": st.column_config.NumberColumn("Unit price", format="%.2f"),
                "tax": st.column_config.NumberColumn("Tax", format="%.2f"),
                "line_total": st.column_config.NumberColumn("Line total", format="%.2f"),
            },
        )
        status = st.segmented_control(
            "Workflow status",
            ["processed", "needs_review", "failed"],
            default=document.get("status", "needs_review"),
            format_func=lambda value: value.replace("_", " ").title(),
        )
        submitted = st.form_submit_button(
            "Save corrected result",
            type="primary",
            icon=":material/save:",
        )
    if not submitted:
        return None
    items = edited_items.where(pd.notnull(edited_items), None).to_dict(orient="records")
    return {
        "vendor_name": vendor_name or None,
        "invoice_number": invoice_number or None,
        "receipt_number": receipt_number or None,
        "invoice_date": invoice_date.isoformat() if invoice_date else None,
        "due_date": due_date.isoformat() if due_date else None,
        "currency": currency.strip().upper() or "UNKNOWN",
        "subtotal": subtotal,
        "tax": tax,
        "discount": discount,
        "total": total,
        "payment_method": payment_method or None,
        "customer_name": customer_name or None,
        "vendor_address": vendor_address or None,
        "customer_address": customer_address or None,
        "line_items": items,
        "status": status,
    }


def format_money(value: Any, currency: str) -> str:
    if value is None:
        return "Not detected"
    return f"{currency} {float(value):,.2f}"


def _date_value(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None
