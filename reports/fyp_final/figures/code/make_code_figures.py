"""Render editor-style screenshots of the project's key functions for Appendix F (sample code).

Each image shows the file name and the function exactly as it is in the repository, with its real line numbers.
Run: .venv/bin/python reports/fyp_final/figures/code/make_code_figures.py
"""
from __future__ import annotations

import ast
import os
import tempfile

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
OUT = os.path.dirname(os.path.abspath(__file__))

# (output name, file, function [, class for methods], caption)
FUNCS = [
    ("code_01_total_return_index", "lab/fyp_features.py", "total_return_index", None),
    ("code_02_fundamental_rows", "lab/fyp_features.py", "fundamental_rows", None),
    ("code_03_rank_transform", "lab/fyp_features.py", "rank_transform", None),
    ("code_04_train_rows_walk_forward", "lab/fyp_models.py", ["train_rows", "walk_forward"], None),
    ("code_05_fit_predict", "lab/fyp_models.py", "_fit_predict", None),
    ("code_06_momrisk", "lab/fyp_models.py", "momrisk", None),
    ("code_07_r1_exposure", "lab/fyp_rq.py", "r1_exposure", None),
    ("code_08_reliability_indicators", "lab/fyp_rq.py", "reliability_indicators", None),
    ("code_09_shap_values", "lab/fyp_shap.py", "shap_values", None),
    ("code_10_future_corruption_test", "tests/test_benchmark_eval.py", "test_features_ignore_future_prices", None),
    ("code_11_update_checks", "lab/fyp_update.py", "check_month", None),
]


def source_lines(path: str, names) -> tuple[int, int]:
    tree = ast.parse(open(path, encoding="utf-8").read())
    names = [names] if isinstance(names, str) else names
    found = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names]
    assert len(found) == len(names), (path, names)
    start = min((n.decorator_list[0].lineno if n.decorator_list else n.lineno) for n in found)
    return start, max(n.end_lineno for n in found)


def main() -> None:
    from playwright.sync_api import sync_playwright
    css = HtmlFormatter(style="default").get_style_defs(".hl")
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for out, rel, names, _ in FUNCS:
            path = os.path.join(ROOT, rel)
            a, z = source_lines(path, names)
            lines = open(path, encoding="utf-8").read().split("\n")[a - 1:z]
            code = highlight("\n".join(lines), PythonLexer(), HtmlFormatter(cssclass="hl", linenos="table", linenostart=a))
            page = f"""<html><head><style>{css}
              body {{ margin:0; background:#ffffff; font-family: Menlo, Consolas, monospace; }}
              .frame {{ display:inline-block; border:1px solid #c9c9c9; border-radius:6px; overflow:hidden; }}
              .bar {{ background:#f0f0f0; border-bottom:1px solid #d6d6d6; padding:7px 12px; font: 13px Menlo, monospace; color:#333; }}
              .hl pre, .linenos pre {{ font-size:13px; line-height:1.45; margin:0; }}
              .hltable td {{ padding: 8px 12px; vertical-align: top; }}
              .linenos {{ background:#fafafa; color:#999; text-align:right; border-right:1px solid #e3e3e3; }}
            </style></head><body><div class="frame"><div class="bar">{rel}</div>{code}</div></body></html>"""
            with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
                f.write(page)
            pg = b.new_page(viewport={"width": 1400, "height": 800}, device_scale_factor=2)
            pg.goto("file://" + f.name)
            pg.locator(".frame").screenshot(path=os.path.join(OUT, f"{out}.png"))
            pg.close()
            os.remove(f.name)
            print("wrote", out, f"({rel}, lines {a}-{z})")
        b.close()


if __name__ == "__main__":
    main()
