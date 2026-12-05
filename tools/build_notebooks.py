"""Convert notebook sources (notebooks/fyp_lseg/src/*.py, '# %%' cells) to .ipynb and execute them.

Markdown cells start with '# %% [markdown]' and every line is a '# ' comment. Executing from a clean
kernel proves each notebook runs top to bottom. Outputs (aggregates and charts only) are saved.

Usage: .venv/bin/python tools/build_notebooks.py [name_prefix ...]   e.g. 01 02
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "notebooks/fyp_lseg/src"
OUT = ROOT / "notebooks/fyp_lseg"


def to_notebook(py: Path) -> nbformat.NotebookNode:
    cells, kind, buf = [], None, []

    def flush():
        if kind is None:
            return
        text = "\n".join(buf).strip("\n")
        if kind == "md":
            text = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in text.splitlines())
            cells.append(nbformat.v4.new_markdown_cell(text))
        elif text:
            cells.append(nbformat.v4.new_code_cell(text))

    for line in py.read_text().splitlines():
        if line.startswith("# %%"):
            flush()
            kind, buf = ("md" if "[markdown]" in line else "code"), []
        else:
            buf.append(line)
    flush()
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return nb


def main(prefixes: list[str]) -> None:
    for py in sorted(SRC.glob("*.py")):
        if prefixes and not any(py.name.startswith(p) for p in prefixes):
            continue
        nb = to_notebook(py)
        t0 = time.time()
        NotebookClient(nb, timeout=None, kernel_name="python3",
                       resources={"metadata": {"path": str(ROOT)}}).execute()
        out = OUT / (py.stem + ".ipynb")
        nbformat.write(nb, out)
        print(f"{out.relative_to(ROOT)}: {len(nb.cells)} cells, executed in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
