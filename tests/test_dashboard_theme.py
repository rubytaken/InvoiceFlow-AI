from __future__ import annotations

from dashboard import theme


def test_material_icon_html_converts_streamlit_syntax() -> None:
    assert (
        theme.material_icon_html(":material/table_view:")
        == '<span class="if-icon" aria-hidden="true">table_view</span>'
    )
    assert theme.material_icon_html("not-an-icon") == ""


def test_page_hero_escapes_copy_and_renders_material_icon(monkeypatch) -> None:
    rendered: list[str] = []

    def capture_markdown(body: str, **_kwargs) -> None:
        rendered.append(body)

    monkeypatch.setattr(theme.st, "markdown", capture_markdown)

    theme.page_hero(
        icon=":material/dashboard:",
        title="<InvoiceFlow>",
        subtitle='Review "ACME" & partners',
    )

    html = rendered[0]
    assert ":material/dashboard:" not in html
    assert ">dashboard</span>" in html
    assert "&lt;InvoiceFlow&gt;" in html
    assert "Review &quot;ACME&quot; &amp; partners" in html


def test_stat_card_escapes_all_user_visible_copy(monkeypatch) -> None:
    rendered: list[str] = []
    monkeypatch.setattr(
        theme.st,
        "markdown",
        lambda body, **_kwargs: rendered.append(body),
    )

    theme.stat_card(
        "<Documents>",
        "8 & counting",
        help_text='"Processed"',
        icon=":material/description:",
    )

    html = rendered[0]
    assert ":material/description:" not in html
    assert ">description</span>" in html
    assert "&lt;Documents&gt;" in html
    assert "8 &amp; counting" in html
    assert "&quot;Processed&quot;" in html
