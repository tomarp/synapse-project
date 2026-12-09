"""Assemble the Scientific Data submission: one standalone .tex (numbers and tables inlined, no \\input), the figure
files, the compiled PDF and synapse_code.zip (all files tracked in the project repository, for the reviewers).

Usage (from this folder):  ../../../.venv/bin/python build_submission.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import zipfile
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1] / "manuscript"
OUT = PAPER / "submission"
CODE = Path(__file__).resolve().parents[3]                      # project repository (git root)


def flatten(tex: str) -> str:
    numbers = dict(re.findall(r"\\newcommand\{\\(n[A-Za-z]+)\}\{(.*)\}\n", (PAPER / "generated" / "numbers.tex").read_text()))
    tex = tex.replace("\\input{generated/numbers.tex}\n", "")
    tex = re.sub(r"\\input\{(generated/table_[a-z]+\.tex)\}", lambda m: (PAPER / m.group(1)).read_text().strip(), tex)
    for name in sorted(numbers, key=len, reverse=True):
        tex = re.sub(rf"\\{name}(?![A-Za-z])(\{{\}})?", lambda m, v=numbers[name]: v, tex)
    leftover = re.findall(r"\\n[A-Z][A-Za-z]+", tex)
    if leftover:
        raise SystemExit(f"undefined number macros: {sorted(set(leftover))}")
    return tex.replace("{figures/", "{")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in list(OUT.glob("manuscript.*")) + list(OUT.glob("fig*.pdf")) + [OUT / "synapse_code.zip"]:
        f.unlink(missing_ok=True)              # regenerate these; keep the cover letter and checklist written by hand
    (OUT / "manuscript.tex").write_text(flatten((PAPER / "manuscript.tex").read_text()))
    for f in sorted((PAPER / "figures").glob("fig*.pdf")):
        shutil.copy2(f, OUT / f.name)
    for _ in range(2):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "manuscript.tex"], cwd=OUT,
                       check=True, capture_output=True)
    for f in OUT.glob("manuscript.*"):
        if f.suffix not in (".tex", ".pdf"):
            f.unlink()
    tracked = subprocess.run(["git", "ls-files"], cwd=CODE, check=True, capture_output=True, text=True).stdout.split()
    with zipfile.ZipFile(OUT / "synapse_code.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in tracked:
            if (CODE / f).is_file():                # tracked files removed from the working tree are left out
                z.write(CODE / f, f"synapse-code/{f}")
    print(f"submission: {OUT}")


if __name__ == "__main__":
    main()
