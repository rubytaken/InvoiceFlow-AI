from __future__ import annotations

import ast
import sys
from pathlib import Path


ROOT = Path(__file__).parents[1]
APP_PATH = ROOT / "dashboard" / "streamlit_app.py"
THEME_PATH = ROOT / "dashboard" / "theme.py"


def test_streamlit_entrypoint_adds_repository_root_to_python_path() -> None:
    tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
    first_dashboard_import = next(
        index
        for index, node in enumerate(tree.body)
        if isinstance(node, ast.ImportFrom) and node.module.startswith("dashboard")
    )
    bootstrap = ast.Module(body=tree.body[:first_dashboard_import], type_ignores=[])
    original_path = sys.path.copy()

    try:
        sys.path = [
            entry
            for entry in sys.path
            if Path(entry or ".").resolve() != ROOT.resolve()
        ]
        exec(
            compile(bootstrap, APP_PATH, "exec"),
            {"__file__": str(APP_PATH)},
        )

        assert str(ROOT) in sys.path
    finally:
        sys.path = original_path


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
