from __future__ import annotations

from dashboard import i18n


def test_t_uses_session_language_and_formats_values(monkeypatch) -> None:
    monkeypatch.setattr(i18n.st, "session_state", {"lang": "tr"})

    assert i18n.get_language() == "tr"
    assert i18n.t("documents.match_count", count=3) == "Mevcut filtrelerle 3 belge eşleşiyor"


def test_set_language_accepts_supported_values_and_defaults_to_english(monkeypatch) -> None:
    state: dict[str, str] = {}
    monkeypatch.setattr(i18n.st, "session_state", state)

    i18n.set_language("tr")
    assert state["lang"] == "tr"

    i18n.set_language("de")
    assert state["lang"] == "en"


def test_t_falls_back_to_english_and_then_to_key(monkeypatch) -> None:
    monkeypatch.setattr(i18n.st, "session_state", {"lang": "de"})

    assert i18n.t("nav.overview") == "Overview"
    assert i18n.t("missing.translation.key") == "missing.translation.key"


def test_technical_labels_keep_values_stable(monkeypatch) -> None:
    monkeypatch.setattr(i18n.st, "session_state", {"lang": "tr"})

    assert i18n.status_label("needs_review") == "İnceleme gerekli"
    assert i18n.document_type_label("invoice") == "Fatura"
    assert i18n.severity_label("high") == "Yüksek"
    assert i18n.anomaly_kind_label("arithmetic_mismatch") == "Aritmetik uyuşmazlık"
    assert i18n.status_label("custom_status") == "custom status"


def test_translate_message_handles_exact_and_dynamic_backend_messages(monkeypatch) -> None:
    monkeypatch.setattr(i18n.st, "session_state", {"lang": "tr"})

    assert i18n.translate_message("Low OCR quality") == "Düşük OCR kalitesi"
    assert (
        i18n.translate_message("Confidence 42% is below the 75% threshold.")
        == "Güven skoru %42, %75 eşiğinin altında."
    )
    assert (
        i18n.translate_message("Total 9000.00 is unusual for this vendor (mean 1200.00).")
        == "Toplam 9000.00, bu tedarikçi için olağan dışı (ortalama 1200.00)."
    )
    assert i18n.translate_message("Unrecognized backend detail") == "Unrecognized backend detail"


def test_translate_message_leaves_english_messages_unchanged(monkeypatch) -> None:
    monkeypatch.setattr(i18n.st, "session_state", {"lang": "en"})

    message = "Possible duplicate invoice"

    assert i18n.translate_message(message) == message
