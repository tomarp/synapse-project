"""Build the Open Research Europe submission: manuscript_ORE.docx in the official ORE Word template.

Reads source/manuscript.tex (the single source of the text), inlines the generated numbers of the software paper and of
the Data Descriptor (\\n... macros), and fills the template with build_docx.build(). Figures for the separate upload are
in figures/ (made by make_figures.py).

Usage (from this folder):  ../../../.venv/bin/python build_submission.py
"""
from __future__ import annotations

import re
from pathlib import Path

from build_docx import PAPER, build

DD_NUMBERS = PAPER.parents[1] / "data_descriptor_sdata" / "manuscript" / "generated" / "numbers.tex"
SOURCE = PAPER / "source"


def flat_tex() -> str:
    numbers = {}
    for f in (SOURCE / "generated" / "numbers.tex", DD_NUMBERS):
        numbers.update(dict(re.findall(r"\\newcommand\{\\(n[A-Za-z]+)\}\{(.*)\}\n", f.read_text())))
    tex = re.sub(r"\\input\{[^}]*numbers\.tex\}\n", "", (SOURCE / "manuscript.tex").read_text())
    for name in sorted(numbers, key=len, reverse=True):
        tex = re.sub(rf"\\{name}(?![A-Za-z])(\{{\}})?", lambda m, v=numbers[name]: v, tex)   # inserted literally
    left = sorted(set(re.findall(r"\\n[A-Z][A-Za-z]+", tex)))
    if left:
        raise SystemExit(f"undefined number macros: {left}")
    return tex


if __name__ == "__main__":
    build(flat_tex())
