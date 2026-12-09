"""Render the protocols.io copy sheet (SYNAPSE_protocols_io.md) as a Word file for copy-and-paste into the editor.

Step numbers are written as plain text (not Word list numbering), so that pasted steps keep their numbers and the
protocols.io option "Paste from a text file -> Each number is a step" splits them correctly.

Usage:  python build_protocol.py   (requires python-docx; SYNAPSE_PROTOCOL_DIR overrides the folder)
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor

HERE = Path(os.environ.get("SYNAPSE_PROTOCOL_DIR", Path(__file__).resolve().parent)).resolve()
SRC = HERE / "SYNAPSE_protocols_io.md"
OUT = HERE / "SYNAPSE_protocols_io.docx"
INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`.+?`)")


def runs(par, text: str) -> None:
    for part in INLINE.split(text):
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = "Consolas"
        elif part:
            par.add_run(part)


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)          # front matter
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(11)
    st.paragraph_format.space_after = Pt(6)
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        first = lines[0]
        if first.strip() == "---":
            continue
        if first.startswith("#"):
            level = len(first) - len(first.lstrip("#"))
            h = doc.add_heading(first.lstrip("#").strip(), level=min(level, 3))
            if first.lstrip("#").strip().startswith("▸"):
                for r in h.runs:
                    r.font.color.rgb = RGBColor(0x80, 0x30, 0x00)
            continue
        if all(l.startswith("- ") for l in lines):
            for l in lines:
                runs(doc.add_paragraph(style="List Bullet"), l[2:])
            continue
        if re.match(r"\d+\. ", first):
            items = re.split(r"\n(?=\d+\. )", block)
            for it in items:
                runs(doc.add_paragraph(), " ".join(it.splitlines()))
            continue
        runs(doc.add_paragraph(), " ".join(lines))
    doc.save(OUT)
    print(f"built {OUT.name}")


if __name__ == "__main__":
    main()
