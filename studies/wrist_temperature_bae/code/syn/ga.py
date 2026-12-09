"""Graphical abstract: the paper as one conceptual graphic, read left to right.

Title: the question. (1) What was measured: a smartwatch with a magnified wrist section (skin sensor under the band,
near-body sensor on it, heat from the wrist and the air reaching it), the air temperature at the occupant and the
preference votes. (2) What was tested: the laboratory hypothesis, then pre-specified tests in three field cohorts (people,
votes). (3) What was found: three findings, each with a verdict badge (supported; open; post hoc). Footer: the implication
for occupant-centric control. Claims stay within the paper's wording.

Icons: Tabler Icons (MIT licence, (c) 2020-2024 Pawel Kuna), outline set v3.19.0, read as path data from
.cache/results_final/external/tabler_icons (checksums in sha256.txt there); drawn with one stroke weight.
Canvas 1400 x 560 px (5:2, Elsevier's minimum proportion). Readable at 13 x 5 cm (scale 0.35): no text below 22 px; every
line is measured with the Arial metrics and must fit its region; every printed number comes from the analysis tables and
is checked against generated/numbers.tex. Written as SVG, exported with Inkscape (PDF with text as paths, PNG at 300 dpi)."""
from __future__ import annotations

import math
import re
import shutil
import subprocess

import pandas as pd
from PIL import Image, ImageFont

from .common import CACHE, PAPER, TAB

W, H = 1400, 560
INK, INK2, MUTE, RULE = "#0b0b0b", "#4d4c48", "#8a8984", "#dcdad2"
PANEL = "#f4f2ec"
SRC = {"L": "#c94f82", "S": "#0f8f63", "B": "#b07800", "E": "#4a3aa7"}
WARM, COOL = "#d63b3a", "#2a78d6"
BADGE = {"supported": "#2e7d4f", "open": "#5f6b78", "post hoc": "#7a6a52"}
SKIN_FC, SKIN_EC, BAND, CASE, DISPLAY = "#f3dfcb", "#c9a383", "#3f3e3b", "#2a2927", "#4f6378"
STEEL_FC, STEEL_EC, AIR_FC = "#c6cbd2", "#5f646b", "#eef4fb"
FONT = "font-family:Arial,Helvetica,sans-serif"
INKSCAPE = shutil.which("inkscape") or "/opt/homebrew/bin/inkscape"
ARIAL = {"normal": "/System/Library/Fonts/Supplemental/Arial.ttf", "bold": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
         "italic": "/System/Library/Fonts/Supplemental/Arial Italic.ttf"}
ICONS = CACHE / "external" / "tabler_icons"
MIN_PX = 22
C1, C2, C3 = (24, 414), (470, 892), (948, 1376)     # column x-ranges


def _t(name):
    return pd.read_csv(TAB / f"{name}.tsv", sep="\t")


def _first(name):
    f = CACHE / "prespec" / f"{name}.tsv"
    return pd.read_csv(f if f.exists() else TAB / f"{name}.tsv", sep="\t")


def _macros() -> dict[str, str]:
    txt = (PAPER / "generated" / "numbers.tex").read_text()
    return {k: v.replace("$-$", "-") for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", txt)}


def width(s: str, size: float, weight: str = "normal") -> float:
    f = ImageFont.truetype(ARIAL["bold" if weight == "bold" else "italic" if weight == "italic" else "normal"], 100)
    return f.getlength(s) * size / 100


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def icon(name: str, x: float, y: float, size: float, color: str, stroke_px: float = 2.6) -> str:
    """A Tabler outline icon (24-unit box) placed with its top-left corner at (x, y), size px wide."""
    svg = (ICONS / f"{name}.svg").read_text()
    ds = [d for d in re.findall(r'\sd="([^"]+)"', svg) if d != "M0 0h24v24H0z"]
    k = size / 24
    paths = "".join(f'<path d="{d}"/>' for d in ds)
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{stroke_px / k:.3f}" stroke-linecap="round" stroke-linejoin="round">{paths}</g>')


def rrect(x, y, w, h, r, fill, stroke="none", sw=1.0, extra=""):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}" {extra}/>')


def line(x0, y0, x1, y1, color, sw=2.0, extra=""):
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" {extra}/>')


def arrow(x0, y0, x1, y1, color, sw=3.0, head=11, both=False):
    """A straight arrow with a filled triangular head at (x1, y1) (and at (x0, y0) if both)."""
    out = [line(x0, y0, x1, y1, color, sw)]
    ends = [((x0, y0), (x1, y1))] + ([((x1, y1), (x0, y0))] if both else [])
    for (ax, ay), (bx, by) in ends:
        a = math.atan2(by - ay, bx - ax)
        p1 = (bx - head * math.cos(a - 0.45), by - head * math.sin(a - 0.45))
        p2 = (bx - head * math.cos(a + 0.45), by - head * math.sin(a + 0.45))
        out.append(f'<path d="M {bx:.1f} {by:.1f} L {p1[0]:.1f} {p1[1]:.1f} L {p2[0]:.1f} {p2[1]:.1f} Z" fill="{color}"/>')
    return "".join(out)


def run() -> None:
    N = _macros()
    rt = _t("rep_tests").set_index("test").loc["H1"]
    vt = _first("val_tests")
    info = _first("val_info").set_index("dataset")
    fl = _t("rep_flow").iloc[0]
    lab_n = _t("lab_votes").participant_id.nunique()
    lc = _t("fx_learning").set_index(["dataset", "n"])
    orr = {"S": math.exp(rt.est)}
    for k in ("B", "E"):
        orr[k] = math.exp(vt[(vt.dataset == k) & (vt.analysis == "P1 skin")].iloc[0].est)
    weeks = {k: 100 / lc.loc[(ds, 200)].votes_per_week for k, ds in (("S", "D"), ("B", "B"))}
    people = {"S": int(fl.n_participants), "B": int(info.loc["B", "k"]), "E": int(info.loc["E", "k"])}
    votes = {"S": int(fl.n_votes), "B": int(info.loc["B", "n"]), "E": int(info.loc["E", "n"])}
    checks = [(f"{orr['S']:.2f}", N["nRepHoneOr"]), (f"{orr['B']:.2f}", N["nValBPoneOr"]), (f"{orr['E']:.2f}", N["nValEPoneOr"]),
              (f"{weeks['S']:.1f}", N["nLearnDHundredWeeks"]), (f"{weeks['B']:.1f}", N["nLearnBHundredWeeks"]),
              (str(people["S"]), N["nRepN"]), (str(votes["S"]), N["nRepNvotes"]), (str(people["B"]), N["nValBK"]),
              (str(votes["B"]), N["nValBN"]), (str(people["E"]), N["nValEK"]), (str(votes["E"]), N["nValEN"])]
    bad = [(a, b) for a, b in checks if a != b]
    if bad:
        raise SystemExit(f"graphical abstract: numbers disagree with numbers.tex: {bad}")
    nv = lambda x: f"{x:,}".replace(",", "\u2009")                                       # noqa: E731
    or_lo, or_hi = min(orr.values()), max(orr.values())
    wk_lo, wk_hi = min(weeks.values()), max(weeks.values())

    sv = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
          f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    words, checks_ = [], []

    def txt(x, y, s, size=22, color=INK, weight="normal", anchor="start", box=(0, W)):
        assert size >= MIN_PX, (s, size)
        words.extend(w for w in re.split(r"[\s\u2009·→×–/]+", s) if re.search(r"[A-Za-z0-9]", w))
        w = width(s, size, weight)
        x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
        checks_.append((s, x0 >= box[0] - 0.5 and x0 + w <= box[1] + 0.5, round(x0), round(x0 + w), box))
        style = "font-style:italic;" if weight == "italic" else ""
        fw = "bold" if weight == "bold" else "normal"
        sv.append(f'<text x="{x:.1f}" y="{y:.1f}" style="{FONT};font-size:{size}px;fill:{color};font-weight:{fw};{style}" '
                  f'text-anchor="{anchor}">{esc(s)}</text>')
        return w

    def header(col, s):
        x0 = col[0]
        w = txt(x0, 112, s, 24, INK, "bold", box=col)
        sv.append(line(x0, 124, x0 + w, 124, INK, 3))

    # ---- title
    txt(24, 50, "Within a person, does a warmer wrist mean ‘make it cooler’?", 30, INK, "bold")
    sv.append(line(24, 68, W - 24, 68, RULE, 1.5))
    # ---- column arrows
    for xa in (442, 920):
        sv.append(f'<path d="M {xa - 8} 262 L {xa + 8} 280 L {xa - 8} 298" fill="none" stroke="{MUTE}" stroke-width="4" '
                  f'stroke-linecap="round" stroke-linejoin="round"/>')

    # ================================================================ 1: what was measured
    header(C1, "What was measured")
    sv.append(icon("device-watch", 22, 144, 116, INK2, 3.0))                        # the watch
    cx, cy, r = 300, 250, 92                                                      # magnified wrist section
    c1, r1 = (80.0, 202.0), 40.0                                                  # small circle around the watch case
    sv.append(f'<circle cx="{c1[0]}" cy="{c1[1]}" r="{r1}" fill="none" stroke="{MUTE}" stroke-width="1.6" '
              f'stroke-dasharray="5 5"/>')
    d_ = math.hypot(cx - c1[0], cy - c1[1])
    phi = math.atan2(cy - c1[1], cx - c1[0])
    for s_ in (1, -1):                                                            # external tangents: (c2-c1).n = r1-r
        th = phi + s_ * math.acos((r1 - r) / d_)
        nx, ny = math.cos(th), math.sin(th)
        sv.append(line(c1[0] + r1 * nx, c1[1] + r1 * ny, cx + (r + 1.2) * nx, cy + (r + 1.2) * ny, MUTE, 1.6,
                       'stroke-dasharray="5 5"'))
    sv.append(f'<defs><clipPath id="zoom"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>')
    g = [f'<g clip-path="url(#zoom)">', f'<rect x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" fill="{AIR_FC}"/>',
         f'<path d="M {cx - r} {cy + 38} Q {cx} {cy + 30} {cx + r} {cy + 38} L {cx + r} {cy + r} L {cx - r} {cy + r} Z" '
         f'fill="{SKIN_FC}" stroke="{SKIN_EC}" stroke-width="2"/>',
         rrect(cx - r, cy + 16, 2 * r, 17, 0, BAND),                               # band
         rrect(cx - 52, cy - 18, 104, 34, 7, CASE), rrect(cx - 42, cy - 12, 84, 20, 3, DISPLAY),   # watch case
         rrect(cx - 22, cy - 31, 44, 13, 4, STEEL_FC, STEEL_EC, 1.5),              # near-body sensor (on the band)
         rrect(cx + 8, cy + 33, 44, 11, 4, STEEL_FC, STEEL_EC, 1.5),               # skin sensor (under the band)
         "</g>"]
    sv.extend(g)
    sv.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK2}" stroke-width="2.5"/>')
    sv.append(arrow(cx - 8, cy + 70, cx - 8, cy - 19, WARM, 3.2, 12))             # heat: skin -> band -> sensor
    sv.append(arrow(cx + 27, cy - 25, cx + 74, cy - 25, COOL, 3.2, 12, both=True))   # air <-> sensor
    txt(cx + 52, cy - 38, "air", 22, COOL, "bold", "middle", box=(cx - r, cx + r))
    sv.append(line(cx, cy - 32, cx, cy - r - 6, MUTE, 1.4))
    txt(cx, cy - r - 12, "near-body sensor", 22, INK, anchor="middle", box=C1)
    sv.append(line(cx + 30, cy + 45, cx + 30, cy + r + 8, MUTE, 1.4))
    txt(cx + 30, cy + r + 30, "skin sensor", 22, INK, anchor="middle", box=C1)
    hw = txt(C1[0], cy + 92, "heat from the wrist", 22, WARM, "bold", box=C1)
    sv.append(line(C1[0] + hw + 6, cy + 85, cx - 12, cy + 70, WARM, 1.4))
    sv.append(icon("temperature", C1[0], 392, 32, INK2))
    txt(C1[0] + 44, 416, "air temperature at the occupant", 22, INK2, box=C1)
    sv.append(icon("hand-click", C1[0], 432, 32, INK2))
    txt(C1[0] + 44, 456, "thermal preference votes", 22, INK2, box=C1)

    # ================================================================ 2: what was tested
    header(C2, "What was tested")
    x = C2[0]
    sv.append(icon("flask", x, 144, 38, SRC["L"]))
    txt(x + 52, 166, "Laboratory, Denmark", 22, INK, "bold", box=C2)
    txt(x + 52, 192, f"{lab_n} people · registered", 22, INK2, box=C2)
    sv.append(arrow(x + 19, 200, x + 19, 246, INK2, 2.6, 11))
    txt(x + 52, 230, "hypothesis", 22, INK2, "italic", box=C2)
    txt(x, 282, "Pre-specified tests in daily life", 22, INK, "bold", box=C2)
    for i, (k, name) in enumerate((("S", "Singapore"), ("B", "Bay Area"), ("E", "Campus"))):
        y = 300 + 46 * i
        sv.append(icon("map-pin", x, y, 34, SRC[k], 2.8))
        txt(x + 46, y + 26, name, 22, INK, "bold", box=C2)
        txt(x + 46 + width("Singapore", 22, "bold") + 14, y + 26, f"{people[k]} people · {nv(votes[k])} votes", 22,
            INK2, box=C2)
    txt(x, 456, f"{sum(people.values())} occupants · {nv(sum(votes.values()))} votes", 22, INK2, box=C2)

    # ================================================================ 3: what was found
    header(C3, "What was found")
    findings = [("supported", "check", "Warmer wrist goes with ‘prefer cooler’",
                 f"odds ratio {or_lo:.2f}–{or_hi:.2f} per °C, in all 3 cohorts"),
                ("open", "question-mark", "‘Mostly air’ failed; sensors not told apart",
                 "a physiological share was not established"),
                ("post hoc", "clock", "One occupant’s slope: slow to learn",
                 f"still imprecise after 100 votes ({wk_lo:.1f}–{wk_hi:.1f} wk)")]
    for i, (badge, ic, l1, l2) in enumerate(findings):
        y = 140 + 108 * i
        bw = 40 + width(badge, 22, "bold") + 16
        sv.append(rrect(C3[0], y, bw, 32, 16, BADGE[badge]))
        sv.append(icon(ic, C3[0] + 10, y + 5, 22, "#ffffff", 2.6))
        txt(C3[0] + 38, y + 24, badge, 22, "#ffffff", "bold", box=(C3[0], C3[0] + bw))
        txt(C3[0], y + 62, l1, 22, INK, "bold", box=C3)
        txt(C3[0], y + 88, l2, 22, INK2, box=C3)

    # ================================================================ footer: implication
    sv.append(rrect(24, 482, W - 48, 58, 10, PANEL))
    sv.append(icon("building", 40, 494, 34, INK2))
    lead = "For occupant-centric control:"
    wl = txt(88, 519, lead, 22, INK, "bold", box=(88, W - 36))
    txt(88 + wl + 8, 519, "measure the air at the occupant; a band sensor is part of the wearable, not a room sensor.",
        22, INK2, box=(88, W - 36))

    bad = [c for c in checks_ if not c[1]]
    if bad:
        raise SystemExit(f"graphical abstract: text outside its region: {bad}")
    sv.append("</svg>")
    out = PAPER / "figures"
    out.mkdir(parents=True, exist_ok=True)
    f = out / "graphical_abstract.svg"
    f.write_text("".join(sv))
    subprocess.run([INKSCAPE, str(f), "--export-type=pdf", f"--export-filename={out / 'graphical_abstract.pdf'}",
                    "--export-text-to-path"], check=True, capture_output=True)
    subprocess.run([INKSCAPE, str(f), "--export-type=png", "--export-dpi=300",
                    f"--export-filename={out / 'graphical_abstract.png'}"], check=True, capture_output=True)
    Image.open(out / "graphical_abstract.png").resize((490, 196), Image.LANCZOS).save(out / "graphical_abstract_13cm.png")
    (out / "graphical_abstract_words.txt").write_text(f"{len(words)} words; smallest text {MIN_PX} px on {W} x {H} px\n")


if __name__ == "__main__":
    run()
