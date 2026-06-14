from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


def test_streamlit_pdf_extra_is_a_runtime_dependency() -> None:
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()

    assert any(requirement.lower().startswith("streamlit[pdf]>=") for requirement in requirements)
    assert "streamlit-pdf>=1.0.8,<2.0" in requirements


def test_streamlit_pdf_component_loads() -> None:
    app = AppTest.from_string(
        "import streamlit as st\nst.pdf(b'%PDF-1.4\\n%%EOF', height=300)\nst.success('pdf-ready')\n"
    )

    app.run(timeout=10)

    assert not app.exception
    assert [message.value for message in app.success] == ["pdf-ready"]
