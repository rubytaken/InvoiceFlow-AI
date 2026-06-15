from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from dashboard.i18n import (
    document_type_label,
    status_label,
    t,
    translate_message,
)


STATUS_STYLES = {
    "processed": ("green", ":material/check_circle:"),
    "needs_review": ("orange", ":material/rate_review:"),
    "failed": ("red", ":material/error:"),
}


def render_status(status: str) -> None:
    color, icon = STATUS_STYLES.get(
        status,
        ("gray", ":material/info:"),
    )
    st.badge(status_label(status), color=color, icon=icon)


def confidence_label(score: float) -> str:
    if score >= 0.85:
        return t("confidence.high")
    if score >= 0.65:
        return t("confidence.medium")
    return t("confidence.low")


def render_document_metrics(document: dict[str, Any]) -> None:
    score = float(document.get("confidence_score") or 0)
    with st.container(horizontal=True):
        st.metric(
            t("components.processing_confidence"),
            f"{score:.0%}",
            confidence_label(score),
            border=True,
        )
        st.metric(
            t("components.document_type"),
            document_type_label(str(document.get("document_type", "unknown"))),
            border=True,
        )
        st.metric(
            t("components.total_amount"),
            format_money(document.get("total"), document.get("currency", "UNKNOWN")),
            border=True,
        )
        st.metric(
            t("components.line_items"),
            len(document.get("line_items", [])),
            border=True,
        )


def render_warnings(warnings: list[str]) -> None:
    if not warnings:
        st.success(t("components.validation_passed"), icon=":material/check_circle:")
        return
    with st.expander(
        t("components.validation_attention", count=len(warnings)),
        expanded=True,
        icon=":material/warning:",
    ):
        for warning in warnings:
            st.markdown(f"- {translate_message(warning)}")


def document_edit_form(document: dict[str, Any], key_prefix: str) -> dict[str, Any] | None:
    with st.form(f"{key_prefix}_document_form", border=True):
        left, right = st.columns(2)
        with left:
            vendor_name = st.text_input(
                t("components.vendor"), value=document.get("vendor_name") or ""
            )
            invoice_number = st.text_input(
                t("components.invoice_number"),
                value=document.get("invoice_number") or "",
            )
            receipt_number = st.text_input(
                t("components.receipt_number"),
                value=document.get("receipt_number") or "",
            )
            invoice_date = st.date_input(
                t("components.invoice_date"),
                value=_date_value(document.get("invoice_date")),
            )
            due_date = st.date_input(
                t("components.due_date"),
                value=_date_value(document.get("due_date")),
            )
            currency = st.text_input(
                t("components.currency"), value=document.get("currency") or "UNKNOWN"
            )
        with right:
            subtotal = st.number_input(
                t("components.subtotal"),
                value=float(document.get("subtotal") or 0),
                min_value=0.0,
                format="%.2f",
            )
            tax = st.number_input(
                t("components.tax_vat"),
                value=float(document.get("tax") or 0),
                min_value=0.0,
                format="%.2f",
            )
            discount = st.number_input(
                t("components.discount"),
                value=float(document.get("discount") or 0),
                min_value=0.0,
                format="%.2f",
            )
            total = st.number_input(
                t("components.total_amount_input"),
                value=float(document.get("total") or 0),
                min_value=0.0,
                format="%.2f",
            )
            payment_method = st.text_input(
                t("components.payment_method"),
                value=document.get("payment_method") or "",
            )
            customer_name = st.text_input(
                t("components.customer_name"),
                value=document.get("customer_name") or "",
            )

        address_left, address_right = st.columns(2)
        with address_left:
            vendor_address = st.text_area(
                t("components.vendor_address"),
                value=document.get("vendor_address") or "",
                height=90,
            )
        with address_right:
            customer_address = st.text_area(
                t("components.customer_address"),
                value=document.get("customer_address") or "",
                height=90,
            )

        st.markdown(f"**{t('components.line_items')}**")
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
                "description": st.column_config.TextColumn(
                    t("components.description"), required=True
                ),
                "quantity": st.column_config.NumberColumn(
                    t("components.quantity"), min_value=0.0
                ),
                "unit_price": st.column_config.NumberColumn(
                    t("components.unit_price"), format="%.2f"
                ),
                "tax": st.column_config.NumberColumn(
                    t("components.tax"), format="%.2f"
                ),
                "line_total": st.column_config.NumberColumn(
                    t("components.line_total"), format="%.2f"
                ),
            },
        )
        status = st.segmented_control(
            t("components.workflow_status"),
            ["processed", "needs_review", "failed"],
            default=document.get("status", "needs_review"),
            format_func=status_label,
        )
        submitted = st.form_submit_button(
            t("components.save"),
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
        return t("components.not_detected")
    return f"{currency} {float(value):,.2f}"


def _date_value(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None
