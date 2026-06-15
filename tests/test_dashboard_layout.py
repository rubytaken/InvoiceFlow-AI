from __future__ import annotations

import ast
from pathlib import Path


APP_PATH = Path(__file__).parents[1] / "dashboard" / "streamlit_app.py"
THEME_PATH = Path(__file__).parents[1] / "dashboard" / "theme.py"


def test_language_switcher_lives_in_sidebar_and_not_main_content() -> None:
    tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
    sidebar_controls = 0
    main_controls = 0

    for node in tree.body:
        if isinstance(node, ast.With) and _is_sidebar_context(node):
            sidebar_controls += _count_segmented_controls(node)
        else:
            main_controls += _count_segmented_controls(node)

    assert sidebar_controls == 1
    assert main_controls == 0


def test_theme_has_no_obsolete_top_right_language_css() -> None:
    source = THEME_PATH.read_text(encoding="utf-8")

    assert ".if-lang-row" not in source


def _is_sidebar_context(node: ast.With) -> bool:
    context = node.items[0].context_expr
    return (
        isinstance(context, ast.Attribute)
        and isinstance(context.value, ast.Name)
        and context.value.id == "st"
        and context.attr == "sidebar"
    )


def _count_segmented_controls(node: ast.AST) -> int:
    return sum(
        1
        for child in ast.walk(node)
        if isinstance(child, ast.Call)
        and isinstance(child.func, ast.Attribute)
        and isinstance(child.func.value, ast.Name)
        and child.func.value.id == "st"
        and child.func.attr == "segmented_control"
    )
