"""Executes the example notebooks and exports them as HTML pages with live widgets.

Writes ``apps/docs/public/notebooks/<name>.html``, which Astro serves as is. The exported widget
state includes the widget bundle, so the pages run the real components with no kernel. A cell that
raises fails the build.

Run from anywhere, after ``pnpm build``::

    uv run --isolated --no-project --with ./packages/python --with-requirements apps/docs/requirements.txt \
        -- python apps/docs/scripts/render_notebooks.py
"""

from __future__ import annotations

import pathlib
import re

import nbformat
from nbconvert import HTMLExporter
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = pathlib.Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "packages" / "python" / "examples"
OUTPUT = ROOT / "apps" / "docs" / "public" / "notebooks"

#: Pinned: nbconvert's default is the latest release of any major version.
WIDGET_MANAGER_URL = "https://cdn.jsdelivr.net/npm/@jupyter-widgets/html-manager@1.0.15/dist/embed-amd.js"

STATE_SCRIPT = '<script type="application/vnd.jupyter.widget-state+json">'


def render(path: pathlib.Path) -> str:
    notebook = nbformat.read(path, as_version=4)
    ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(
        notebook, {"metadata": {"path": str(path.parent)}}
    )
    # Links between the notebooks should lead to their exported pages.
    for cell in notebook.cells:
        if cell.cell_type == "markdown":
            cell.source = re.sub(r"\]\((\w+)\.ipynb\)", r"](\1.html)", cell.source)

    exporter = HTMLExporter(widget_renderer_url=WIDGET_MANAGER_URL)
    title = re.search(r"^# (.+)$", notebook.cells[0].source, re.MULTILINE)
    resources = {"metadata": {"name": title.group(1) if title else path.stem}}
    html, _ = exporter.from_notebook_node(notebook, resources=resources)
    if STATE_SCRIPT not in html:
        raise RuntimeError(f"{path.name}: the export has no widget state, so its widgets would not render")
    return html


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for path in sorted(EXAMPLES.glob("*.ipynb")):
        target = OUTPUT / f"{path.stem}.html"
        target.write_text(render(path), encoding="utf-8")
        print(f"{path.relative_to(ROOT)} -> {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
