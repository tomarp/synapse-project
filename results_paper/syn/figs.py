"""Figures of the results paper (one design system for all figures).

Design system
- Type: Arial; 7 pt text, 6.5 pt ticks, 7.5 pt bold panel titles, 9 pt bold panel letters; ink #0b0b0b / #52514e,
  muted #898781, hairline grid #e1e0d9, axes #c3c2b7; text never takes a series colour.
- Data sources (categorical; validated with the dataviz checks: the three field cohorts pass all-pairs CVD and normal-vision
  floors; with the laboratory added the aqua-magenta pair sits at the CVD floor, so every source also carries a direct
  label and its own marker): laboratory magenta, Singapore cohort aqua, Bay Area cohort amber, campus cohort violet.
- Thermal preference (diverging): prefer warmer blue, no change grey, prefer cooler red; never used for a source.
- Credible / interval excludes zero: filled marks; otherwise open marks or light fills.
Every number comes from the analysis tables (``TAB``) or the audit repository of the second plan.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib as mpl
from matplotlib import patches
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from scipy import stats

from .common import CACHE, MM, TAB, save
from .field_explore import PRECISE_HALF_WIDTH

INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
PAPER_BG = "#f6f5f1"
SRC = {"L": "#e87ba4", "S": "#1baf7a", "B": "#eda100", "E": "#6250d6"}
SRC_DARK = {"L": "#c94f82", "S": "#0f8f63", "B": "#b07800", "E": "#4a3aa7"}
MARK = {"L": "D", "S": "o", "B": "s", "E": "^"}
NAME = {"L": "Laboratory", "S": "Singapore cohort", "B": "Bay Area cohort", "E": "Campus cohort"}
SHORT = {"L": "Laboratory (L)", "S": "Singapore (S)", "B": "Bay Area (B)", "E": "Campus (E)"}
WARM, COOL, NEUTRAL = "#e34948", "#2a78d6", "#d4d3cc"            # prefer cooler / prefer warmer / no change
W2 = 164 * MM                                                       # text width of the template
REG = CACHE / "registered" / "cache"
PRESPEC = CACHE / "prespec"


def setup() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 7,
        "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "xtick.color": AXIS, "ytick.color": AXIS,
        "xtick.labelcolor": INK2, "ytick.labelcolor": INK2, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "pdf.fonttype": 42, "svg.fonttype": "none", "axes.unicode_minus": True,
        "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
        "lines.solid_capstyle": "round", "axes.titlepad": 4, "figure.facecolor": "white", "savefig.facecolor": "white"})


# --------------------------------------------------------------------------------------------- helpers
def _t(name: str) -> pd.DataFrame:
    return pd.read_csv(TAB / f"{name}.tsv", sep="\t")


def _first(name: str) -> pd.DataFrame:
    """Validation tables from the single confirmatory (first) unblinded run."""
    f = PRESPEC / f"{name}.tsv"
    return pd.read_csv(f if f.exists() else TAB / f"{name}.tsv", sep="\t")


def title(ax, letter: str, text: str, dx: float = -26, dy: float = 9) -> None:
    ax.annotate(letter, xy=(0, 1), xycoords="axes fraction", xytext=(dx, dy), textcoords="offset points",
                fontsize=9, fontweight="bold", color=INK, va="baseline", ha="left")
    ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(dx + 11, dy), textcoords="offset points",
                fontsize=7.5, fontweight="bold", color=INK, va="baseline", ha="left")


def grid(ax, axis: str = "x") -> None:
    ax.grid(axis=axis, color=GRID, lw=0.5, zorder=0)
    ax.set_axisbelow(True)


def no_yaxis(ax) -> None:
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def halfeye(ax, draws, y, color, height=0.72, strong=True, clip=None) -> None:
    """Posterior density above a baseline with 66 % and 95 % intervals and the median (open dot)."""
    d = np.asarray(draws, float)
    lo, hi = np.percentile(d, [0.3, 99.7])
    xs = np.linspace(lo, hi, 240)
    dens = stats.gaussian_kde(d)(xs)
    dens = dens / dens.max() * height
    ax.fill_between(xs, y, y + dens, color=color, alpha=0.78 if strong else 0.28, lw=0, zorder=2)
    ax.plot(xs, y + dens, color=color if strong else MUTED, lw=0.5, zorder=3)
    q = np.percentile(d, [2.5, 17, 50, 83, 97.5])
    ax.plot([q[0], q[4]], [y, y], color=INK, lw=0.8, zorder=4)
    ax.plot([q[1], q[3]], [y, y], color=INK, lw=2.4, zorder=4, solid_capstyle="butt")
    ax.plot(q[2], y, "o", ms=3.6, mfc="white", mec=INK, mew=0.9, zorder=5)


def box(ax, x, y, w, h, fc="white", ec=AXIS, lw=0.7, r=1.6, z=1):
    p = patches.FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z)
    ax.add_patch(p)
    return p


def arrow(ax, x0, y0, x1, y1, color=MUTED, lw=0.9, z=3, style="-|>", ms=7):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle=style, color=color, lw=lw,
                                                                  mutation_scale=ms, shrinkA=0, shrinkB=0), zorder=z)


def chip(ax, x, y, key, fs=6.2, r=1.25):
    ax.add_patch(patches.Circle((x, y), r, fc=SRC[key], ec="white", lw=0.6, zorder=6))
    ax.text(x, y - 0.05, key, ha="center", va="center", fontsize=fs - 1.6, color="white" if key == "E" else INK,
            fontweight="bold", zorder=7)


# ============================================================================================ Fig. 1
def fig1_design() -> None:
    """Research design (components and their roles), evidence map, and the analysis framework; drawn in millimetres at
    the text width."""
    fl = _t("rep_flow").iloc[0]
    info = _first("val_info").set_index("dataset")
    nv = lambda x: f"{int(x):,}".replace(",", "\u2009")                                          # noqa: E731
    Wmm, Hmm = 164, 122
    fig = plt.figure(figsize=(Wmm * MM, Hmm * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, Wmm)
    ax.set_ylim(0, Hmm)
    ax.axis("off")
    # ---- a: the four components
    ax.text(1, 118.5, "a", fontsize=9, fontweight="bold", color=INK, va="center")
    ax.text(5.5, 118.5, "Four data sources, one question: does wrist skin temperature track a person's thermal preference, "
            "and why?", fontsize=7.5, fontweight="bold", color=INK, va="center")
    cards = [("L", "Laboratory", "Mechanism, hypothesis",
              ["Lyngby (DK), June 2025", "10 adults \u00d7 2 sessions", "air held at 26 \u00b0C",
               "work, light, soundscape"], "registered, blind"),
             ("S", "Singapore cohort", "Confirmation",
              ["daily life, 2020", f"{int(fl.n_participants)} adults, {nv(fl.n_votes)} votes",
               "skin + near-body on band", "air logged near person"], "plan 1, fixed before data"),
             ("B", "Bay Area cohort", "Generalisation: climate",
              ["daily life, 2016\u201317", f"{int(info.loc['B', 'k'])} adults, {nv(info.loc['B', 'n'])} votes",
               "wrist and ankle skin", "near-body on trouser leg"], "plan 2, fixed before data"),
             ("E", "Campus cohort", "Generalisation: cohort",
              ["campus, 2021", f"{int(info.loc['E', 'k'])} adults, {nv(info.loc['E', 'n'])} votes",
               "skin + near-body at wrist", "room sensor (some spaces)"], "plan 2, fixed before data")]
    cw, gap, y0, ch = 37.0, 5.0, 69.0, 44.0
    for i, (k, name, role, facts, status) in enumerate(cards):
        x = 1 + i * (cw + gap)
        box(ax, x, y0, cw, ch, fc="white", ec=GRID, lw=0.8, r=2.0)
        ax.add_patch(patches.FancyBboxPatch((x, y0 + ch - 2.0), cw, 2.0, boxstyle="round,pad=0,rounding_size=1.0",
                                            fc=SRC[k], ec="none", zorder=2))
        chip(ax, x + 3.8, y0 + ch - 7.0, k, fs=7.6, r=2.2)
        ax.text(x + 7.6, y0 + ch - 7.0, name, fontsize=7.2, fontweight="bold", color=INK, va="center")
        ax.text(x + 2.2, y0 + ch - 13.0, role, fontsize=6.6, color=INK, va="center", style="italic")
        for j_, f in enumerate(facts):
            ax.text(x + 2.2, y0 + ch - 18.6 - j_ * 4.4, f, fontsize=6.3, color=INK2, va="center")
        box(ax, x + 2.2, y0 + 2.0, cw - 4.4, 5.0, fc=PAPER_BG, ec="none", r=1.2, z=2)
        ax.text(x + cw / 2, y0 + 4.5, status, fontsize=6.1, color=INK2, ha="center", va="center", zorder=3)
    for i, lab in ((0, "hypothesis"), (1, "predictions")):
        xa = 1 + (i + 1) * cw + i * gap
        arrow(ax, xa + 0.6, y0 + ch / 2 - 3, xa + gap - 0.6, y0 + ch / 2 - 3, color=INK2, lw=1.0, ms=8)
        ax.text(xa + gap / 2, y0 + ch / 2 + 0.5, lab, fontsize=6.0, color=MUTED, ha="center", va="bottom", rotation=90)
    xb0, xb1 = 1 + 2 * (cw + gap) + 1, 1 + 4 * cw + 3 * gap - 1
    ax.plot([xb0, xb1], [y0 - 2.2] * 2, color=MUTED, lw=0.7)
    ax.text((xb0 + xb1) / 2, y0 - 4.6, "one plan; a primary prediction is supported only if it holds in both", fontsize=6.1,
            color=MUTED, ha="center", va="center")
    # ---- b: evidence map
    ax.text(1, 57.5, "b", fontsize=9, fontweight="bold", color=INK, va="center")
    ax.text(5.5, 57.5, "How the components answer the research questions", fontsize=7.5, fontweight="bold", color=INK,
            va="center")
    rqs = [("RQ1", "What moves the wrist at constant air?", ["c", "", "", ""]),
           ("RQ2", "Warmer wrist, wish for cooler?", ["e", "c", "c", "c"]),
           ("RQ3", "Beyond the environment; cool side?", ["", "c", "c", ""]),
           ("RQ4", "How much is the air at the person?", ["", "e", "c", "c"]),
           ("RQ5", "Skin or near-body sensor; votes needed?", ["", "e", "c", "c"])]
    cx = [56.5, 63.5, 70.5, 77.5]
    for j_, k in enumerate("LSBE"):
        chip(ax, cx[j_], 51.5, k, fs=7.2, r=2.0)
    for i, (rq, q, cells) in enumerate(rqs):
        y = 45.2 - i * 6.6
        if i % 2 == 0:
            ax.add_patch(patches.Rectangle((1, y - 3.0), 80.5, 6.0, fc=PAPER_BG, ec="none", zorder=0))
        ax.text(2.2, y, rq, fontsize=6.4, fontweight="bold", color=INK, va="center")
        ax.text(10.0, y, q, fontsize=6.3, color=INK2, va="center")
        for j_, c in enumerate(cells):
            if c == "c":
                ax.add_patch(patches.Circle((cx[j_], y), 1.45, fc=INK, ec=INK, lw=0.8, zorder=3))
            elif c == "e":
                ax.add_patch(patches.Circle((cx[j_], y), 1.45, fc="white", ec=INK2, lw=0.9, zorder=3))
            else:
                ax.plot([cx[j_] - 0.9, cx[j_] + 0.9], [y, y], color=AXIS, lw=0.8)
    ax.add_patch(patches.Circle((3.5, 8.0), 1.3, fc=INK, ec=INK, zorder=3))
    ax.text(5.8, 8.0, "confirmatory (registered or pre-specified)", fontsize=6.1, color=INK2, va="center")
    ax.add_patch(patches.Circle((3.5, 3.6), 1.3, fc="white", ec=INK2, lw=0.9, zorder=3))
    ax.text(5.8, 3.6, "exploratory (generated the next test)", fontsize=6.1, color=INK2, va="center")
    # ---- c: analysis framework
    ax.text(86, 57.5, "c", fontsize=9, fontweight="bold", color=INK, va="center")
    ax.text(90.5, 57.5, "One statistical framework for all sources", fontsize=7.5, fontweight="bold", color=INK,
            va="center")
    steps = [("Harmonised vote-level data", "preference coded \u22121, 0, +1"),
             ("Within-person model (Eq. 1)", "cumulative logit, person-centred"),
             ("Pooled per source (Eq. 2)", "two-stage (S) or Bayesian (B, E)"),
             ("Compared across sources", "same estimand and estimator")]
    for i, (h, s_) in enumerate(steps):
        y = 46.5 - i * 10.6
        box(ax, 86, y - 4.0, 44, 8.0, fc="white", ec=AXIS, lw=0.7, r=1.4)
        ax.text(88, y + 1.4, h, fontsize=6.4, fontweight="bold", color=INK, va="center")
        ax.text(88, y - 1.9, s_, fontsize=6.0, color=INK2, va="center")
        if i < 3:
            arrow(ax, 108, y - 4.1, 108, y - 6.5, color=INK2, lw=0.9, ms=6)
    side = [("Decomposition (Eq. 3)", "ambient vs skin part", 46.5),
            ("Out of sample (Eq. 4)", "blocked cross-validation", 35.9),
            ("Simulation (Eq. 6)", "what a test can detect", 25.3)]
    for h, s_, y in side:
        box(ax, 134.5, y - 4.0, 28.5, 8.0, fc=PAPER_BG, ec="none", r=1.4)
        ax.text(136, y + 1.4, h, fontsize=6.3, fontweight="bold", color=INK, va="center")
        ax.text(136, y - 1.9, s_, fontsize=6.0, color=INK2, va="center")
    for y in (46.5, 35.9, 25.3):                                       # the modules branch off the within-person model
        arrow(ax, 130.2, 35.9, 134.3, y, color=MUTED, lw=0.7, ms=5)
    ax.text(124.5, 5.8, "Laboratory: the same model family for the rated effects (Eq. 5)", fontsize=6.1, color=MUTED,
            ha="center", va="center")
    save(fig, "fig1_design")


# ============================================================================================ Fig. 2
def _kde_ridge(ax, x, base, color, height=0.82, bw=None, label=None, lw=0.9):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    lo, hi = np.percentile(x, [0.2, 99.8])
    xs = np.linspace(lo - 0.6, hi + 0.6, 300)
    k = stats.gaussian_kde(x, bw_method=bw)
    d = k(xs)
    d = d / d.max() * height
    ax.fill_between(xs, base, base + d, color=color, alpha=0.32, lw=0, zorder=2)
    ax.plot(xs, base + d, color=color, lw=lw, zorder=3)
    q5, q50, q95 = np.percentile(x, [5, 50, 95])
    ax.plot([q5, q95], [base + 0.05] * 2, color=INK, lw=0.8, zorder=4)
    ax.plot(q50, base + 0.05, "o", ms=3.0, mfc="white", mec=INK, mew=0.8, zorder=5)


def _sensor_sections(ax) -> None:
    """Fig. 2a: the wrist in cross-section (radius, ulna, skin, band, watch) with the skin sensor on the inner side of the
    band and the near-body sensor on the outside; the lower leg in cross-section with the trouser and B's badge; the air
    sensor. Line art with leader lines, no cartoon."""
    skin_fc, skin_ec = "#f6ebe1", "#c4a284"
    bone_fc, bone_ec = "#ece7df", "#c9bdae"
    steel_fc, steel_ec = "#c3c7cd", "#6c7178"
    band = "#4b4a46"
    cx, cy, a_, b_ = 52.0, 84.0, 24.0, 15.0
    ax.add_patch(patches.Ellipse((cx, cy), 2 * a_, 2 * b_, fc=skin_fc, ec=skin_ec, lw=1.0, zorder=2))
    ax.add_patch(patches.Ellipse((44, 82.5), 15, 9.5, angle=8, fc=bone_fc, ec=bone_ec, lw=0.6, zorder=3))   # radius
    ax.add_patch(patches.Ellipse((63.5, 85), 9.5, 7.5, fc=bone_fc, ec=bone_ec, lw=0.6, zorder=3))           # ulna
    ax.add_patch(patches.Ellipse((cx, cy), 2 * a_ + 3.4, 2 * b_ + 3.4, fc="none", ec=band, lw=2.6, zorder=4))
    ax.add_patch(patches.FancyBboxPatch((40, 100.4), 24, 6.2, boxstyle="round,pad=0,rounding_size=1.6", fc="#2f2e2b",
                                        ec="none", zorder=5))                                       # watch case
    ax.add_patch(patches.Rectangle((42.2, 102.0), 19.6, 3.0, fc="#56687c", ec="none", zorder=6))   # display
    ax.add_patch(patches.FancyBboxPatch((47, 106.6), 10, 2.6, boxstyle="round,pad=0,rounding_size=0.8", fc=steel_fc,
                                        ec=steel_ec, lw=0.6, zorder=7))                             # near-body sensor
    ax.add_patch(patches.FancyBboxPatch((47, 67.4), 10, 2.6, boxstyle="round,pad=0,rounding_size=0.8", fc=steel_fc,
                                        ec=steel_ec, lw=0.6, zorder=7))                             # skin sensor
    ax.plot([52, 52], [109.6, 111.6], color=MUTED, lw=0.6)
    ax.annotate("", xy=(55.0, 106.5), xytext=(55.0, 96.5), zorder=8,
                arrowprops=dict(arrowstyle="-|>", color=WARM, lw=0.9, mutation_scale=6, shrinkA=0, shrinkB=0))
    ax.plot([56.2, 68.5], [99.5, 99.5], color=WARM, lw=0.5, zorder=8)
    ax.text(69.5, 99.5, "heat from the wrist", fontsize=6.5, color=WARM, ha="left", va="center")
    ax.annotate("", xy=(57.8, 108.6), xytext=(71.5, 108.6), zorder=8,
                arrowprops=dict(arrowstyle="<|-|>", color=COOL, lw=0.9, mutation_scale=6, shrinkA=0, shrinkB=0))
    ax.text(73.0, 108.6, "air", fontsize=6.5, color=COOL, ha="left", va="center")
    ax.text(2, 118.2, "near-body sensor, outside of the band", fontsize=6.5, color=INK, va="center")
    ax.text(2, 113.6, "above the display (S), at wrist level (E)", fontsize=6.5, color=INK2, va="center")
    ax.plot([52, 52], [67.0, 62.6], color=MUTED, lw=0.6)
    ax.text(2, 59.6, "skin sensor at the wrist", fontsize=6.5, color=INK, va="center")
    ax.text(2, 55.0, "inner side of the band (S, E), taped (B),", fontsize=6.5, color=INK2, va="center")
    ax.text(2, 50.4, "the device's own sensor (L)", fontsize=6.5, color=INK2, va="center")
    ax.text(100, 64.2, "wrist, cross-section", fontsize=6.5, color=MUTED, ha="right", va="center", style="italic")
    # air temperature at the person
    ax.add_patch(patches.FancyBboxPatch((3.5, 35.2), 6.4, 9.2, boxstyle="round,pad=0,rounding_size=1.0", fc="white",
                                        ec=INK2, lw=0.7, zorder=3))
    ax.plot([6.7, 6.7], [38.4, 42.6], color=WARM, lw=1.3, zorder=4, solid_capstyle="round")
    ax.add_patch(patches.Circle((6.7, 38.1), 1.05, fc=WARM, ec="none", zorder=4))
    ax.text(14, 42.2, "air temperature at the person", fontsize=6.5, color=INK, va="center")
    ax.text(14, 37.6, "logger (S), room sensor (L, E)", fontsize=6.5, color=INK2, va="center")
    # lower leg of B: leg, trouser and badge
    lx, ly = 15.0, 14.0
    ax.add_patch(patches.Circle((lx, ly), 8.2, fc=skin_fc, ec=skin_ec, lw=1.0, zorder=2))
    ax.add_patch(patches.Circle((lx - 1.5, ly + 0.5), 2.6, fc=bone_fc, ec=bone_ec, lw=0.6, zorder=3))   # tibia
    ax.add_patch(patches.Circle((lx, ly), 11.6, fc="none", ec="#9da2aa", lw=1.4, zorder=3))             # trouser
    ax.add_patch(patches.FancyBboxPatch((lx + 11.7, ly - 4.6), 2.6, 9.2, boxstyle="round,pad=0,rounding_size=0.8",
                                        fc=steel_fc, ec=steel_ec, lw=0.6, zorder=4))                    # badge
    ax.text(33, 21.0, "near-body badge on the", fontsize=6.5, color=INK, va="center")
    ax.text(33, 16.4, "trouser leg (B); B also had", fontsize=6.5, color=INK2, va="center")
    ax.text(33, 11.8, "a skin sensor at the ankle", fontsize=6.5, color=INK2, va="center")
    ax.text(33, 5.0, "lower leg, cross-section", fontsize=6.5, color=MUTED, va="center", style="italic")


def fig2_sources() -> None:
    """Sensors at the person, temperature coverage and vote composition of the four sources."""
    from . import data as d_
    temps = _t("coh_temps")
    votes = _t("coh_votes").set_index("cohort")
    fig = plt.figure(figsize=(W2, 84 * MM))
    # ---- a: where temperature was measured, as technical cross-sections (wrist; lower leg for B)
    ax = fig.add_axes([0.0, 0.035, 0.335, 0.80])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 122)
    ax.set_aspect("equal")
    ax.axis("off")
    title(ax, "a", "Where temperature was measured", dx=2, dy=4)
    _sensor_sections(ax)
    # ---- b: temperature coverage
    ax = fig.add_axes([0.475, 0.15, 0.255, 0.71])
    title(ax, "b", "Temperatures the sources cover", dx=-60, dy=4)
    lab = d_.minutes()
    rows = [("L", lab.air_temp.dropna().to_numpy(), "room air"),
            ("S", temps[(temps.cohort == "S") & (temps.variable == "air")].value, "air near the person"),
            ("B", temps[(temps.cohort == "B") & (temps.variable == "air")].value, "near-body, trouser leg"),
            ("E", temps[(temps.cohort == "E") & (temps.variable == "air")].value,
             f"room air ({int(((temps.cohort == 'E') & (temps.variable == 'air')).sum())} of "
             f"{int(((temps.cohort == 'E') & (temps.variable == 'nb')).sum())} votes)")]
    for i, (k, x, lab_) in enumerate(rows):
        base = 3 - i
        _kde_ridge(ax, x, base, SRC[k], height=0.85, bw=0.35 if k == "L" else None)
        ax.text(-0.04, base + 0.36, SHORT[k], transform=ax.get_yaxis_transform(), fontsize=6.4, color=INK,
                ha="right", va="center", fontweight="bold", clip_on=False)
        ax.text(-0.04, base + 0.08, lab_, transform=ax.get_yaxis_transform(), fontsize=6.0, color=INK2, ha="right",
                va="center", clip_on=False)
    ax.set_xlim(13.5, 35.5)
    ax.set_ylim(-0.2, 4.0)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Air temperature at the person (\u00b0C)")
    ax.set_xticks([16, 20, 24, 28, 32])
    grid(ax, "x")
    # ---- c: vote composition
    ax = fig.add_axes([0.775, 0.15, 0.21, 0.71])
    title(ax, "c", "What participants asked for", dx=-4, dy=4)
    lv = _t("lab_votes").thermal_preference.dropna()
    votes.loc["L"] = dict(k=10, n=len(lv), warmer=float((lv == 1).mean()), no_change=float((lv == 0).mean()),
                          cooler=float((lv == -1).mean()))
    order = ["L", "S", "B", "E"]
    for i, k in enumerate(order):
        r = votes.loc[k]
        y = 3 - i
        left = 0
        for share, col in ((r.warmer, COOL), (r.no_change, NEUTRAL), (r.cooler, WARM)):
            ax.barh(y, 100 * share, left=left, height=0.40, color=col, ec="white", lw=1.0, zorder=2)
            if share > 0.08:
                ax.text(left + 50 * share, y, f"{100 * share:.0f}%", ha="center", va="center", fontsize=6.0,
                        color="white" if col != NEUTRAL else INK)
            left += 100 * share
        ax.text(0, y + 0.37, SHORT[k], fontsize=6.4, fontweight="bold", color=INK, va="center")
        ax.text(0, y - 0.35, f"{int(r.k)} people, " + f"{int(r.n):,} votes".replace(",", "\u2009"), fontsize=6.0,
                color=INK2, va="center", ha="left")
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.65, 4.3)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Share of votes (%)")
    hs = [patches.Patch(color=COOL, label="warmer"), patches.Patch(color=NEUTRAL, label="no change"),
          patches.Patch(color=WARM, label="cooler")]
    ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(-0.02, 1.0), ncol=3, fontsize=6.0, handlelength=0.9,
              columnspacing=0.6, handletextpad=0.3, title="prefer", title_fontsize=6.0, alignment="left")
    save(fig, "fig2_sources")


# ============================================================================================ Fig. 3
PHASES = [("Rest", 0.0, 5.0), ("Round 1", 7.0, 23.3), ("Round 2", 26.0, 38.4)]
VOTES_AT = [("T1", 5.8), ("T2", 24.5), ("T3", 39.3)]


def _lab_minutes() -> pd.DataFrame:
    from . import data as d_
    m = d_.minutes().copy()
    m["key"] = m.participant_id + "/" + m.session_id
    m["t"] = np.floor((m.t_mid - m.groupby("key").t_mid.transform("min")) / 60).astype(int)
    return m


def _timecourse(ax, m, signal, ylabel, letter, ttl):
    """Mean over participants of the change from each session's rest mean (minutes 0-4), by session order."""
    for name, a, b in PHASES:
        ax.axvspan(a, b, color=PAPER_BG if name == "Rest" else "#fbf3e4", lw=0, zorder=0)
    for so, ls, col, band in ((1, "-", SRC_DARK["L"], SRC["L"]), (2, (0, (3, 1.6)), "#4f4e4a", "#9a9893")):
        g = m[m.session_order == so].dropna(subset=[signal]).copy()
        base = g[g.t <= 4].groupby("key")[signal].mean()
        g["rel"] = g[signal] - g.key.map(base)
        pm = g.groupby(["participant_id", "t"]).rel.mean().unstack()
        ts = [t for t in pm.columns if pm[t].notna().sum() >= 5 and t <= 40]
        mean = np.array([pm[t].mean() for t in ts])
        half = np.array([stats.t.ppf(0.975, pm[t].notna().sum() - 1) * pm[t].std(ddof=1) / np.sqrt(pm[t].notna().sum())
                         for t in ts])
        mean = pd.Series(mean).rolling(3, center=True, min_periods=1).mean().to_numpy()   # 3-min running mean
        half = pd.Series(half).rolling(3, center=True, min_periods=1).mean().to_numpy()
        ax.fill_between(ts, mean - half, mean + half, color=band, alpha=0.20 if so == 1 else 0.16, lw=0, zorder=1)
        ax.plot(ts, mean, color=col, lw=1.5, ls=ls, zorder=3,
                label="first session" if so == 1 else "second session")
    ax.axhline(0, color=AXIS, lw=0.6, zorder=1)
    ylo, yhi = ax.get_ylim()
    for name, a, b in PHASES:
        ax.text((a + b) / 2, yhi - (yhi - ylo) * 0.03, name, ha="center", va="top", fontsize=6.0, color=INK2)
    for t_, x in VOTES_AT:
        ax.axvline(x, color=MUTED, lw=0.5, ls=(0, (1, 1.2)), zorder=1)
        ax.text(x - 0.3, yhi - (yhi - ylo) * 0.12, t_, ha="right", va="top", fontsize=6.0, color=MUTED)
    ax.set_ylim(ylo, yhi)
    ax.set_xlim(0, 41)
    ax.set_xlabel("Minutes from the start of the session")
    ax.set_ylabel(ylabel)
    grid(ax, "y")
    title(ax, letter, ttl)


def fig3_lab() -> None:
    """Laboratory: time courses of wrist skin temperature and heart rate, and registered posterior effects."""
    import glob
    fig = plt.figure(figsize=(W2, 128 * MM))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.05], hspace=0.62, left=0.11, right=0.985, top=0.93, bottom=0.1)
    top = gs[0].subgridspec(1, 2, wspace=0.28)
    mins = _lab_minutes()
    ax = fig.add_subplot(top[0])
    _timecourse(ax, mins, "skin_temp", "Change in wrist skin temperature (°C)", "a",
                "Wrist skin temperature: still settling during rest")
    ax.legend(loc="lower right", fontsize=6.0, handlelength=2.2)
    rs = _t("labx_rest_tail").set_index("measure").loc["rest_slope"]
    ax.text(7.6, 1.12, f"still rising during rest:\n+{rs.est:.2f} °C/min\n(post hoc)", ha="left", va="top", fontsize=6.0,
            color=INK2, linespacing=1.25, zorder=4)
    ax = fig.add_subplot(top[1])
    _timecourse(ax, mins, "hr", "Change in heart rate (bpm)", "b", "Heart rate: up when work begins")
    # ---- registered posteriors
    bottom = gs[1].subgridspec(1, 4, wspace=0.12)
    res = _t("registered_results")
    res = res[res.analysis == "primary"]
    outcomes = [("D-skin_temp-primary", "skin_temp", "Wrist skin temp. (°C)", "bTask"),
                ("D-hr-primary", "hr", "Heart rate (bpm)", "bTask"),
                ("B-thermal_sensation-primary", "thermal_sensation", "Thermal sensation\n(log-odds, warmer)",
                 "bsnd"),
                ("B-thermal_satisfaction-primary", "thermal_satisfaction",
                 "Thermal satisfaction\n(log-odds, more satisfied)", "bsnd")]
    terms = [("work", "Work package\n(vs rest)"), ("bO", "Second session\n(vs first)"), ("bL", "Cool light\n(vs warm)"),
             ("bS", "Traffic sound\n(vs babble)")]
    for j, (stem, outcome, xl, wterm) in enumerate(outcomes):
        ax = fig.add_subplot(bottom[j])
        f = sorted(glob.glob(str(REG / f"{stem}-*.npz")))[0]
        z = np.load(f, allow_pickle=False)
        for i, (term, lab) in enumerate(terms):
            key = wterm if term == "work" else term
            dr = z[key]
            r = res[(res.outcome == outcome) & (res.term == key)].iloc[0]
            credible = (r.lo > 0) or (r.hi < 0)
            halfeye(ax, dr, 3 - i, SRC["L"], height=0.78, strong=credible)
        ax.axvline(0, color=INK2, lw=0.6, zorder=1)
        ax.set_ylim(-0.35, 4.0)
        ax.set_yticks([3 - i for i in range(4)])
        ax.set_yticklabels([t[1] for t in terms] if j == 0 else [], fontsize=6.2)
        no_yaxis(ax)
        ax.set_xlabel(xl, fontsize=6.6)
        grid(ax, "x")
        if j == 0:
            title(ax, "c", "Registered estimates (posterior distributions)", dx=-52, dy=8)
    save(fig, "fig3_lab")


# ============================================================================================ shared for Figs. 4-7
def src_chip(ax, x, y, key, transform=None, size=6.6, pad=0.24) -> None:
    """Source chip: the source letter in white on its colour (a mark; text itself never takes a series colour)."""
    ax.text(x, y, key, transform=transform if transform is not None else ax.transAxes, ha="center", va="center",
            fontsize=size, fontweight="bold", color="white" if key == "E" else INK, zorder=9, clip_on=False,
            bbox=dict(boxstyle=f"circle,pad={pad}", fc=SRC[key], ec="none"))


def col_header(ax, key, name, sub=None, y=1.13) -> None:
    """Column header above an axis: chip, bold name and an optional muted second line."""
    src_chip(ax, 0.035, y, key)
    ax.text(0.085, y, name, transform=ax.transAxes, ha="left", va="center", fontsize=7.0, fontweight="bold", color=INK)
    if sub:
        ax.text(0.085, y - 0.085, sub, transform=ax.transAxes, ha="left", va="center", fontsize=6.5, color=MUTED)


def row_title(fig, x, y, letter, text) -> None:
    fig.text(x, y, letter, fontsize=9, fontweight="bold", color=INK, va="baseline", ha="left")
    fig.text(x + 0.022, y, text, fontsize=7.5, fontweight="bold", color=INK, va="baseline", ha="left")


def nthin(x) -> str:
    return f"{int(x):,}".replace(",", " ")


def _ylab(ax, s) -> None:
    ax.set_ylabel(s, color=INK2, labelpad=3)


# ============================================================================================ Fig. 4
def fig4_occupant() -> None:
    """Laboratory, exploratory: rest-to-work change of the thermal votes (one dot per participant, the interval of the
    text) and the within-occupant link of the session difference in satisfaction with that in wrist warming."""
    v = _t("lab_votes")
    w = _t("lab_within_values")
    wi = _t("lab_within")
    con = _t("lab_contrasts")
    con = con[con.contrast == "work - rest"].set_index("variable")
    rng = np.random.default_rng(7)
    fig = plt.figure(figsize=(W2, 70 * MM))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.22, 1], wspace=0.36, left=0.085, right=0.985, top=0.83, bottom=0.19)
    ax = fig.add_subplot(gs[0])
    items = (("thermal_sensation", "Thermal\nsensation", "warmer", "cooler"),
             ("thermal_satisfaction", "Thermal\nsatisfaction", "more satisfied", "less satisfied"),
             ("thermal_preference", "Thermal\npreference", "towards warmer", "towards cooler"))
    step, ytop, ybot = 0.092, 1.02, -1.52
    for j, (item, lab, up, down) in enumerate(items):
        p = v.pivot_table(index=["participant_id", "session_id"], columns="time", values=item)
        d = (p[["T2", "T3"]].mean(axis=1) - p["T1"]).groupby("participant_id").mean().dropna()
        for val, g in d.groupby(d.round(3)):
            n = len(g)
            ax.scatter(j - 0.1 + (np.arange(n) - (n - 1) / 2) * step, np.full(n, val), s=24, color=SRC["L"],
                       ec="white", lw=0.6, zorder=3)
        r = con.loc[item]
        xm = j + 0.33
        ax.plot([xm, xm], [r.lo, r.hi], color=INK, lw=1.5, zorder=4, solid_capstyle="butt")
        ax.plot(xm, r.estimate, "o", ms=4.8, mfc="white", mec=INK, mew=1.1, zorder=5)
        ax.text(j + 0.1, ytop, f"↑ {up}", ha="center", va="center", fontsize=6.5, color=MUTED)
        ax.text(j + 0.1, ybot, f"↓ {down}", ha="center", va="center", fontsize=6.5, color=MUTED)
    ax.axhline(0, color=INK2, lw=0.7, zorder=1)
    ax.set_xticks([0.1, 1.1, 2.1], [it[1] for it in items], color=INK, fontsize=6.8)
    ax.tick_params(axis="x", length=0, pad=4)
    ax.set_xlim(-0.5, 2.62)
    ax.set_ylim(-1.7, 1.2)
    ax.set_yticks([-1.5, -1, -0.5, 0, 0.5, 1])
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}".replace("-", "−")))
    _ylab(ax, "Change from rest to work (scale points)")
    ax.spines["bottom"].set_visible(False)
    grid(ax, "y")
    h = [Line2D([], [], marker="o", ls="", mfc=SRC["L"], mec="white", ms=5, label="one participant"),
         Line2D([], [], marker="o", ls="-", color=INK, mfc="white", mec=INK, ms=4.4, lw=1.4,
                label="mean, 95 % interval")]
    ax.legend(handles=h, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=6.5, handletextpad=0.3,
              columnspacing=1.2, borderaxespad=0.15, handlelength=1.2)
    title(ax, "a", "From rest to work: satisfaction fell, sensation barely moved", dx=-30, dy=17)
    # ---- b: within-occupant double differences
    ax = fig.add_subplot(gs[1])
    e = w[(w.y == "thermal_satisfaction") & (w.x == "skin")]
    r = wi[(wi.window == 5) & (wi.y == "thermal_satisfaction") & (wi.x == "skin")].iloc[0]
    xs = np.linspace(e.dx.min() - 0.15, e.dx.max() + 0.15, 60)
    boots = []
    for _ in range(4000):
        idx = rng.integers(0, len(e), len(e))
        if np.ptp(e.dx.values[idx]) == 0:
            continue
        k_, b_ = np.polyfit(e.dx.values[idx], e.dy.values[idx], 1)
        boots.append(b_ + k_ * xs)
    boots = np.array(boots)
    ax.fill_between(xs, np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0), color=SRC["L"], alpha=0.16, lw=0)
    k_, b_ = np.polyfit(e.dx, e.dy, 1)
    ax.plot(xs, b_ + k_ * xs, color=SRC_DARK["L"], lw=1.5)
    ax.scatter(e.dx, e.dy, s=30, color=SRC["L"], ec="white", lw=0.8, zorder=4)
    top3 = e.sort_values("dy", ascending=False).head(3)                    # as WThermSatSkinLeaveThreeR (paper.py)
    rest3 = e[~e.participant_id.isin(top3.participant_id)]
    r3 = float(np.corrcoef(rest3.dx, rest3.dy)[0, 1])
    ax.scatter(top3.dx, top3.dy, s=95, fc="none", ec=INK2, lw=0.8, zorder=5)
    ax.axhline(0, color=AXIS, lw=0.6)
    ax.axvline(0, color=AXIS, lw=0.6)
    ax.set_xlabel("Wrist warming at work, session 2 − session 1 (°C)")
    _ylab(ax, "Satisfaction change at work,\nsession 2 − session 1 (points)")
    grid(ax, "both")
    ax.text(0.03, 0.04, f"r = {r.r:.2f}".replace("-", "−") + f", {int(r.n)} occupants\n"
            f"exact p = {r.p_exact:.3f} (Holm {r.p_holm:.2f})\n"
            f"without the three ringed: r = {r3:.2f}".replace("-", "−"), transform=ax.transAxes, ha="left", zorder=6,
            bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"),
            va="bottom", fontsize=6.5, color=INK2, linespacing=1.35)
    ax.text(0.97, 0.97, "↑ satisfaction fell less in session 2", transform=ax.transAxes, ha="right", va="top",
            fontsize=6.5, color=MUTED, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"), zorder=6)
    title(ax, "b", "More wrist warming, more loss of satisfaction", dx=-34, dy=17)
    save(fig, "fig4_occupant")


# ============================================================================================ Fig. 5
def fig5_link() -> None:
    """Within-person slopes in the three field cohorts (one column per cohort): each person's odds ratio with the pooled
    estimate, and preference shares by within-person wrist temperature."""
    s1 = _t("rep_h1_slopes")[["userid", "b", "se", "n"]].rename(columns={"userid": "pid"}).assign(cohort="S")
    cs = _t("coh_slopes")
    parts = pd.concat([s1, cs[cs.cohort.isin(["B", "E"])][["pid", "b", "se", "n", "cohort"]]])
    msz = lambda v: 2.2 + 0.15 * np.sqrt(v)                        # marker diameter (pt): area grows with the votes  # noqa: E731
    rt = _t("rep_tests").set_index("test").loc["H1"]
    vt = _first("val_tests")
    fl = _t("rep_flow").iloc[0]
    info = _first("val_info").set_index("dataset")
    pooled = {"S": (rt.est, rt.lo, rt.hi)}
    for k in ("B", "E"):
        r = vt[(vt.dataset == k) & (vt.analysis == "P1 skin")].iloc[0]
        pooled[k] = (r.est, r.lo, r.hi)
    people = {"S": int(fl.n_participants), "B": int(info.loc["B", "k"]), "E": int(info.loc["E", "k"])}
    votes = {"S": fl.n_votes, "B": info.loc["B", "n"], "E": info.loc["E", "n"]}
    cur = _t("coh_curve")
    fig = plt.figure(figsize=(W2, 122 * MM))
    L, R = 0.098, 0.985
    gs_a = fig.add_gridspec(1, 3, wspace=0.10, left=L, right=R, top=0.865, bottom=0.575)
    gs_b = fig.add_gridspec(1, 3, wspace=0.10, left=L, right=R, top=0.405, bottom=0.095)
    ylo, yhi = 0.25, 26.0
    fmt = mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}")
    a0 = b0 = None
    for c, k in enumerate(("S", "B", "E")):
        # ---- a: each person's odds ratio, sorted, with the pooled estimate as a band
        ax = fig.add_subplot(gs_a[c], sharey=a0)
        a0 = a0 or ax
        g = parts[parts.cohort == k].sort_values("b").reset_index(drop=True)
        n = len(g)
        est, lo, hi = pooled[k]
        ax.axhspan(np.exp(lo), np.exp(hi), color=SRC[k], alpha=0.18, lw=0, zorder=1)
        ax.axhline(np.exp(est), color=SRC_DARK[k], lw=1.3, zorder=2)
        ax.axhline(1, color=INK2, lw=0.7, zorder=1)
        for x_, r in enumerate(g.itertuples()):
            l_, h_ = np.exp(r.b - 1.96 * r.se), np.exp(r.b + 1.96 * r.se)
            ax.plot([x_, x_], [max(l_, ylo), min(h_, yhi)], color=SRC[k], lw=0.9, zorder=3, alpha=0.9)
            if h_ > yhi:
                ax.plot(x_, yhi, marker="^", ms=3.0, color=SRC[k], clip_on=False, zorder=3)
            if l_ < ylo:
                ax.plot(x_, ylo, marker="v", ms=3.0, color=SRC[k], clip_on=False, zorder=3)
            ax.plot(x_, np.exp(r.b), "o", ms=msz(r.n), mfc=SRC[k], mec=SRC_DARK[k], mew=0.5, zorder=4)
        ax.set_yscale("log")
        ax.set_ylim(ylo, yhi)
        ax.set_yticks([0.25, 0.5, 1, 2, 4, 8, 16])
        ax.yaxis.set_major_formatter(fmt)
        ax.yaxis.set_minor_locator(mpl.ticker.NullLocator())
        ax.set_xlim(-0.9, n - 0.1)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        grid(ax, "y")
        ax.text(0.04, 0.95, f"pooled OR {np.exp(est):.2f}", transform=ax.transAxes, ha="left", va="top",
                fontsize=6.8, fontweight="bold", color=INK)
        ax.text(0.04, 0.86, f"95 % interval {np.exp(lo):.2f}–{np.exp(hi):.2f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=6.5, color=INK2)
        ax.text(0.5, -0.045, "participants, sorted by slope", transform=ax.transAxes, ha="center", va="top",
                fontsize=6.5, color=MUTED)
        col_header(ax, k, NAME[k] + f" ({k})", f"{people[k]} people, {nthin(votes[k])} votes", y=1.13)
        if c == 0:
            _ylab(ax, "Odds ratio of preferring cooler\nper °C warmer wrist (log scale)")
            ax.text(n - 0.4, 0.95, "1 = no association", ha="right", va="top", fontsize=6.5, color=INK2)
            ax.text(n - 0.4, 0.74, "lines: participants, 95 % intervals\nband: pooled estimate, 95 % interval",
                    ha="right", va="top", fontsize=6.5, color=MUTED, linespacing=1.35)

        else:
            ax.tick_params(axis="y", labelleft=False)
        # ---- b: shares by relative wrist temperature
        ax = fig.add_subplot(gs_b[c], sharey=b0, sharex=b0)
        b0 = b0 or ax
        for outcome, col, mk, dxo in (("cooler", WARM, "o", 0.14), ("warmer", COOL, "s", -0.14)):
            q = cur[(cur.cohort == k) & (cur.outcome == outcome)].sort_values("mid")
            ax.vlines(q.mid + dxo, q.lo, q.hi, color=col, lw=1.1, alpha=0.75, zorder=2)
            ax.plot(q.mid + dxo, q["mean"], ls="", marker=mk, ms=4.2, mfc=col, mec="white", mew=0.6, zorder=3)
        ax.axhline(0, color=INK2, lw=0.7)
        ax.axvline(0, color=AXIS, lw=0.6)
        ax.set_xlim(-4.5, 3.5)
        ax.set_xticks([-4, -2, 0, 2])
        ax.set_ylim(-35, 35)
        ax.set_yticks([-30, -15, 0, 15, 30])
        ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:+.0f}".replace("-", "−")
                                                              if x else "0"))
        ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:+.0f}".replace("-", "−")
                                                              if x else "0"))
        grid(ax, "y")
        src_chip(ax, 0.06, 0.92, k)
        if c == 0:
            _ylab(ax, "Share of votes relative to the\nperson's average (percentage points)")
        else:
            ax.tick_params(axis="y", labelleft=False)
        if c == 1:
            ax.set_xlabel("Wrist skin temperature relative to the person's own mean (°C)")
    row_title(fig, 0.012, 0.968, "a", "Each person's link between wrist and preference")
    hz = [Line2D([], [], ls="", marker="o", ms=msz(v), mfc=MUTED, mec=INK2, mew=0.5, label=f"{v} votes")
          for v in (50, 200, 800)]
    fig.legend(handles=hz, loc="center right", bbox_to_anchor=(R, 0.968), ncol=3, fontsize=6.5, handlelength=0.8,
               columnspacing=1.2, borderaxespad=0, title=None)
    fig.text(0.695, 0.968, "dot size:", ha="right", va="center", fontsize=6.5, color=INK2)
    row_title(fig, 0.012, 0.472, "b", "Votes preferring cooler or warmer, by wrist temperature")
    h = [Line2D([], [], ls="", marker="o", ms=4.2, mfc=WARM, mec="white", mew=0.6, label="prefer cooler"),
         Line2D([], [], ls="", marker="s", ms=4.2, mfc=COOL, mec="white", mew=0.6, label="prefer warmer"),
         Line2D([], [], color=MUTED, lw=1.1, marker="", label="95 % interval")]
    fig.legend(handles=h, loc="center right", bbox_to_anchor=(R, 0.479), ncol=3, fontsize=6.5, handlelength=1.2,
               columnspacing=1.4, borderaxespad=0)
    save(fig, "fig5_link")


# ============================================================================================ Fig. 6
def fig6_air() -> None:
    """How much of the link is the air at the person: the pre-specified per-SD test and its per-degree version side by
    side (one key), and the simulations of what the test can detect, one column per cohort."""
    from .paper_val import _get
    t = pd.concat([_t("fx_same_tests"), _first("val_tests")], ignore_index=True)
    pdg = _t("dx_per_degree")
    draws = np.load(TAB / "dx_null_draws.npz")
    keys = [("S", "D"), ("B", "B"), ("E", "E")]
    fig = plt.figure(figsize=(W2, 124 * MM))
    L, R = 0.06, 0.985
    gs_t = fig.add_gridspec(1, 2, wspace=0.16, left=L, right=R, top=0.835, bottom=0.585)
    gs_b = fig.add_gridspec(1, 3, wspace=0.07, left=L, right=R, top=0.34, bottom=0.115)

    def pair(ax, get, xlabel, letter, ttl, note=None):
        for i, (k, ds) in enumerate(keys):
            a, s = get(k, ds)
            y = 2 - i
            for r, dy, mk, fill in ((a, 0.17, "s", True), (s, -0.17, "o", False)):
                ax.plot([r.lo, r.hi], [y + dy, y + dy], color=SRC[k], lw=1.6, zorder=2)
                ax.plot(r.est, y + dy, mk, ms=5.0, mfc=SRC[k] if fill else "white", mec=SRC[k], mew=1.2, zorder=3)
            src_chip(ax, -0.045, y, k, transform=mpl.transforms.blended_transform_factory(ax.transAxes, ax.transData))
        ax.axvline(0, color=INK2, lw=0.7, zorder=1)
        ax.set_yticks([])
        no_yaxis(ax)
        ax.set_ylim(-0.55, 2.55)
        ax.set_xlabel(xlabel)
        grid(ax, "x")
        title(ax, letter, ttl, dx=-24, dy=26)
        if note:
            ax.text(1.0, 2.0, note, transform=mpl.transforms.blended_transform_factory(ax.transAxes, ax.transData),
                    ha="right", va="center", fontsize=6.5, color=MUTED)

    ax = fig.add_subplot(gs_t[0])
    pair(ax, lambda k, ds: (_get(t, ds, "P2 ambient component"), _get(t, ds, "P2 skin-specific component")),
         "Log-odds of preferring cooler per within-person SD", "a", "Per SD, as pre-specified for P2 (S: exploratory)",
         note=None)
    ax = fig.add_subplot(gs_t[1])
    per = lambda an: (lambda k, ds: pdg[(pdg.dataset == ds) & (pdg.analysis == an)].iloc[0])        # noqa: E731
    pair(ax, lambda k, ds: (per("ambient per degC")(k, ds), per("skin-specific per degC")(k, ds)),
         "Log-odds of preferring cooler per °C of the wrist component", "b", "Per degree (post hoc)")
    hk = [Line2D([], [], marker="s", ls="-", color=INK2, mfc=INK2, mec=INK2, ms=4.6, lw=1.4,
                 label="ambient part (follows the air at the person)"),
          Line2D([], [], marker="o", ls="-", color=INK2, mfc="white", mec=INK2, ms=4.6, lw=1.4,
                 label="skin-specific part (the rest of the wrist signal)"),
          ]
    fig.legend(handles=hk, loc="center left", bbox_to_anchor=(L, 0.885), ncol=2, fontsize=6.5, handlelength=1.8,
               columnspacing=2.0, borderaxespad=0, title=None)
    fig.text(R, 0.885, "lines: 95 % intervals", ha="right", va="center", fontsize=6.5, color=MUTED)
    # ---- c: simulation ridgelines, one column per cohort
    models = [("S", "W", "wrist signal only"), ("N", "M", "measured air at the person only"),
              ("A", "A", "true air, both sensors noisy")]
    tones = {"S": "#a9a7a1", "N": "#6b6964", "A": "#2f2e2b"}
    styles = {"S": (0, (1.2, 1.2)), "N": (0, (4, 1.6)), "A": "-"}
    xs = np.linspace(-0.8, 1.35, 400)
    c0 = None
    for c, (k, ds) in enumerate(keys):
        ax = fig.add_subplot(gs_b[c], sharey=c0, sharex=c0)
        c0 = c0 or ax
        for j, (m, letter, _) in enumerate(models):
            yb = 2 - j
            d = draws[f"{ds}_{m}"]
            dens = stats.gaussian_kde(d)(xs)
            dens = dens / dens.max() * 0.8
            lo, hi = np.percentile(d, [2.5, 97.5])
            inside = (xs >= lo) & (xs <= hi)
            ax.fill_between(xs, yb, yb + dens, color=tones[m], alpha=0.10, lw=0, zorder=2)
            ax.fill_between(xs[inside], yb, yb + dens[inside], color=tones[m], alpha=0.30, lw=0, zorder=2)
            ax.plot(xs, yb + dens, color=tones[m], lw=1.0, ls=styles[m], zorder=3)
            ax.plot([xs[0], 1.76], [yb, yb], color=tones[m], lw=0.5, zorder=2)
        obs = float(draws[f"{ds}_observed"][0])
        for j, (m, letter, _) in enumerate(models):        # observed within the middle 95 % of the replicates?
            lo, hi = np.percentile(draws[f"{ds}_{m}"], [2.5, 97.5])
            fits = lo <= obs <= hi
            ax.text(1.74, 2 - j + 0.12, "fits" if fits else "excluded", ha="right", va="bottom", fontsize=6.5,
                    color=INK if fits else MUTED, fontweight="bold" if fits else "normal", zorder=6)
        ax.plot([obs, obs], [-0.05, 2.95], color=SRC_DARK[k], lw=1.8, zorder=5)
        ax.plot(obs, 2.95, "D", ms=5.0, mfc=SRC[k], mec=INK, mew=0.6, zorder=6, clip_on=False)
        ax.text(obs + 0.09, 2.95, "observed", fontsize=6.5, color=INK, va="center", ha="left", zorder=6)
        ax.axvline(0, color=AXIS, lw=0.6, zorder=1)
        ax.set_xlim(-0.8, 1.76)
        ax.set_xticks([-0.5, 0, 0.5, 1.0])
        ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}".replace("-", "−")))
        ax.set_ylim(-0.12, 3.15)
        ax.set_yticks([2, 1, 0])
        if c == 0:
            ax.set_yticklabels([mm[1] for mm in models], fontsize=7, fontweight="bold")
            for tl, (m, _, _) in zip(ax.get_yticklabels(), models):
                tl.set_color(tones[m] if m != "S" else MUTED)
        else:
            ax.tick_params(axis="y", labelleft=False)
        ax.tick_params(axis="y", length=0, pad=3)
        ax.spines["left"].set_visible(False)
        grid(ax, "x")
        col_header(ax, k, NAME[k] + f" ({k})", y=1.07)
        if c == 1:
            ax.set_xlabel("Per-SD difference, ambient minus skin-specific part")
    row_title(fig, 0.012, 0.47, "c", "What the test could detect (post hoc): votes simulated as if preference depended only on")
    hs = [Line2D([], [], color=tones[m], lw=1.4, ls=styles[m], label=f"{letter}: {lab}") for m, letter, lab in models]
    fig.legend(handles=hs, loc="center left", bbox_to_anchor=(L, 0.43), ncol=3, fontsize=6.5, handlelength=2.2,
               columnspacing=1.6, borderaxespad=0)
    fig.text(R, 0.006, "fits / excluded: observed value inside / outside\nthe middle 95 % of the simulated values",
             ha="right", va="bottom", fontsize=6.5, color=MUTED, linespacing=1.3)
    save(fig, "fig6_air")


# ============================================================================================ Fig. 7
def fig7_sensing() -> None:
    """Out-of-sample comparison of skin and near-body temperature, and how many votes a person's slope needs."""
    import seaborn as sns
    from .paper_val import _get
    parts = {"S": _t("fx_same_cv_parts"), "B": _first("val_B_cv"), "E": _first("val_E_cv")}
    cv = pd.concat([_t("fx_same_cv"), _first("val_cv")], ignore_index=True)
    lp = _t("fx_learning_parts")
    lc = _t("fx_learning")
    tau = {"S": _t("rep_tests").set_index("test").loc["H1"].tau}
    vt = _first("val_tests")
    fig = plt.figure(figsize=(W2, 78 * MM))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.46, left=0.06, right=0.985, top=0.71, bottom=0.15)
    # ---- a
    ax = fig.add_subplot(gs[0])
    rows = [dict(cohort=k, d=v_) for k in ("S", "B", "E") for v_ in (parts[k]["skin"] - parts[k]["nb"]).to_numpy()]
    df = pd.DataFrame(rows)
    from .paper_val import EQ
    m_ = float(EQ)
    ax.axvspan(-m_, m_, color="#e9e8e1", lw=0, zorder=0)
    for xb in (-m_, m_):                                       # the margin, readable without zooming
        ax.axvline(xb, color=MUTED, lw=0.7, ls=(0, (3, 2)), zorder=1)
    sns.swarmplot(data=df, x="d", y="cohort", hue="cohort", palette=SRC, order=["S", "B", "E"], size=3.4,
                  edgecolor="white", linewidth=0.4, ax=ax, legend=False, zorder=3, alpha=0.85)
    tr = mpl.transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for i, (k, ds) in enumerate((("S", "D"), ("B", "B"), ("E", "E"))):
        r = _get(cv, ds, "P3 skin minus near-body")
        ax.plot([r.lo90, r.hi90], [i + 0.36] * 2, color=INK, lw=1.7, zorder=4, solid_capstyle="butt")
        ax.plot(r.est, i + 0.36, "D", ms=4.4, color=INK, mec="white", mew=0.5, zorder=5)
        src_chip(ax, -0.04, i, k, transform=tr)
    ax.text(0.123, 0.36, "exploratory", ha="right", va="center", fontsize=6.5, color=MUTED)
    ax.axvline(0, color=INK2, lw=0.7, zorder=1)
    ax.set_yticks([])
    no_yaxis(ax)
    ax.set_ylabel("")
    lim = 0.125
    ax.set_xlim(-lim, lim)
    ax.set_xticks([-0.1, -0.05, 0, 0.05, 0.1])
    ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}".replace("-", "−")))
    ax.set_xlabel("Out-of-sample log-loss, skin minus near-body (nats per vote)")
    grid(ax, "x")
    ax.set_ylim(2.65, -0.95)
    ax.text(0.0, -0.72, f"equivalence\nmargin ±{m_:g}", ha="center", va="center", fontsize=6.5, color=INK2,
            linespacing=1.15, zorder=6, bbox=dict(boxstyle="square,pad=0.15", fc="#e9e8e1", ec="none"))
    ax.text(-lim + 0.003, -0.72, "← skin predicted\nbetter", ha="left", va="center", fontsize=6.5,
            color=MUTED, linespacing=1.15)
    ax.text(lim - 0.003, -0.72, "near-body\npredicted better →", ha="right", va="center", fontsize=6.5,
            color=MUTED, linespacing=1.15)
    h = [Line2D([], [], marker="o", ls="", mfc=MUTED, mec="white", ms=4.2, label="one participant"),
         Line2D([], [], marker="D", ls="-", color=INK, mfc=INK, mec=INK, ms=3.8, lw=1.5, label="mean, 90 % interval")]
    ax.legend(handles=h, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=6.5, handletextpad=0.3,
              columnspacing=1.2, borderaxespad=0.15, handlelength=1.4)
    title(ax, "a", "Skin or near-body temperature, out of sample", dx=-20, dy=50)
    # ---- b: a person's interval after n votes against the spread of slopes between people
    ax = fig.add_subplot(gs[1])
    tau["B"] = vt[(vt.dataset == "B") & (vt.analysis == "P1 skin")].iloc[0].tau
    mu = {"S": _t("rep_tests").set_index("test").loc["H1"].est,
          "B": vt[(vt.dataset == "B") & (vt.analysis == "P1 skin")].iloc[0].est}
    rows, y, yt, ytl = [], 0.0, [], []
    for ds, k in (("B", "B"), ("D", "S")):                          # drawn bottom-up: B below, S above
        m = lc[lc.dataset == ds].sort_values("n", ascending=False)
        vpw = m.votes_per_week.iloc[0]
        npe = len(lp[(lp.dataset == ds) & (~lp.failed)].pid.unique())
        y0 = y
        for _, r in m.iterrows():
            yt.append(y)
            ytl.append(f"{int(r.n)} votes ({r.n / vpw:.1f} wk)")
            hw = 1.96 * r.se_median
            ax.plot([np.exp(mu[k] - hw), np.exp(mu[k] + hw)], [y, y], color=SRC_DARK[k], lw=2.4, zorder=4,
                    solid_capstyle="butt")
            for xe in (np.exp(mu[k] - hw), np.exp(mu[k] + hw)):
                ax.plot([xe, xe], [y - 0.16, y + 0.16], color=SRC_DARK[k], lw=1.3, zorder=4)
            ax.plot(np.exp(mu[k]), y, "o", ms=4.6, mfc="white", mec=SRC_DARK[k], mew=1.3, zorder=5)
            y += 1.0
        lo_b, hi_b = np.exp(mu[k] - 1.96 * tau[k]), np.exp(mu[k] + 1.96 * tau[k])
        ax.add_patch(patches.Rectangle((lo_b, y0 - 0.45), hi_b - lo_b, (y - 1.0) - y0 + 0.9, fc=SRC[k], alpha=0.16,
                                       lw=0, zorder=1))
        ax.plot([np.exp(mu[k])] * 2, [y0 - 0.45, y - 0.55], color=SRC_DARK[k], lw=0.8, ls=(0, (2, 2)), zorder=2)
        src_chip(ax, -0.02, y - 0.05, k, transform=mpl.transforms.blended_transform_factory(ax.transAxes, ax.transData))
        ax.text(0.035, y - 0.05, f"{NAME[k]}: {npe} people with ≥200 votes",
                transform=mpl.transforms.blended_transform_factory(ax.transAxes, ax.transData), ha="left", va="center",
                fontsize=6.5, color=INK2)
        y += 1.0
    ax.axvline(1, color=INK2, lw=0.7, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(0.62, 4.2)
    ax.set_xticks([0.75, 1, 1.5, 2, 3, 4])
    ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda x, _: f"{x:g}"))
    ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    ax.set_yticks(yt, ytl, fontsize=6.5)
    ax.tick_params(axis="y", length=0, pad=3)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.7, y - 0.4)
    ax.set_xlabel("Odds ratio of preferring cooler per °C (log scale)")
    grid(ax, "x")
    hk = [Line2D([], [], color=INK2, lw=2.4, label="width of one person's 95 % interval after n votes (median)"),
          Line2D([], [], color=INK2, lw=0.8, ls=(0, (2, 2)), marker="o", ms=4.4, mfc="white", mec=INK2, mew=1.2,
                 label="pooled slope (centre of every bar)"),
          patches.Patch(fc=MUTED, alpha=0.3, lw=0, label="95 % of people's slopes (pooled ± 1.96 τ)")]
    ax.legend(handles=hk, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=1, fontsize=6.5, handlelength=1.8,
              borderaxespad=0.15)
    title(ax, "b", "One person's interval versus the spread between people", dx=-62, dy=50)
    save(fig, "fig7_sensing")


# ============================================================================================ Fig. S1
def figS1_secondary() -> None:
    """Singapore cohort: the four secondary pre-specified tests that were not supported (H2-H5). Left: H2 (person means
    with the within- and between-person slopes); right, stacked: the one-dimensional tests H3, H4, H5, each with its
    verdict and estimate in a note and a direction cue."""
    import seaborn as sns
    from .replication import EQ_BOUND
    pm = _t("rep_person_means")
    h2 = _t("rep_h2_contextual").iloc[0]
    cv = _t("rep_h3_cv")
    f4 = _t("rep_h4_slopes")
    t = _t("rep_tests")
    sec = _t("rep_secondary").set_index("test")
    fm = lambda x, d=2: f"{x:.{d}f}".replace("-", "\u2212")                              # noqa: E731
    fh = lambda x: "1.00" if x > 0.995 else f"{x:.2f}"                                   # noqa: E731
    col, dark = SRC["S"], SRC_DARK["S"]
    fig = plt.figure(figsize=(W2, 104 * MM))
    gs = fig.add_gridspec(3, 2, width_ratios=[1.0, 1.32], wspace=0.24, hspace=1.9, left=0.09, right=0.985, top=0.865,
                          bottom=0.09)

    def head(ax, letter, text, note, dx=-30, dy=27):
        """Title, then the verdict note directly below it (offsets in points, so titles of a row align)."""
        title(ax, letter, text, dx=dx, dy=dy)
        ax.annotate(note, xy=(0, 1), xycoords="axes fraction", xytext=(0, dy - 4), textcoords="offset points",
                    fontsize=6.5, color=INK2, ha="left", va="top", linespacing=1.3)

    def cue(ax, text, right=True):
        ax.text(0.99 if right else 0.01, 0.96, text, transform=ax.transAxes, fontsize=6.5, color=MUTED,
                ha="right" if right else "left", va="top")

    # ---- a: H2, person means with the two slopes (drawn over the range of the person means only)
    ax = fig.add_subplot(gs[:, 0])
    ax.scatter(pm.tskin, pm.y, s=30, fc=col, ec="white", lw=0.6, alpha=0.9, zorder=3)
    xs = np.linspace(pm.tskin.min(), pm.tskin.max(), 20)
    xm, ym = pm.tskin.mean(), pm.y.mean()
    ax.plot(xs, ym + h2.b_within * (xs - xm), color=dark, lw=1.6, zorder=2)
    ax.plot(xs, ym + h2.b_between * (xs - xm), color=INK2, lw=1.3, ls=(0, (3, 2)), zorder=2)
    ax.text(xs[0] + 0.05, ym + h2.b_within * (xs[0] - xm) - 0.045, "within persons", fontsize=6.5, color=dark, ha="left",
            va="top")
    ax.text(xs[0], ym + h2.b_between * (xs[0] - xm) + 0.05, "between persons", fontsize=6.5, color=INK2, ha="left",
            va="bottom")
    ax.set_xlim(xs[0] - 0.5, xs[-1] + 0.5)
    ax.set_ylim(-0.25, 1.05)
    ax.set_xlabel("Participant's mean wrist skin temperature (\u00b0C)")
    ax.set_ylabel("Participant's mean preference score\n(\u22121 warmer, 0 no change, +1 cooler)")
    grid(ax, "both")
    head(ax, "a", "H2: within- vs between-person slope",
         f"not supported: between \u2212 within {fm(h2.contextual)} per \u00b0C\n"
         f"(95 % CI {fm(h2.lo)} to {fm(h2.hi)}; Holm p = {fh(sec.loc['H2', 'p_holm'])})", dx=-34)

    # ---- b: H3, out-of-sample change in log-loss per participant
    ax = fig.add_subplot(gs[0, 1])
    d = cv.delta.to_numpy()
    sns.swarmplot(x=d, color=col, size=3.8, edgecolor="white", linewidth=0.4, ax=ax, zorder=3)
    ax.plot([d.mean()] * 2, [-0.32, 0.32], color=INK, lw=1.6, zorder=4)
    ax.axvline(0, color=INK2, lw=0.6)
    ax.set_ylim(0.55, -0.55)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Change in log-loss when skin temperature is added (nats per vote)")
    grid(ax, "x")
    cue(ax, "\u2190 better with skin", right=False)
    head(ax, "b", "H3: out-of-sample value of skin temperature",
         f"not supported: lower in {int((d < 0).sum())} of {len(d)}, mean {fm(d.mean(), 3)} (bar); "
         f"Holm p = {fh(sec.loc['H3', 'p_holm'])}", dx=-8)

    # ---- c: H4, first week minus weeks 2-4 per participant, with the pooled estimate
    ax = fig.add_subplot(gs[1, 1])
    b4 = f4.b.to_numpy()
    sns.swarmplot(x=b4, color=col, size=3.8, edgecolor="white", linewidth=0.4, ax=ax, zorder=3)
    m4 = t[t.test == "H4"].iloc[0]
    ax.plot([m4.lo, m4.hi], [0.42, 0.42], color=INK, lw=1.4, zorder=4)
    ax.plot(m4.est, 0.42, "D", ms=4.0, color=INK, zorder=5)
    ax.axvline(0, color=INK2, lw=0.6)
    ax.set_ylim(0.62, -0.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Heart rate, first week minus weeks 2\u20134 (bpm)")
    grid(ax, "x")
    cue(ax, "higher in the first week \u2192")
    head(ax, "c", "H4: first-week heart rate",
         f"not supported: pooled {fm(m4.est)} bpm (diamond; 95 % CI {fm(m4.lo)} to {fm(m4.hi)}); "
         f"Holm p = {fh(sec.loc['H4', 'p_holm'])}", dx=-8, dy=18)

    # ---- d: H5, sound level and illuminance against the equivalence bounds
    ax = fig.add_subplot(gs[2, 1])
    ax.axvspan(-EQ_BOUND, EQ_BOUND, color=PAPER_BG, lw=0, zorder=0)
    h5 = t[t.test == "H5"].reset_index(drop=True)
    for i_, r in h5.iterrows():
        y = len(h5) - 1 - i_
        ax.plot([r.lo, r.hi], [y, y], color=col, lw=0.9, zorder=2)
        ax.plot([r.lo90, r.hi90], [y, y], color=col, lw=2.8, zorder=2, solid_capstyle="butt")
        ax.plot(r.est, y, "o", ms=4.6, mfc=dark, mec="white", mew=0.6, zorder=3)
        if "sound" in r.term:
            ax.text(r.hi, y + 0.3, "sound level at home, per 10 dB", fontsize=6.5, color=INK2, ha="right", va="bottom")
        else:
            ax.text(EQ_BOUND + 0.04, y, "illuminance at work, per doubling", fontsize=6.5, color=INK2, ha="left",
                    va="center")
    ax.axvline(0, color=INK2, lw=0.6)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.6, len(h5) - 0.1)
    ax.set_xlim(-0.45, 1.1)
    ax.set_xlabel("Log-odds of preferring cooler (thick: 90 %, thin: 95 % interval)")
    grid(ax, "x")
    head(ax, "d", "H5: sound level and illuminance",
         "not supported: sound level went with preferring cooler; illuminance\n"
         f"was not shown to lie within the equivalence bounds (shaded, \u00b1{EQ_BOUND:g})", dx=-8, dy=27)
    save(fig, "figS1_secondary")


def run() -> None:
    setup()
    fig1_design()
    fig2_sources()
    fig3_lab()
    fig4_occupant()
    fig5_link()
    fig7_sensing()
    if (TAB / "dx_null_draws.npz").exists():
        fig6_air()
