"""Build the arXiv submission of the SYNAPSE software paper from the single LaTeX source.

Writes studies/platform_ore/manuscript/arxiv/:
  main.tex, figures/*.pdf        the source to upload (also packed as synapse_arxiv_source.zip)
  main_preview.pdf               local pdflatex build, for checking (arXiv compiles its own)
  arxiv_metadata.txt             title, author, abstract (plain text), comments and suggested categories

The arXiv version keeps the blocks marked %<*arxiv> ... %</arxiv>, drops %<*ore> ... %</ore>, inlines the generated
numbers, removes all comments (arXiv publishes the source), numbers the references in order of first citation and
fails if the build leaves undefined references or citations.

Usage (from this folder):  ../../../.venv/bin/python build_arxiv.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import zipfile

from build_docx import PAPER, expand_macros, inline, Ctx
from build_submission import flat_tex

OUT = PAPER / "arxiv"


def strip_comments(tex: str) -> str:
    out = []
    for line in tex.splitlines():
        if line.lstrip().startswith("%"):
            continue
        out.append(re.sub(r"(?<!\\)%.*$", "", line).rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)) + "\n"


def order_bibliography(tex: str) -> str:
    head, rest = tex.split("\\begin{thebibliography}{99}", 1)
    bib, tail = rest.split("\\end{thebibliography}", 1)
    items = dict(re.findall(r"\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem|\Z)", bib, re.S))
    order = []
    for keys in re.findall(r"\\cite\{([^}]+)\}", head):
        for k in (k.strip() for k in keys.split(",")):
            if k not in order:
                order.append(k)
    missing = [k for k in order if k not in items]
    if missing:
        raise SystemExit(f"cited but not in the bibliography: {missing}")
    unused = [k for k in items if k not in order]
    if unused:
        raise SystemExit(f"in the bibliography but not cited: {unused}")
    preamble = bib[: bib.index("\\bibitem")]
    body = "".join(f"\\bibitem{{{k}}}{items[k].rstrip()}\n" for k in order)
    return head + "\\begin{thebibliography}{99}" + preamble + body + "\\end{thebibliography}" + tail


def plain_abstract(tex: str) -> str:
    """The arXiv abstract as plain text for the submission form (numbers and macros expanded)."""
    body = expand_macros(tex)
    a = body.index("\\section*{Abstract}") + len("\\section*{Abstract}")
    text = body[a: body.index("\\textbf{Keywords:}")]
    return "".join(t for t, _ in inline(" ".join(text.split()), Ctx())).replace("\u00a0", " ")


def main() -> None:
    tex = flat_tex()
    tex = re.sub(r"^%<\*ore>\n.*?^%</ore>\n", "", tex, flags=re.S | re.M)
    tex = re.sub(r"^%</?arxiv>\n", "", tex, flags=re.M)
    tex = strip_comments(tex)
    tex = order_bibliography(tex)
    tex = tex.replace("{../figures/", "{figures/")
    tex = "\\pdfoutput=1\n" + tex
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "figures").mkdir(parents=True)
    (OUT / "main.tex").write_text(tex)
    figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^]]*\])?\{figures/([^}]+)\}", tex)))
    for f in figs:
        shutil.copy2(PAPER / "figures" / f, OUT / "figures" / f)
    with tempfile.TemporaryDirectory() as tmp:                     # compile a copy, keep the folder clean
        shutil.copy2(OUT / "main.tex", tmp)
        shutil.copytree(OUT / "figures", f"{tmp}/figures")
        for _ in range(3):
            subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], cwd=tmp,
                           check=True, capture_output=True)
        log = open(f"{tmp}/main.log", encoding="latin-1").read()
        problems = re.findall(r"(LaTeX Warning: (?:Reference|Citation)[^\n]*|LaTeX Warning: There were undefined[^\n]*)", log)
        overfull = [float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log)]
        if problems:
            raise SystemExit("\n".join(problems))
        shutil.copy2(f"{tmp}/main.pdf", OUT / "main_preview.pdf")
        pages = int(re.search(r"Output written on main\.pdf \((\d+) pages", log).group(1))
    with zipfile.ZipFile(OUT / "synapse_arxiv_source.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(OUT / "main.tex", "main.tex")
        for f in figs:
            z.write(OUT / "figures" / f, f"figures/{f}")
    abstract = plain_abstract(tex)
    title = " ".join(re.search(r"\{\\LARGE\\bfseries (.*?)\\par\}", tex, re.S).group(1).split())
    n_fig = len(figs)
    n_tab = len(re.findall(r"\\begin\{table\}", tex))
    (OUT / "arxiv_metadata.txt").write_text(
        f"Title:\n{title}\n\nAuthors:\nPuneet Tomar\n\n"
        f"Abstract ({len(abstract)} characters; arXiv limit 1920):\n{abstract}\n\n"
        f"Comments:\n{pages} pages, {n_fig} figures, {n_tab} table. Software: https://github.com/tomarp/synapse-platform "
        f"(archived release: https://doi.org/10.5281/zenodo.24733875)\n\n"
        "Primary category:\ncs.HC (Human-Computer Interaction)\n\nOptional cross-list:\ncs.SE (Software Engineering)\n\n"
        "ACM classes (optional field):\nH.5.2; J.4\n\n"
        "Licence:\nCC BY 4.0 (compatible with later publication in Open Research Europe)\n\n"
        "Upload:\nsynapse_arxiv_source.zip (main.tex and figures/; compiled by arXiv with pdflatex)\n")
    if len(abstract) > 1920:
        raise SystemExit(f"abstract too long for arXiv: {len(abstract)} characters")
    print(f"{OUT}: {pages} pages, {n_fig} figures; abstract {len(abstract)} characters; "
          f"largest overfull box {max(overfull, default=0):.1f} pt")


if __name__ == "__main__":
    main()
