"""Build the Open Research Europe submission in the official ORE Word template from the LaTeX source.

The LaTeX manuscript (studies/platform_ore/manuscript/source/manuscript.tex) is the single source; build_submission.py
inlines its generated numbers and calls build(), which fills the official template (source/ORE-ManuscriptTemplate.docx,
https://ore-assets.web.cern.ch/files/ORE-ManuscriptTemplate.docx) and writes manuscript_ORE.docx. The template's styles,
page layout, header and footer are kept; its guidance text is replaced.
"""
from __future__ import annotations

import copy
import re
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PAPER = Path(__file__).resolve().parents[1] / "manuscript"
TEMPLATE = PAPER / "source" / "ORE-ManuscriptTemplate.docx"
OUT = PAPER / "manuscript_ORE.docx"
TEXT_WIDTH_CM = 16.9
MONO = "Courier New"

# ----------------------------------------------------------------------------------------------- LaTeX inline -> runs
ACCENTS = {r"\'e": "é", r"\'E": "É", r'\"o': "ö", r'\"u': "ü", r'\"a': "ä", r"\o{}": "ø", r"\l{}": "ł"}


def expand_macros(tex: str) -> str:
    """Expand argument-free \\newcommand definitions of the preamble (e.g. \\SwVersion)."""
    defs = {}
    for m in re.finditer(r"\\newcommand\{\\(\w+)\}\{", tex):
        i, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(tex[i], 0)
            i += 1
        defs[m.group(1)] = tex[m.end(): i - 1]
    body = tex[tex.index("\\begin{document}"):]
    for _ in range(3):
        for name in sorted(defs, key=len, reverse=True):
            body = re.sub(rf"\\{name}(?![A-Za-z])(\{{\}})?", lambda _m, v=defs[name]: v, body)
    return body


def read_group(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{': return the balanced group content and the index after it."""
    assert s[i] == "{", s[i:i + 30]
    depth, j = 1, i + 1
    while depth:
        if s[j] == "\\":
            j += 2
            continue
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        j += 1
    return s[i + 1: j - 1], j


def plain(s: str) -> str:
    s = s.replace("\\ldots", "\u2026")
    for a, b in ACCENTS.items():
        s = s.replace(a, b)
    s = (s.replace("---", "\u2014").replace("--", "\u2013").replace("``", "\u201c").replace("''", "\u201d")
         .replace("~", "\u00a0").replace("\\%", "%").replace("\\&", "&").replace("\\_", "_").replace("\\#", "#")
         .replace("\\ldots", "\u2026").replace("\\,", "\u2009").replace("\\allowbreak", "").replace("\\textless", "<"))
    return s


class Ctx:
    def __init__(self):
        self.cites: list[str] = []
        self.labels: dict[str, str] = {}

    def cite(self, keys: str) -> str:
        nums = []
        for k in [k.strip() for k in keys.split(",")]:
            if k not in self.cites:
                self.cites.append(k)
            nums.append(self.cites.index(k) + 1)
        return ",".join(str(n) for n in nums)


def inline(s: str, ctx: Ctx, fmt: dict | None = None) -> list[tuple[str, dict]]:
    """Parse inline LaTeX into (text, format) runs."""
    fmt = fmt or {}
    out: list[tuple[str, dict]] = []
    buf = ""

    def flush():
        nonlocal buf
        if buf:
            out.append((plain(buf), dict(fmt)))
            buf = ""

    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+)", s[i:])
            if not m:                                          # \% \& \_ \# \, etc.: keep for plain()
                buf += s[i:i + 2]
                i += 2
                continue
            cmd, j = m.group(1), i + m.end()
            if cmd in ("textbf", "emph", "textit", "texttt", "url", "cite", "ref", "href", "mbox"):
                arg, j = read_group(s, j)
                flush()
                if cmd == "textbf":
                    out += inline(arg, ctx, {**fmt, "bold": True})
                elif cmd in ("emph", "textit"):
                    out += inline(arg, ctx, {**fmt, "italic": True})
                elif cmd == "texttt":
                    out += inline(arg, ctx, {**fmt, "mono": True})
                elif cmd == "url":
                    out.append((arg, {**fmt, "link": arg}))
                elif cmd == "href":
                    text, j = read_group(s, j)
                    out += inline(text, ctx, {**fmt, "link": arg})
                elif cmd == "cite":
                    out.append((ctx.cite(arg), {**fmt, "sup": True}))
                elif cmd == "ref":
                    out.append((ctx.labels.get(arg, "??"), dict(fmt)))
                else:
                    out += inline(arg, ctx, fmt)
                i = j
                continue
            if cmd in ("ldots", "allowbreak", "l", "o", "textless"):
                buf += s[i:j] + ("{}" if cmd in ("l", "o") else "")
                i = j
                if s[i:i + 2] == "{}":
                    i += 2
                continue
            if cmd in ("noindent", "par", "setlength", "small", "centering", "needspace"):
                i = j
                while i < len(s) and s[i] == "{":
                    _, i = read_group(s, i)
                continue
            raise ValueError(f"unknown command \\{cmd} in: {s[max(0, i - 40): i + 60]}")
        if c == "$":
            j = s.index("$", i + 1)
            flush()
            out += math(s[i + 1: j], fmt)
            i = j + 1
            continue
        if c in "{}":
            i += 1
            continue
        if s[i:i + 2] == "''":                                     # closing double quote
            buf += "''"
            i += 2
            continue
        if c == "'":                                               # apostrophe
            buf += "\u2019"
            i += 1
            continue
        buf += c
        i += 1
    flush()
    return [(t, f) for t, f in out if t]


def math(m: str, fmt: dict) -> list[tuple[str, dict]]:
    out = []
    i = 0
    while i < len(m):
        c = m[i]
        if c in "_^":
            if m[i + 1] == "{":
                arg, i = read_group(m, i + 1)
            else:
                arg, i = m[i + 1], i + 2
            out.append((arg, {**fmt, "sub" if c == "_" else "sup": True}))
            continue
        if c == "\\":
            mm = re.match(r"\\([A-Za-z]+)", m[i:])
            sym = {"times": "\u00d7", "pm": "\u00b1", "le": "\u2264", "ge": "\u2265"}.get(mm.group(1), "")
            out.append((sym, dict(fmt)))
            i += mm.end()
            continue
        out.append((c, {**fmt, "italic": c.isalpha()}))
        i += 1
    return out


# ----------------------------------------------------------------------------------------------- docx helpers
def add_hyperlink(par, url: str, text: str, fmt: dict):
    r_id = par.part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    style = OxmlElement("w:rStyle")
    style.set(qn("w:val"), "Hyperlink")
    rpr.append(style)
    run.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    link.append(run)
    par._p.append(link)


def write_runs(par, runs, size: float | None = None):
    for text, f in runs:
        if f.get("link"):
            add_hyperlink(par, f["link"], text, f)
            continue
        r = par.add_run(text)
        r.bold = f.get("bold") or None
        r.italic = f.get("italic") or None
        if f.get("sup"):
            r.font.superscript = True
        if f.get("sub"):
            r.font.subscript = True
        if f.get("mono"):
            r.font.name = MONO
            r.font.size = Pt(size - 1 if size else 9.5)
        elif size:
            r.font.size = Pt(size)


def para_after(anchor, style: str):
    """New paragraph inserted after `anchor` (a paragraph or table element)."""
    p = OxmlElement("w:p")
    anchor.addnext(p)
    par = docx.text.paragraph.Paragraph(p, BODY_PARENT)
    par.style = DOC.styles[style]
    return par


# ----------------------------------------------------------------------------------------------- LaTeX blocks
def blocks(body: str):
    """Yield (kind, payload) blocks of the document body after the front matter."""
    lines = body.splitlines()
    i = 0
    para: list[str] = []

    def flush():
        nonlocal para
        text = " ".join(x.strip() for x in para).strip()
        para = []
        return text

    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if s.startswith("%") or s.startswith("\\end{document}"):
            i += 1
            continue
        m = re.match(r"\\(sub)?section\*\{(.*)\}", s)
        if m:
            if para:
                yield "p", flush()
            yield ("h2" if m.group(1) else "h1"), m.group(2)
            i += 1
            continue
        env = re.search(r"\\begin\{(itemize|enumerate|figure|table|lstlisting|thebibliography)\}", s)
        if env:
            if para:
                yield "p", flush()
            name = env.group(1)
            depth, j, chunk = 0, i, []
            while True:
                chunk.append(lines[j])
                depth += len(re.findall(rf"\\begin\{{{name}\}}", lines[j])) - len(re.findall(rf"\\end\{{{name}\}}", lines[j]))
                if depth == 0:
                    break
                j += 1
            i = j + 1
            if name == "lstlisting":
                yield "code", chunk[1:-1]
                continue
            yield name, "\n".join(chunk)
            continue
        if s.startswith("\\noindent\\begin{minipage}") or s.startswith("\\end{minipage}"):
            i += 1
            continue
        if not s:
            if para:
                yield "p", flush()
            i += 1
            continue
        para.append(s)
        i += 1
    if para:
        yield "p", flush()


def list_items(chunk: str):
    """Top-level items of an itemize/enumerate chunk, with nested lists kept in the item text."""
    inner = re.sub(r"^\\begin\{(itemize|enumerate)\}(\\setlength\{\\itemsep\}\{0pt\})?", "", chunk.strip())
    inner = re.sub(r"\\end\{(itemize|enumerate)\}$", "", inner.strip())
    items, depth, cur = [], 0, None
    for tok in re.split(r"(\\begin\{(?:itemize|enumerate)\}|\\end\{(?:itemize|enumerate)\}|\\item\s)", inner):
        if tok is None:
            continue
        if tok.startswith("\\begin"):
            depth += 1
        elif tok.startswith("\\end"):
            depth -= 1
        if depth == 0 and tok.startswith("\\item"):
            cur = []
            items.append(cur)
            continue
        if cur is not None:
            cur.append(tok)
    out = []
    for it in items:
        text = "".join(it)
        nested = re.search(r"\\begin\{(itemize|enumerate)\}.*\\end\{\1\}", text, re.S)
        head = text[: nested.start()] if nested else text
        out.append((" ".join(head.split()), nested.group(0) if nested else None))
    return out


# ----------------------------------------------------------------------------------------------- build
def build(flat_tex: str) -> None:
    """flat_tex: the LaTeX manuscript with the generated numbers inlined."""
    global DOC, BODY_PARENT
    flat_tex = re.sub(r"^%<\*arxiv>\n.*?^%</arxiv>\n", "", flat_tex, flags=re.S | re.M)   # arXiv-only blocks
    tex = expand_macros(flat_tex)
    tex = re.sub(r"Fig\.~\\ref\{", r"Figure~\\ref{", tex)
    ctx = Ctx()
    for kind, n in (("figure", 0), ("table", 0)):
        for k, m in enumerate(re.finditer(rf"\\begin\{{{kind}\}}.*?\\label\{{([^}}]+)\}}.*?\\end\{{{kind}\}}", tex, re.S), 1):
            ctx.labels[m.group(1)] = str(k)
    DOC = docx.Document(str(TEMPLATE))
    BODY_PARENT = DOC._body
    pars = DOC.paragraphs

    # front matter: article type, title, author, affiliations
    title = " ".join(re.search(r"\{\\LARGE\\bfseries (.*?)\\par\}", tex, re.S).group(1).split())
    pars[0].runs[0].text = "SOFTWARE TOOL ARTICLE"
    pars[1].runs[0].text = plain(title)
    for r in pars[1].runs[1:]:
        r.text = ""
    a = pars[2].runs
    a[0].text, a[1].text, a[2].text = "Puneet", " Tomar", ""
    sup = next(k for k, r in enumerate(a) if r.font.superscript)
    a[sup].text = "1,2*"
    for r in a[sup + 1:]:                                       # drop the other authors (runs and their ORCID icons)
        r._r.getparent().remove(r._r)
    for el in list(pars[2]._p):
        if el.tag == qn("w:hyperlink"):
            pars[2]._p.remove(el)
    affs = re.findall(r"\$\^\{\d\}\$(.*?)\\\\", tex[: tex.index("Corresponding author")])
    pars[3].runs[0].text = plain(affs[0])
    for r in pars[3].runs[1:]:
        r.text = ""
    last = pars[5].runs
    last[0].text = plain(affs[1])
    texts = [r.text for r in last]
    br = texts.index("\n")
    for r in last[1:br]:
        r.text = ""
    last[br + 1].text = "* puneet.tomar@unipg.it; ORCID: https://orcid.org/0000-0002-5168-5471"
    for r in last[br + 2:]:
        r.text = ""
    pars[4]._p.getparent().remove(pars[4]._p)
    anchor = DOC.paragraphs[5]._p                                # ORE Guidance (empty) paragraph after affiliations

    # remove the template's guidance body (everything after the anchor, except the section properties)
    body = DOC._body._body
    started = False
    for el in list(body):
        if el is anchor:
            started = True
            continue
        if started and el.tag != qn("w:sectPr"):
            body.remove(el)

    content = tex[tex.index("\\section*{Abstract}"): tex.index("\\begin{thebibliography}")]
    bib = tex[tex.index("\\begin{thebibliography}"): tex.index("\\end{thebibliography}")]
    cur = anchor

    def add(style: str, runs=None, text: str | None = None):
        nonlocal cur
        p = para_after(cur, style)
        if text is not None:
            runs = inline(text, ctx)
        if runs:
            write_runs(p, runs)
        cur = p._p
        return p

    def add_list(chunk: str, level: int = 1):
        numbered = chunk.lstrip().startswith("\\begin{enumerate}")
        style = ("List Number" if numbered else "List Bullet") + ("" if level == 1 else f" {level}")
        for head, nested in list_items(chunk):
            add(style, text=head)
            if nested:
                add_list(nested, level + 1)

    for kind, payload in blocks(content):
        if kind == "h1":
            add("Heading 1", text=payload)
        elif kind == "h2":
            add("Heading 2", text=payload)
        elif kind == "p":
            if payload.startswith("\\textbf{Keywords:}"):
                add("Normal", text=payload)
            else:
                add("Normal", text=payload)
        elif kind in ("itemize", "enumerate"):
            add_list(payload)
        elif kind == "code":
            for ln in payload:
                p = add("No Spacing")
                r = p.add_run(ln.rstrip())
                r.font.name, r.font.size = MONO, Pt(6.5)
            add("No Spacing")
        elif kind == "figure":
            path = re.search(r"\\includegraphics\[width=([\d.]*)\\textwidth\]\{([^}]+)\}", payload)
            frac = float(path.group(1) or 1)
            img = PAPER / "figures" / Path(path.group(2)).with_suffix(".png").name
            p = add("Body Text")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(img), width=Cm(TEXT_WIDTH_CM * frac))
            cap = re.search(r"\\caption\{(.*)\}\s*\\label", payload, re.S).group(1)
            label = re.search(r"\\label\{([^}]+)\}", payload).group(1)
            add("ORE Caption", runs=[(f"Figure {ctx.labels[label]}. ", {"bold": True})] + inline(" ".join(cap.split()), ctx))
        elif kind == "table":
            cap = re.search(r"\\caption\{(.*?)\}\s*\n", payload, re.S).group(1)
            label = re.search(r"\\label\{([^}]+)\}", payload).group(1)
            tab = payload[payload.index("\\toprule") + 8: payload.index("\\bottomrule")]
            rows = [r.strip() for r in re.split(r"\\\\", tab.replace("\\midrule", "")) if r.strip()]
            cells = [[" ".join(c.split()) for c in r.split("&")] for r in rows]
            table = DOC.add_table(rows=len(cells), cols=2)
            table.style = DOC.styles["Table Grid"]
            widths = [Cm(3.6), Cm(TEXT_WIDTH_CM - 3.6)]
            table.autofit = False
            for ci, w in enumerate(widths):
                table.columns[ci].width = w
            for ri, row in enumerate(cells):
                for ci, val in enumerate(row):
                    cell = table.cell(ri, ci)
                    cell.width = widths[ci]
                    p = cell.paragraphs[0]
                    p.style = DOC.styles["Body Text"]
                    runs = inline(val, ctx, {"bold": True} if ri == 0 else {})
                    write_runs(p, runs, size=9)
            cur.addnext(table._tbl)
            cur = table._tbl
            add("ORE Caption", runs=[(f"Table {ctx.labels[label]}. ", {"bold": True})] + inline(" ".join(cap.split()), ctx))

    # references in order of first citation
    add("Heading 1", text="References")
    items = dict(re.findall(r"\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem|\Z)", bib, re.S))
    missing = [k for k in ctx.cites if k not in items]
    if missing:
        raise SystemExit(f"cited but not in the bibliography: {missing}")
    unused = [k for k in items if k not in ctx.cites]
    for n, key in enumerate(ctx.cites, 1):
        add("Normal", runs=[(f"{n}. ", {})] + inline(" ".join(items[key].replace("\\small", "").split()), ctx))
    DOC.core_properties.title = plain(title)
    DOC.core_properties.author = "Puneet Tomar"
    DOC.save(OUT)
    print(f"{OUT}  ({len(ctx.cites)} references{'; not cited: ' + ', '.join(unused) if unused else ''})")


if __name__ == "__main__":
    raise SystemExit("run build_submission.py, which inlines the generated numbers and calls build()")
