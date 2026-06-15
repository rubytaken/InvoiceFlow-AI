from __future__ import annotations

import re

import streamlit as st


DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "tr")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "language.label": "Language",
        "nav.group_overview": "Overview",
        "nav.group_workspace": "Workspace",
        "nav.group_insights": "Insights",
        "nav.overview": "Overview",
        "nav.upload": "Upload & extract",
        "nav.documents": "Documents",
        "nav.analytics": "Analytics",
        "nav.anomalies": "Anomalies",
        "nav.export": "Export center",
        "sidebar.tagline": "Document intelligence for finance teams",
        "sidebar.api_connected": "API connected",
        "sidebar.ai_enabled": "NVIDIA AI fallback enabled",
        "sidebar.local_extraction": "Local extraction",
        "sidebar.api_unavailable": "API unavailable",
        "sidebar.api_hint": "Start the FastAPI backend to enable the dashboard.",
        "sidebar.backend": "Backend: {url}",
        "overview.title": "Welcome to InvoiceFlow AI",
        "overview.subtitle": (
            "A real-time view of your accounts-payable pipeline: extracted documents, "
            "validation health, spend trends, and the items that still need a human."
        ),
        "overview.empty": (
            "No documents processed yet. Head to **Upload & extract** to add your first invoice."
        ),
        "overview.documents": "Documents",
        "overview.total_processed": "Total processed",
        "overview.invoice_value": "Invoice value",
        "overview.invoice_value_help": "Sum of invoice totals",
        "overview.needs_review": "Needs review",
        "overview.needs_review_help": "Awaiting human check",
        "overview.open_anomalies": "Open anomalies",
        "overview.high_severity_count": "{count} high severity",
        "overview.upload_documents": "Upload documents",
        "overview.browse_documents": "Browse documents",
        "overview.view_analytics": "View analytics",
        "overview.review_anomalies": "Review anomalies",
        "overview.monthly_spend": "Monthly spend",
        "overview.monthly_spend_help": "Invoice totals grouped by document month",
        "overview.no_spend": "No dated spending data yet.",
        "overview.workflow_status": "Workflow status",
        "overview.workflow_status_help": "Where documents currently sit",
        "overview.no_workflow": "No workflow data yet.",
        "overview.recent_documents": "Recent documents",
        "overview.recent_documents_help": "The eight most recent uploads",
        "overview.no_documents": "No documents yet.",
        "overview.top_anomalies": "Top anomalies",
        "overview.top_anomalies_help": "Highest-severity items to triage",
        "overview.no_anomalies": "No anomalies detected.",
        "overview.more_anomalies": "+{count} more on the Anomalies page.",
        "upload.title": "Upload & extract",
        "upload.subtitle": (
            "Drop in a single document for a guided review, or process a whole folder at once "
            "with batch mode. OCR, field extraction, validation, and confidence scoring run "
            "together."
        ),
        "upload.single_tab": ":material/description: Single document",
        "upload.batch_tab": ":material/library_books: Batch upload",
        "upload.choose_file": "Choose a PDF or image",
        "upload.max_size_help": "Maximum upload size is controlled by the backend configuration.",
        "upload.preview": "Document preview",
        "upload.file_size": "{name} - {size:.1f} KB",
        "upload.intelligence": "Document intelligence",
        "upload.intelligence_help": (
            "OCR, field extraction, validation, and confidence scoring run together."
        ),
        "upload.run": "Run extraction",
        "upload.processing": "Processing document...",
        "upload.complete": "Extraction complete",
        "upload.summary": "Extraction summary",
        "upload.rerun": "Re-run extraction",
        "upload.rerun_help": "Run the current local OCR and optional NVIDIA AI analysis again.",
        "upload.reprocessing": "Reprocessing document...",
        "upload.refreshed": "Extraction refreshed",
        "upload.corrected_saved": "Corrected result saved",
        "upload.batch_help": (
            "Upload many invoices and receipts in one pass. Each document is processed "
            "independently - a single failure will not stop the rest."
        ),
        "upload.choose_files": "Choose multiple PDFs or images",
        "upload.files_ready": "{count} file(s) ready to process.",
        "upload.process_batch": "Process batch",
        "upload.processing_batch": "Processing {count} document(s)...",
        "upload.batch_complete": "Batch processing complete",
        "upload.total": "Total",
        "upload.succeeded": "Succeeded",
        "upload.failed": "Failed",
        "upload.unknown_vendor": "Unknown vendor",
        "upload.no_number": "no number",
        "upload.batch_success_title": "{filename} -> {vendor} ({number})",
        "upload.batch_failed_title": "{filename} - failed",
        "upload.unknown_error": "Unknown error",
        "documents.title": "Documents",
        "documents.subtitle": "Search, filter, sort, and review every processed invoice and receipt.",
        "documents.filters": "Filters",
        "documents.search": "Search",
        "documents.search_placeholder": "Vendor, invoice number, filename",
        "documents.document_type": "Document type",
        "documents.status": "Status",
        "documents.minimum_confidence": "Minimum confidence",
        "documents.date_range": "Document date range",
        "documents.date_range_help": "Leave empty to include all document dates.",
        "documents.sort_by": "Sort by",
        "documents.descending": "Descending",
        "documents.sort_created": "Recently added",
        "documents.sort_date": "Document date",
        "documents.sort_total": "Total amount",
        "documents.sort_confidence": "Confidence",
        "documents.sort_vendor": "Vendor",
        "documents.match_count": "{count} document(s) match the current filters",
        "documents.none": "No documents found. Upload a document to begin.",
        "documents.review": "Document #{document_id} review",
        "documents.rerun_help": (
            "Refresh OCR, deterministic rules, and optional NVIDIA AI analysis."
        ),
        "documents.updated": "Document updated",
        "documents.history": "Document history",
        "documents.no_history": "No manual corrections have been recorded.",
        "documents.confirm_delete": "Confirm permanent deletion",
        "documents.delete": "Delete document",
        "documents.deleted": "Document deleted",
        "analytics.title": "Analytics",
        "analytics.subtitle": (
            "Spend trends, vendor breakdowns, validation health, and tax over time."
        ),
        "analytics.processed_documents": "Processed documents",
        "analytics.invoice_value": "Invoice value",
        "analytics.average_confidence": "Average confidence",
        "analytics.review_required": "Review required",
        "analytics.possible_duplicates": "Possible duplicates",
        "analytics.failed_extractions": "Failed extractions",
        "analytics.overview_tab": ":material/insights: Overview",
        "analytics.vendors_tab": ":material/store: Vendors",
        "analytics.monthly_spending": "Monthly spending",
        "analytics.no_monthly_spending": "No dated spending data is available.",
        "analytics.vendor_distribution": "Vendor distribution",
        "analytics.no_vendor_data": "No vendor data is available.",
        "analytics.workflow_status": "Workflow status",
        "analytics.no_workflow_data": "No workflow data is available.",
        "analytics.confidence_distribution": "Confidence distribution",
        "analytics.tax_over_time": "Tax amount over time",
        "analytics.no_tax_data": "No dated tax data is available.",
        "analytics.no_vendor_data_yet": "No vendor data is available yet.",
        "analytics.distinct_vendors": "Distinct vendors",
        "analytics.top_vendor": "Top vendor by spend",
        "analytics.top_vendor_amount": "Top vendor amount",
        "analytics.spend_by_vendor": "Spend by vendor",
        "analytics.top_15_vendors": "Top 15 vendors by total amount",
        "analytics.vendor_detail": "Vendor detail",
        "analytics.documents_axis": "Documents",
        "analytics.month_axis": "Month",
        "analytics.spend_axis": "Spend",
        "analytics.total_amount_axis": "Total amount",
        "anomalies.title": "Anomalies",
        "anomalies.subtitle": (
            "Automatically flagged issues across your documents: duplicates, arithmetic "
            "mismatches, low-confidence extractions, missing fields, and statistical outliers."
        ),
        "anomalies.open": "Open anomalies",
        "anomalies.high": "High severity",
        "anomalies.medium": "Medium severity",
        "anomalies.low": "Low severity",
        "anomalies.none": (
            "No anomalies detected. All processed documents passed automated checks."
        ),
        "anomalies.filter": "Filter",
        "anomalies.severity": "Severity",
        "anomalies.type": "Type",
        "anomalies.showing": "Showing {filtered} of {total} anomalies",
        "anomalies.no_match": "No anomalies match the current filters.",
        "anomalies.jump": "Jump to a document",
        "anomalies.jump_help": "Open the full review for a flagged document",
        "anomalies.document": "Document",
        "anomalies.open_document": "Open in Documents",
        "export.title": "Export center",
        "export.subtitle": (
            "Download structured document data for accounting, audit, or downstream analysis."
        ),
        "export.scope": "Export scope",
        "export.all": "All documents",
        "export.selected": "Selected documents",
        "export.documents": "Documents",
        "export.file_format": "File format",
        "export.select_one": "Select at least one document to enable the export.",
        "export.download": "Download export",
        "common.all": "All",
        "common.id": "ID",
        "common.vendor": "Vendor",
        "common.invoice_number": "Invoice number",
        "common.invoice_short": "Invoice #",
        "common.type": "Type",
        "common.document_date": "Document date",
        "common.currency": "Currency",
        "common.total": "Total",
        "common.confidence": "Confidence",
        "common.status": "Status",
        "common.tax": "Tax",
        "common.docs": "Docs",
        "common.average": "Avg",
        "common.average_confidence": "Avg confidence",
        "common.last_document": "Last document",
        "common.currencies": "Currencies",
        "common.detail": "Detail",
        "common.doc_id": "Doc ID",
        "components.processing_confidence": "Processing confidence",
        "components.document_type": "Document type",
        "components.total_amount": "Total amount",
        "components.line_items": "Line items",
        "components.validation_passed": "Financial validation passed.",
        "components.validation_attention": (
            "Financial validation: {count} item(s) require attention"
        ),
        "components.vendor": "Vendor or merchant",
        "components.invoice_number": "Invoice number",
        "components.receipt_number": "Receipt number",
        "components.invoice_date": "Invoice date",
        "components.due_date": "Due date",
        "components.currency": "Currency",
        "components.subtotal": "Subtotal",
        "components.tax_vat": "Tax / VAT",
        "components.discount": "Discount",
        "components.total_amount_input": "Total amount",
        "components.payment_method": "Payment method",
        "components.customer_name": "Customer name",
        "components.vendor_address": "Vendor address",
        "components.customer_address": "Customer address",
        "components.description": "Description",
        "components.quantity": "Quantity",
        "components.unit_price": "Unit price",
        "components.tax": "Tax",
        "components.line_total": "Line total",
        "components.workflow_status": "Workflow status",
        "components.save": "Save corrected result",
        "components.not_detected": "Not detected",
        "confidence.high": "High confidence",
        "confidence.medium": "Medium confidence",
        "confidence.low": "Low confidence",
        "confidence.bucket_high": "High (85-100%)",
        "confidence.bucket_medium": "Medium (65-84%)",
        "confidence.bucket_low": "Low (0-64%)",
        "status.processed": "Processed",
        "status.needs_review": "Review required",
        "status.failed": "Failed",
        "document_type.invoice": "Invoice",
        "document_type.receipt": "Receipt",
        "document_type.unknown": "Unknown",
        "severity.high": "High",
        "severity.medium": "Medium",
        "severity.low": "Low",
        "anomaly_kind.duplicate": "Duplicate",
        "anomaly_kind.amount_outlier": "Amount outlier",
        "anomaly_kind.arithmetic_mismatch": "Arithmetic mismatch",
        "anomaly_kind.missing_total": "Missing total",
        "anomaly_kind.missing_invoice_number": "Missing invoice #",
        "anomaly_kind.low_confidence": "Low confidence",
        "anomaly_kind.date_inconsistency": "Date inconsistency",
        "anomaly_kind.failed_extraction": "Failed extraction",
    },
    "tr": {
        "language.label": "Dil",
        "nav.group_overview": "Genel bakış",
        "nav.group_workspace": "Çalışma alanı",
        "nav.group_insights": "İçgörüler",
        "nav.overview": "Genel bakış",
        "nav.upload": "Yükle ve çıkar",
        "nav.documents": "Belgeler",
        "nav.analytics": "Analizler",
        "nav.anomalies": "Anomaliler",
        "nav.export": "Dışa aktarma",
        "sidebar.tagline": "Finans ekipleri için belge zekası",
        "sidebar.api_connected": "API bağlı",
        "sidebar.ai_enabled": "NVIDIA AI yedek analizi etkin",
        "sidebar.local_extraction": "Yerel veri çıkarma",
        "sidebar.api_unavailable": "API kullanılamıyor",
        "sidebar.api_hint": "Dashboard'u etkinleştirmek için FastAPI backend'ini başlatın.",
        "sidebar.backend": "Backend: {url}",
        "overview.title": "InvoiceFlow AI'a hoş geldiniz",
        "overview.subtitle": (
            "Borç hesapları sürecinizin gerçek zamanlı görünümü: çıkarılan belgeler, "
            "doğrulama durumu, harcama eğilimleri ve insan incelemesi bekleyen öğeler."
        ),
        "overview.empty": (
            "Henüz belge işlenmedi. İlk faturanızı eklemek için **Yükle ve çıkar** sayfasına gidin."
        ),
        "overview.documents": "Belgeler",
        "overview.total_processed": "Toplam işlenen",
        "overview.invoice_value": "Fatura değeri",
        "overview.invoice_value_help": "Fatura toplamlarının toplamı",
        "overview.needs_review": "İnceleme gerekli",
        "overview.needs_review_help": "İnsan kontrolü bekliyor",
        "overview.open_anomalies": "Açık anomaliler",
        "overview.high_severity_count": "{count} yüksek önem",
        "overview.upload_documents": "Belge yükle",
        "overview.browse_documents": "Belgeleri görüntüle",
        "overview.view_analytics": "Analizleri görüntüle",
        "overview.review_anomalies": "Anomalileri incele",
        "overview.monthly_spend": "Aylık harcama",
        "overview.monthly_spend_help": "Belge ayına göre gruplanmış fatura toplamları",
        "overview.no_spend": "Henüz tarihli harcama verisi yok.",
        "overview.workflow_status": "İş akışı durumu",
        "overview.workflow_status_help": "Belgelerin mevcut konumu",
        "overview.no_workflow": "Henüz iş akışı verisi yok.",
        "overview.recent_documents": "Son belgeler",
        "overview.recent_documents_help": "En son yüklenen sekiz belge",
        "overview.no_documents": "Henüz belge yok.",
        "overview.top_anomalies": "Önemli anomaliler",
        "overview.top_anomalies_help": "İncelenecek en yüksek önem düzeyindeki öğeler",
        "overview.no_anomalies": "Anomali tespit edilmedi.",
        "overview.more_anomalies": "Anomaliler sayfasında {count} tane daha var.",
        "upload.title": "Yükle ve çıkar",
        "upload.subtitle": (
            "Yönlendirmeli inceleme için tek bir belge yükleyin veya toplu modla bir klasörü "
            "işleyin. OCR, alan çıkarma, doğrulama ve güven puanlama birlikte çalışır."
        ),
        "upload.single_tab": ":material/description: Tek belge",
        "upload.batch_tab": ":material/library_books: Toplu yükleme",
        "upload.choose_file": "PDF veya görsel seçin",
        "upload.max_size_help": "Azami yükleme boyutu backend yapılandırmasıyla belirlenir.",
        "upload.preview": "Belge önizleme",
        "upload.file_size": "{name} - {size:.1f} KB",
        "upload.intelligence": "Belge analizi",
        "upload.intelligence_help": (
            "OCR, alan çıkarma, doğrulama ve güven puanlama birlikte çalışır."
        ),
        "upload.run": "Verileri çıkar",
        "upload.processing": "Belge işleniyor...",
        "upload.complete": "Veri çıkarma tamamlandı",
        "upload.summary": "Çıkarma özeti",
        "upload.rerun": "Yeniden çıkar",
        "upload.rerun_help": "Yerel OCR ve isteğe bağlı NVIDIA AI analizini yeniden çalıştırın.",
        "upload.reprocessing": "Belge yeniden işleniyor...",
        "upload.refreshed": "Veri çıkarma yenilendi",
        "upload.corrected_saved": "Düzeltilen sonuç kaydedildi",
        "upload.batch_help": (
            "Birden çok fatura ve makbuzu tek seferde yükleyin. Her belge bağımsız işlenir; "
            "tek bir hata diğerlerini durdurmaz."
        ),
        "upload.choose_files": "Birden çok PDF veya görsel seçin",
        "upload.files_ready": "{count} dosya işlenmeye hazır.",
        "upload.process_batch": "Toplu işle",
        "upload.processing_batch": "{count} belge işleniyor...",
        "upload.batch_complete": "Toplu işleme tamamlandı",
        "upload.total": "Toplam",
        "upload.succeeded": "Başarılı",
        "upload.failed": "Başarısız",
        "upload.unknown_vendor": "Bilinmeyen tedarikçi",
        "upload.no_number": "numara yok",
        "upload.batch_success_title": "{filename} -> {vendor} ({number})",
        "upload.batch_failed_title": "{filename} - başarısız",
        "upload.unknown_error": "Bilinmeyen hata",
        "documents.title": "Belgeler",
        "documents.subtitle": "İşlenen tüm fatura ve makbuzları arayın, filtreleyin ve inceleyin.",
        "documents.filters": "Filtreler",
        "documents.search": "Ara",
        "documents.search_placeholder": "Tedarikçi, fatura numarası, dosya adı",
        "documents.document_type": "Belge türü",
        "documents.status": "Durum",
        "documents.minimum_confidence": "Asgari güven",
        "documents.date_range": "Belge tarih aralığı",
        "documents.date_range_help": "Tüm belge tarihlerini dahil etmek için boş bırakın.",
        "documents.sort_by": "Sırala",
        "documents.descending": "Azalan",
        "documents.sort_created": "Son eklenen",
        "documents.sort_date": "Belge tarihi",
        "documents.sort_total": "Toplam tutar",
        "documents.sort_confidence": "Güven",
        "documents.sort_vendor": "Tedarikçi",
        "documents.match_count": "Mevcut filtrelerle {count} belge eşleşiyor",
        "documents.none": "Belge bulunamadı. Başlamak için bir belge yükleyin.",
        "documents.review": "Belge #{document_id} incelemesi",
        "documents.rerun_help": (
            "OCR, deterministik kurallar ve isteğe bağlı NVIDIA AI analizini yenileyin."
        ),
        "documents.updated": "Belge güncellendi",
        "documents.history": "Belge geçmişi",
        "documents.no_history": "Kaydedilmiş manuel düzeltme yok.",
        "documents.confirm_delete": "Kalıcı silmeyi onayla",
        "documents.delete": "Belgeyi sil",
        "documents.deleted": "Belge silindi",
        "analytics.title": "Analizler",
        "analytics.subtitle": (
            "Harcama eğilimleri, tedarikçi dağılımı, doğrulama durumu ve zaman içindeki vergi."
        ),
        "analytics.processed_documents": "İşlenen belgeler",
        "analytics.invoice_value": "Fatura değeri",
        "analytics.average_confidence": "Ortalama güven",
        "analytics.review_required": "İnceleme gerekli",
        "analytics.possible_duplicates": "Olası tekrarlar",
        "analytics.failed_extractions": "Başarısız çıkarmalar",
        "analytics.overview_tab": ":material/insights: Genel bakış",
        "analytics.vendors_tab": ":material/store: Tedarikçiler",
        "analytics.monthly_spending": "Aylık harcama",
        "analytics.no_monthly_spending": "Tarihli harcama verisi bulunmuyor.",
        "analytics.vendor_distribution": "Tedarikçi dağılımı",
        "analytics.no_vendor_data": "Tedarikçi verisi bulunmuyor.",
        "analytics.workflow_status": "İş akışı durumu",
        "analytics.no_workflow_data": "İş akışı verisi bulunmuyor.",
        "analytics.confidence_distribution": "Güven dağılımı",
        "analytics.tax_over_time": "Zaman içindeki vergi tutarı",
        "analytics.no_tax_data": "Tarihli vergi verisi bulunmuyor.",
        "analytics.no_vendor_data_yet": "Henüz tedarikçi verisi bulunmuyor.",
        "analytics.distinct_vendors": "Farklı tedarikçiler",
        "analytics.top_vendor": "Harcamaya göre lider tedarikçi",
        "analytics.top_vendor_amount": "Lider tedarikçi tutarı",
        "analytics.spend_by_vendor": "Tedarikçiye göre harcama",
        "analytics.top_15_vendors": "Toplam tutara göre ilk 15 tedarikçi",
        "analytics.vendor_detail": "Tedarikçi ayrıntıları",
        "analytics.documents_axis": "Belgeler",
        "analytics.month_axis": "Ay",
        "analytics.spend_axis": "Harcama",
        "analytics.total_amount_axis": "Toplam tutar",
        "anomalies.title": "Anomaliler",
        "anomalies.subtitle": (
            "Belgelerinizde otomatik işaretlenen sorunlar: tekrarlar, aritmetik uyuşmazlıklar, "
            "düşük güvenli çıkarmalar, eksik alanlar ve istatistiksel aykırı değerler."
        ),
        "anomalies.open": "Açık anomaliler",
        "anomalies.high": "Yüksek önem",
        "anomalies.medium": "Orta önem",
        "anomalies.low": "Düşük önem",
        "anomalies.none": (
            "Anomali tespit edilmedi. İşlenen tüm belgeler otomatik kontrolleri geçti."
        ),
        "anomalies.filter": "Filtre",
        "anomalies.severity": "Önem",
        "anomalies.type": "Tür",
        "anomalies.showing": "{total} anomalinin {filtered} tanesi gösteriliyor",
        "anomalies.no_match": "Mevcut filtrelerle eşleşen anomali yok.",
        "anomalies.jump": "Belgeye git",
        "anomalies.jump_help": "İşaretlenen belgenin tam incelemesini açın",
        "anomalies.document": "Belge",
        "anomalies.open_document": "Belgelerde aç",
        "export.title": "Dışa aktarma",
        "export.subtitle": (
            "Yapılandırılmış belge verilerini muhasebe, denetim veya sonraki analizler için indirin."
        ),
        "export.scope": "Dışa aktarma kapsamı",
        "export.all": "Tüm belgeler",
        "export.selected": "Seçilen belgeler",
        "export.documents": "Belgeler",
        "export.file_format": "Dosya biçimi",
        "export.select_one": "Dışa aktarmayı etkinleştirmek için en az bir belge seçin.",
        "export.download": "Dışa aktarımı indir",
        "common.all": "Tümü",
        "common.id": "Kimlik",
        "common.vendor": "Tedarikçi",
        "common.invoice_number": "Fatura numarası",
        "common.invoice_short": "Fatura no.",
        "common.type": "Tür",
        "common.document_date": "Belge tarihi",
        "common.currency": "Para birimi",
        "common.total": "Toplam",
        "common.confidence": "Güven",
        "common.status": "Durum",
        "common.tax": "Vergi",
        "common.docs": "Belge",
        "common.average": "Ort.",
        "common.average_confidence": "Ort. güven",
        "common.last_document": "Son belge",
        "common.currencies": "Para birimleri",
        "common.detail": "Ayrıntı",
        "common.doc_id": "Belge kimliği",
        "components.processing_confidence": "İşleme güveni",
        "components.document_type": "Belge türü",
        "components.total_amount": "Toplam tutar",
        "components.line_items": "Kalemler",
        "components.validation_passed": "Finansal doğrulama başarılı.",
        "components.validation_attention": (
            "Finansal doğrulama: {count} öğe dikkat gerektiriyor"
        ),
        "components.vendor": "Tedarikçi veya satıcı",
        "components.invoice_number": "Fatura numarası",
        "components.receipt_number": "Makbuz numarası",
        "components.invoice_date": "Fatura tarihi",
        "components.due_date": "Son ödeme tarihi",
        "components.currency": "Para birimi",
        "components.subtotal": "Ara toplam",
        "components.tax_vat": "Vergi / KDV",
        "components.discount": "İndirim",
        "components.total_amount_input": "Toplam tutar",
        "components.payment_method": "Ödeme yöntemi",
        "components.customer_name": "Müşteri adı",
        "components.vendor_address": "Tedarikçi adresi",
        "components.customer_address": "Müşteri adresi",
        "components.description": "Açıklama",
        "components.quantity": "Miktar",
        "components.unit_price": "Birim fiyat",
        "components.tax": "Vergi",
        "components.line_total": "Kalem toplamı",
        "components.workflow_status": "İş akışı durumu",
        "components.save": "Düzeltilen sonucu kaydet",
        "components.not_detected": "Tespit edilmedi",
        "confidence.high": "Yüksek güven",
        "confidence.medium": "Orta güven",
        "confidence.low": "Düşük güven",
        "confidence.bucket_high": "Yüksek (%85-100)",
        "confidence.bucket_medium": "Orta (%65-84)",
        "confidence.bucket_low": "Düşük (%0-64)",
        "status.processed": "İşlendi",
        "status.needs_review": "İnceleme gerekli",
        "status.failed": "Başarısız",
        "document_type.invoice": "Fatura",
        "document_type.receipt": "Makbuz",
        "document_type.unknown": "Bilinmiyor",
        "severity.high": "Yüksek",
        "severity.medium": "Orta",
        "severity.low": "Düşük",
        "anomaly_kind.duplicate": "Tekrar",
        "anomaly_kind.amount_outlier": "Tutar aykırı değeri",
        "anomaly_kind.arithmetic_mismatch": "Aritmetik uyuşmazlık",
        "anomaly_kind.missing_total": "Eksik toplam",
        "anomaly_kind.missing_invoice_number": "Eksik fatura numarası",
        "anomaly_kind.low_confidence": "Düşük güven",
        "anomaly_kind.date_inconsistency": "Tarih tutarsızlığı",
        "anomaly_kind.failed_extraction": "Başarısız veri çıkarma",
    },
}

_TR_MESSAGE_TRANSLATIONS = {
    "Low OCR quality": "Düşük OCR kalitesi",
    "Invoice number missing": "Fatura numarası eksik",
    "Total amount missing": "Toplam tutar eksik",
    "Subtotal must be positive": "Ara toplam pozitif olmalıdır",
    "Tax must be positive": "Vergi pozitif olmalıdır",
    "Discount must be positive": "İndirim pozitif olmalıdır",
    "Total must be positive": "Toplam pozitif olmalıdır",
    "Due date is earlier than invoice date": (
        "Son ödeme tarihi fatura tarihinden daha erken"
    ),
    "Total does not match subtotal + tax - discount": (
        "Toplam, ara toplam + vergi - indirim ile eşleşmiyor"
    ),
    "Currency could not be detected": "Para birimi tespit edilemedi",
    "Possible duplicate invoice": "Olası tekrar fatura",
    "Processing confidence is below the review threshold": (
        "İşleme güveni inceleme eşiğinin altında"
    ),
    "Extraction failed; document needs manual entry.": (
        "Veri çıkarma başarısız; belge manuel giriş gerektiriyor."
    ),
    "Possible duplicate of an existing vendor and invoice-number pair.": (
        "Mevcut bir tedarikçi ve fatura numarası çiftiyle olası tekrar."
    ),
    "No total amount was extracted.": "Toplam tutar çıkarılamadı.",
    "Invoice is missing an invoice number.": "Faturada fatura numarası eksik.",
    "Subtotal + tax - discount does not equal the total.": (
        "Ara toplam + vergi - indirim, toplam tutara eşit değil."
    ),
    "Due date is earlier than the invoice date.": (
        "Son ödeme tarihi fatura tarihinden daha erken."
    ),
    "The InvoiceFlow API is unavailable. Start the FastAPI backend and try again.": (
        "InvoiceFlow API kullanılamıyor. FastAPI backend'ini başlatıp yeniden deneyin."
    ),
}

_DYNAMIC_TR_MESSAGES = (
    (
        re.compile(r"Confidence (?P<score>\d+)% is below the (?P<threshold>\d+)% threshold\."),
        lambda match: (
            f"Güven skoru %{match.group('score')}, %{match.group('threshold')} eşiğinin altında."
        ),
    ),
    (
        re.compile(
            r"Total (?P<total>.+?) is unusual for this vendor \(mean (?P<mean>.+?)\)\."
        ),
        lambda match: (
            f"Toplam {match.group('total')}, bu tedarikçi için olağan dışı "
            f"(ortalama {match.group('mean')})."
        ),
    ),
    (
        re.compile(r"API request failed with status (?P<status>\d+)\."),
        lambda match: f"API isteği {match.group('status')} durum koduyla başarısız oldu.",
    ),
)


def get_language() -> str:
    language = st.session_state.get("lang", DEFAULT_LANGUAGE)
    return language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def set_language(language: str) -> None:
    st.session_state["lang"] = (
        language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    )


def t(key: str, **values: object) -> str:
    language = get_language()
    template = TRANSLATIONS.get(language, {}).get(key)
    if template is None:
        template = TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    return template.format(**values) if values else template


def status_label(value: str) -> str:
    return _technical_label("status", value)


def document_type_label(value: str) -> str:
    return _technical_label("document_type", value)


def severity_label(value: str) -> str:
    return _technical_label("severity", value)


def anomaly_kind_label(value: str) -> str:
    return _technical_label("anomaly_kind", value)


def confidence_bucket_label(value: str) -> str:
    keys = {
        "High (85-100%)": "confidence.bucket_high",
        "Medium (65-84%)": "confidence.bucket_medium",
        "Low (0-64%)": "confidence.bucket_low",
    }
    return t(keys[value]) if value in keys else value


def translate_message(message: str) -> str:
    if get_language() != "tr":
        return message
    if message in _TR_MESSAGE_TRANSLATIONS:
        return _TR_MESSAGE_TRANSLATIONS[message]
    for pattern, formatter in _DYNAMIC_TR_MESSAGES:
        match = pattern.fullmatch(message)
        if match:
            return formatter(match)
    return message


def _technical_label(prefix: str, value: str) -> str:
    key = f"{prefix}.{value}"
    translated = TRANSLATIONS.get(get_language(), {}).get(key)
    if translated is None:
        translated = TRANSLATIONS[DEFAULT_LANGUAGE].get(key)
    return translated if translated is not None else value.replace("_", " ")
