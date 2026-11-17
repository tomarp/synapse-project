"""Graphical abstract of the results paper, written as SVG from the analysis tables and exported with Inkscape.
Canvas 1330 x 560 px (Elsevier: at least 531 x 1328 px); Arial; every number and mark from the tables."""
from __future__ import annotations

import shutil
import subprocess

import numpy as np
import pandas as pd

from .common import PAPER, TAB

W, H = 1330, 560
INK, INK2, MUTE = "#1A1A1A", "#555555", "#8A8A8A"
LAB, FIELD, COOL, WARM = "#D55E00", "#0072B2", "#B2182B", "#2166AC"
FONT = "font-family:Arial,Helvetica,sans-serif"
INKSCAPE = shutil.which("inkscape") or "/opt/homebrew/bin/inkscape"


def _t(name):
    return pd.read_csv(TAB / f"{name}.tsv", sep="\t")


def m(x, d=2):
    return f"{x:.{d}f}".replace("-", "−")


def text(x, y, s, size=16, color=INK, weight="normal", anchor="start", style="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" style="{FONT};font-size:{size}px;fill:{color};font-weight:{weight};'
            f'font-style:{style}" text-anchor="{anchor}" {extra}>{s}</text>')


def card(x, y, w, h, title, num, accent):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#FFFFFF" stroke="#E2E2E2" stroke-width="1.2"/>'
            f'<circle cx="{x + 26}" cy="{y + 28}" r="13" fill="{accent}"/>'
            + text(x + 26, y + 33.5, num, 15, "#FFFFFF", "bold", "middle") + text(x + 48, y + 34, title, 18, INK, "bold"))


def axes(x0, y0, w, h, xlim, ylim, xt, yt, xlab, ylab):
    sx = lambda v: x0 + (v - xlim[0]) / (xlim[1] - xlim[0]) * w          # noqa: E731
    sy = lambda v: y0 + h - (v - ylim[0]) / (ylim[1] - ylim[0]) * h      # noqa: E731
    o = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#FAFAFA"/>']
    if xlim[0] < 0 < xlim[1]:
        o.append(f'<line x1="{sx(0):.1f}" y1="{y0}" x2="{sx(0):.1f}" y2="{y0 + h}" stroke="#C8C8C8"/>')
    if ylim[0] < 0 < ylim[1]:
        o.append(f'<line x1="{x0}" y1="{sy(0):.1f}" x2="{x0 + w}" y2="{sy(0):.1f}" stroke="#C8C8C8"/>')
    o.append(f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" stroke="{INK2}" stroke-width="1.2"/>')
    o.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" stroke="{INK2}" stroke-width="1.2"/>')
    for v in xt:
        o.append(text(sx(v), y0 + h + 15, m(v, 0) if float(v).is_integer() else m(v, 1), 11, MUTE, anchor="middle"))
    for v in yt:
        o.append(text(x0 - 6, sy(v) + 4, m(v, 0) if float(v).is_integer() else m(v, 1), 11, MUTE, anchor="end"))
    o.append(text(x0 + w / 2, y0 + h + 33, xlab, 12.5, INK2, anchor="middle"))
    o.append(text(x0 - 30, y0 + h / 2, ylab, 12.5, INK2, anchor="middle",
                  extra=f'transform="rotate(-90 {x0 - 30:.1f} {y0 + h / 2:.1f})"'))
    return "".join(o), sx, sy


def run() -> None:
    wi, wv = _t("lab_within"), _t("lab_within_values")
    tests = _t("rep_tests").set_index("test")
    s1 = _t("rep_h1_slopes")
    cur = _t("rep_curve")
    fl = _t("rep_flow").iloc[0]
    reg = _t("registered_results")
    reg = reg[reg.analysis == "primary"]
    sv = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
          f'<rect width="{W}" height="{H}" fill="#F5F5F3"/>']
    # 1 laboratory discovery
    sv.append(card(18, 18, 400, 470, "Laboratory: a discovery", "1", LAB))
    sv.append(text(40, 78, "10 adults, 26 °C office; exploratory analysis", 13.5, MUTE))
    e = wv[(wv.y == "thermal_satisfaction") & (wv.x == "skin")]
    w = wi[(wi.window == 5) & (wi.y == "thermal_satisfaction") & (wi.x == "skin")].iloc[0]
    a, sx, sy = axes(100, 108, 270, 190, (-1.5, 1.0), (-0.4, 2.0), (-1, 0, 1), (0, 1, 2),
                     "session with more wrist warming → (°C)", "change in thermal satisfaction")
    sv.append(a)
    k, b = np.polyfit(e.dx, e.dy, 1)
    sv.append(f'<line x1="{sx(-1.35):.1f}" y1="{sy(b + k * -1.35):.1f}" x2="{sx(0.8):.1f}" y2="{sy(b + k * 0.8):.1f}" '
              f'stroke="{LAB}" stroke-width="3" stroke-linecap="round"/>')
    for x_, y_ in zip(e.dx, e.dy):
        sv.append(f'<circle cx="{sx(x_):.1f}" cy="{sy(y_):.1f}" r="6" fill="{LAB}" stroke="#FFFFFF" stroke-width="1.5"/>')
    sv.append(text(235, 100, f"within occupants: r = {m(w.r)} (n = {int(w.n)})", 13.5, LAB, "bold", "middle"))
    sv.append('<rect x="40" y="362" width="356" height="110" rx="12" fill="#F2F2F2"/>')
    sv.append(text(56, 388, "The session in which the wrist warmed", 15, INK, "bold"))
    sv.append(text(56, 408, "more had the larger loss of thermal", 15, INK, "bold"))
    sv.append(text(56, 428, "satisfaction", 15, INK, "bold"))
    sv.append(text(56, 453, f"exploratory: exact p = {w.p_exact:.3f}, Holm-adjusted {w.p_holm:.2f}", 13, INK2))
    # 2 field replication
    h1, h1b = tests.loc["H1"], tests.loc["H1b"]
    sv.append(card(434, 18, 478, 470, "Field: pre-specified test", "2", FIELD))
    sv.append(text(456, 78, f"{int(fl.n_participants)} adults, 6 months, " + f"{int(fl.n_votes):,}".replace(",", " ")
                   + " surveys; analysis fixed in advance", 13.5, MUTE))
    cur = cur[cur.n >= 8].copy()
    tot = cur.groupby("userid").apply(lambda g: np.average(g.cooler, weights=g.n))
    cur["rel"] = (cur.cooler - cur.userid.map(tot)) * 100
    g = cur.groupby("mid").rel.agg(["mean", "std", "count"])
    g = g[g["count"] >= 8]
    from scipy import stats
    hh = stats.t.ppf(0.975, g["count"] - 1) * g["std"] / np.sqrt(g["count"])
    a, sx, sy = axes(530, 108, 340, 190, (-3.4, 2.4), (-24, 20), (-3, -2, -1, 0, 1, 2), (-20, -10, 0, 10, 20),
                     "wrist temperature relative to the person's own mean (°C)", "prefer cooler (% points)")
    sv.append(a)
    band = " ".join(f"{sx(x_):.1f},{sy(min(v_, 20)):.1f}" for x_, v_ in zip(g.index, g["mean"] + hh))
    band += " " + " ".join(f"{sx(x_):.1f},{sy(max(v_, -24)):.1f}" for x_, v_ in zip(g.index[::-1], (g["mean"] - hh)[::-1]))
    sv.append(f'<polygon points="{band}" fill="{COOL}" fill-opacity="0.15"/>')
    pts = " ".join(f"{sx(x_):.1f},{sy(v_):.1f}" for x_, v_ in zip(g.index, g["mean"]))
    sv.append(f'<polyline points="{pts}" fill="none" stroke="{COOL}" stroke-width="3.2" stroke-linejoin="round"/>')
    for x_, v_ in zip(g.index, g["mean"]):
        sv.append(f'<circle cx="{sx(x_):.1f}" cy="{sy(v_):.1f}" r="5" fill="{COOL}" stroke="#FFFFFF" stroke-width="1.5"/>')
    sv.append('<rect x="456" y="362" width="434" height="110" rx="12" fill="#EEF3F7"/>')
    sv.append(text(472, 388, f"A warmer wrist went with preferring cooler in", 15, INK, "bold"))
    sv.append(text(472, 408, f"{int(h1.n_pos)} of {int(h1.k)} people: odds ratio {np.exp(h1.est):.2f} per °C", 15, FIELD, "bold"))
    sv.append(text(472, 431, f"95 % CI {np.exp(h1.lo):.2f} to {np.exp(h1.hi):.2f}; with air temperature, humidity,", 13, INK2))
    sv.append(text(472, 449, f"clothing, activity and time in the model: {np.exp(h1b.est):.2f}", 13, INK2))
    sv.append(text(472, 466, f"({np.exp(h1b.lo):.2f} to {np.exp(h1b.hi):.2f}; {int(h1b.n_pos)} of {int(h1b.k)})", 13, INK2))
    # 3 what else moved the signals
    sv.append(card(928, 18, 384, 470, "Context and other checks", "3", INK))
    rows = []
    for o, t_, lab, unit in (("skin_temp", "bTask", "work → wrist temp.", "°C"), ("hr", "bTask", "work → heart rate", "bpm"),
                             ("hr", "bO", "2nd session → heart rate", "bpm"), ("skin_temp", "bL", "cool light → wrist temp.", "°C"),
                             ("hr", "bS", "traffic sound → heart rate", "bpm")):
        r = reg[(reg.outcome == o) & (reg.term == t_)].iloc[0]
        rows.append((lab, r["median"], r.lo, r.hi, unit, r.lo > 0 or r.hi < 0))
    sv.append(text(950, 78, "registered laboratory estimates, 95 % interval", 13.5, MUTE))
    y = 108
    for lab, est, lo, hi, unit, cred in rows:
        col = LAB if cred else "#9A9A9A"
        sv.append(f'<circle cx="962" cy="{y - 5}" r="6" fill="{col if cred else "#FFFFFF"}" stroke="{col}" stroke-width="2"/>')
        sv.append(text(978, y, lab.replace("→", ":"), 14.5, INK))
        sv.append(text(1290, y, f"{m(est, 1 if unit == 'bpm' else 2)} [{m(lo, 1 if unit == 'bpm' else 2)}, "
                       f"{m(hi, 1 if unit == 'bpm' else 2)}] {unit}", 13, INK2, anchor="end"))
        y += 34
    h4 = tests.loc["H4"]
    snd = _t("rep_tests")
    snd = snd[snd.term.str.contains("sound")].iloc[0]
    sv.append(text(950, y + 12, "field checks (pre-specified)", 13.5, MUTE))
    sv.append(text(950, y + 40, f"first week vs later, heart rate: {m(h4.est, 1)} bpm", 14.5, INK))
    sv.append(text(950, y + 60, "no first-week effect (a loose analogue of the lab)", 13, INK2))
    sv.append(text(950, y + 88, f"home sound level, prefer cooler: OR {np.exp(snd.est):.2f}/10 dB", 14.5, INK))
    sv.append(text(950, y + 108, "unexpected association; observational, to be tested", 13, INK2))
    sv.append(f'<rect x="950" y="{y + 124}" width="340" height="{470 - y - 124 + 4}" rx="12" fill="#F2F2F2"/>')
    sv.append(text(966, y + 150, "Wrist temperature tracks warm discomfort", 14.5, INK, "bold"))
    sv.append(text(966, y + 170, "within a person, largely as a personal", 14.5, INK, "bold"))
    sv.append(text(966, y + 190, "thermometer of the air around the wearer", 14.5, INK, "bold"))
    sv.append(text(W / 2, 525, "Laboratory: registered experiment plus exploratory discovery. Field: independent public data "
                   "(Tartarini et al. 2022), hypotheses and analysis fixed in advance (not publicly registered).", 14, INK2, anchor="middle",
                   style="italic"))
    sv.append("</svg>")
    out = PAPER / "figures"
    out.mkdir(parents=True, exist_ok=True)
    f = out / "graphical_abstract.svg"
    f.write_text("".join(sv))
    subprocess.run([INKSCAPE, str(f), "--export-type=pdf", f"--export-filename={out / 'graphical_abstract.pdf'}",
                    "--export-text-to-path"], check=True, capture_output=True)
    subprocess.run([INKSCAPE, str(f), "--export-type=png", "--export-dpi=192",
                    f"--export-filename={out / 'graphical_abstract.png'}"], check=True, capture_output=True)
