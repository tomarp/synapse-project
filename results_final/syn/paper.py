"""Numbers, generated tables and figures of the results paper.

Three layers of evidence: the registered blind analysis of the laboratory experiment (``registered``), the discovery
analysis within occupants (``lab``) and the pre-specified replication in an independent field dataset (``replication``).
Colour has one meaning throughout: laboratory vermillion, field replication blue; lighting orange and soundscape sky blue
where factors are compared; ink for pooled estimates.
"""
from __future__ import annotations

import shutil

import numpy as np
import pandas as pd
from matplotlib import patches
from matplotlib import pyplot as plt
from scipy import stats

from . import data, facts, supp
from .common import DOUBLE, FIG, INK, INK2, MM, NUM, PAPER, SEED, TAB, panel, save, style
from .replication import EQ_BOUND, meta

LAB, FIELD = "#D55E00", "#0072B2"
LIGHTC, SOUNDC, ORDERC, WORKC = "#E69F00", "#56B4E9", "#CC79A7", "#009E73"
GRID, REST_BG, WORK_BG = "#EDEDED", "#F3F3F3", "#FBF6EC"
SENS = ["#2166AC", "#92C5DE", "#E3E3E3", "#F4A582", "#B2182B"]
EVAL = ["#B35806", "#F1A340", "#E3E3E3", "#998EC3", "#542788"]
PHASES = [("Rest", 0.0, 5.0), ("Round 1", 7.0, 23.3), ("Round 2", 26.0, 38.4)]
VOTES_AT = [("T1", 5.8), ("T2", 24.5), ("T3", 39.3)]
K = {"thermal_sensation": "ThermSens", "thermal_satisfaction": "ThermSat", "thermal_preference": "ThermPref",
     "air_movement_preference": "AirMov", "acoustic_assessment": "AcAss", "acoustic_satisfaction": "AcSat",
     "light_assessment": "LightAss", "light_satisfaction": "LightSat", "air_quality_assessment": "AqAss",
     "air_quality_satisfaction": "AqSat", "skin": "Skin", "face": "Face", "hr": "Hr", "task_difficulty": "Diff",
     "task_engagement": "Eng", "cognitive_load": "Load", "emotional_arousal": "Arou", "relaxation_alertness": "Alert",
     "task_focus": "Focus", "emotional_valence": "Val", "emotional_stability": "Stab"}


def _t(name: str) -> pd.DataFrame:
    return pd.read_csv(TAB / f"{name}.tsv", sep="\t")


def _grid(ax, axis="x"):
    ax.grid(axis=axis, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def _fmt(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace("-", "−")


def _pt(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# ============================================================================================ numbers
def numbers() -> None:
    N = NUM
    # ---- laboratory: room, votes, contrasts
    room = _t("lab_room").set_index(["phase", "variable"])
    N.set("TaWork", room.loc[("work", "air_temperature"), "mean"], "{:.1f}")
    N.set("TaWorkSd", room.loc[("work", "air_temperature"), "sd"], "{:.1f}")
    N.set("RhWork", room.loc[("work", "relative_humidity"), "mean"], "{:.0f}")
    N.set("COtwoWork", room.loc[("work", "co2"), "mean"], "{:.0f}")
    pmv = _t("thermo_pmv")
    N.set("PmvRest", pmv[np.isclose(pmv.met, 1.0)].pmv.iloc[0], "{:.2f}")
    N.set("PmvWork", pmv[np.isclose(pmv.met, 1.2)].pmv.iloc[0], "{:.2f}")
    N.set("Clo", pmv.clo.iloc[0], "{:.2f}")
    prof = _t("lab_profile")
    N.set("MoreAirShare", 100 * prof[(prof.item == "air_movement_preference") & (prof.level == 1)].share.mean(), "{:.0f}")
    for t in ("T1", "T2", "T3"):
        N.set(f"ThermSensMean{t}", prof[(prof.item == "thermal_sensation") & (prof.time == t)]["mean"].iloc[0], "{:.2f}")
        N.set(f"ThermSatMean{t}", prof[(prof.item == "thermal_satisfaction") & (prof.time == t)]["mean"].iloc[0], "{:.2f}")
    c = _t("lab_contrasts")
    for _, r in c[c.contrast == "work - rest"].iterrows():
        k = K[r.variable] + "Work"
        N.set(k, r.estimate, "{:.2f}")
        N.set(k + "Lo", r.lo, "{:.2f}")
        N.set(k + "Hi", r.hi, "{:.2f}")
        N.p(k + "P", r.p)
        N.p(k + "Pg", r.p_group)
        N.set(k + "Cons", int(r.consistent), "{}")
        N.set(k + "N", int(r.n), "{}")
    # ---- laboratory: registered estimates
    reg = _t("registered_results")
    reg = reg[reg.analysis == "primary"]
    for o, ko in (("skin_temp", "Skin"), ("hr", "Hr"), ("face_temp_bg", "Face"), ("thermal_sensation", "ThermSens"),
                  ("thermal_satisfaction", "ThermSat"), ("acoustic_satisfaction", "AcSat"), ("A1", "Rt")):
        for t, kt in (("bTask", "Work"), ("bsnd", "Work"), ("bO", "Order"), ("bL", "Light"), ("bS", "Sound")):
            r = reg[(reg.outcome == o) & (reg.term == t)]
            if not len(r):
                continue
            r = r.iloc[0]
            k = "Reg" + ko + kt
            N.set(k, r["median"], "{:.2f}")
            N.set(k + "Lo", r.lo, "{:.2f}")
            N.set(k + "Hi", r.hi, "{:.2f}")
            N.set(k + "Pd", r.pd, "{:.2f}")
            N.set(k + "Verdict", str(r.verdict))
    # ---- laboratory: discovery (within occupants) and crossover
    wi = _t("lab_within")
    for _, r in wi[wi.window == 5].iterrows():
        k = "W" + K[r.y] + K[r.x]
        N.set(k + "R", r.r, "{:.2f}")
        N.p(k + "P", r.p_exact)
        N.set(k + "Slope", r.slope, "{:.2f}")
        N.set(k + "SlopeLo", r.slope_lo, "{:.2f}")
        N.set(k + "SlopeHi", r.slope_hi, "{:.2f}")
        N.set(k + "SlopeLight", r.slope_light, "{:.2f}")
        N.p(k + "PLight", r.p_light)
        N.set(k + "Rho", r.rho, "{:.2f}")
        N.set(k + "LooMin", r.loo_min, "{:.2f}")
        N.set(k + "LooMax", r.loo_max, "{:.2f}")
        N.set(k + "Rb", r.r_between, "{:.2f}")
        N.p(k + "Pb", r.p_between)
        N.set(k + "N", int(r.n), "{}")
        if np.isfinite(r.get("p_holm", np.nan)):
            N.p(k + "Pholm", r.p_holm)
    for w_, kw in ((2, "Two"), (10, "Ten")):
        r = wi[(wi.window == w_) & (wi.y == "thermal_satisfaction") & (wi.x == "skin")].iloc[0]
        N.set(f"WThermSatSkin{kw}R", r.r, "{:.2f}")
        N.p(f"WThermSatSkin{kw}P", r.p_exact)
    wv = _t("lab_within_values")
    e = wv[(wv.y == "thermal_satisfaction") & (wv.x == "skin")]
    top = e.sort_values("dy", ascending=False).head(3).participant_id
    rest_ = e[~e.participant_id.isin(top)]
    N.set("WThermSatSkinLeaveThreeR", float(np.corrcoef(rest_.dx, rest_.dy)[0, 1]), "{:.2f}")
    N.set("WThermSatSkinLeaveThreeN", len(rest_), "{}")
    cx = _t("lab_crossover")
    for _, r in cx.iterrows():
        k = "X" + K[r.variable] + ("Rest" if r.phase == "rest" else "")
        for f_, lab in (("order", "Order"), ("light", "Light")):
            N.set(k + lab, r[f_], "{:.2f}")
            if np.isfinite(r[f_ + "_lo"]):
                N.set(k + lab + "Lo", r[f_ + "_lo"], "{:.2f}")
                N.set(k + lab + "Hi", r[f_ + "_hi"], "{:.2f}")
        if np.isfinite(r.p_order):
            N.p(k + "OrderP", r.p_order)
        N.p(k + "LightP", r.p_light_rerand)
    hr = c[(c.variable == "hr")]
    # ---- replication
    fl = _t("rep_flow").iloc[0]
    for k_, key, f_ in (("RepNraw", "n_raw", "{:.0f}"), ("RepNretained", "n_retained", "{:.0f}"),
                        ("RepNall", "n_participants_all", "{:.0f}"), ("RepN", "n_participants", "{:.0f}"),
                        ("RepNvotes", "n_votes", "{:.0f}"), ("RepVotesMin", "votes_min", "{:.0f}"),
                        ("RepVotesMax", "votes_max", "{:.0f}"), ("RepTskin", "tskin_mean", "{:.1f}"),
                        ("RepTskinSdWithin", "tskin_sd_within", "{:.1f}"), ("RepTenv", "tenv_mean", "{:.1f}"),
                        ("RepTenvLo", "tenv_p5", "{:.1f}"), ("RepTenvHi", "tenv_p95", "{:.1f}")):
        N.set(k_, fl[key], f_)
    N.set("RepShareCooler", 100 * fl.share_cooler, "{:.0f}")
    N.set("RepShareWarmer", 100 * fl.share_warmer, "{:.0f}")
    t = _t("rep_tests")
    sec = _t("rep_secondary").set_index("test")
    for _, r in t.iterrows():
        k = {"H1": "RepHone", "H1b": "RepHoneB", "H4": "RepHfour"}.get(r.test) or (
            "RepHfiveSound" if "sound" in r.term else "RepHfiveLight")
        N.set(k, r.est, "{:.2f}")
        N.set(k + "Lo", r.lo, "{:.2f}")
        N.set(k + "Hi", r.hi, "{:.2f}")
        N.p(k + "P", r.p)
        N.set(k + "K", int(r.k), "{}")
        N.set(k + "Npos", int(r.n_pos), "{}")
        N.p(k + "Psign", r.p_sign)
        N.set(k + "Tau", r.tau, "{:.2f}")
        N.set(k + "PredLo", r.pred_lo, "{:.2f}")
        N.set(k + "PredHi", r.pred_hi, "{:.2f}")
        if r.test in ("H1", "H1b") or r.test == "H5":
            N.set(k + "Or", np.exp(r.est), "{:.2f}")
            N.set(k + "OrLo", np.exp(r.lo), "{:.2f}")
            N.set(k + "OrHi", np.exp(r.hi), "{:.2f}")
        if r.test == "H5":
            N.set(k + "Lo90", r.lo90, "{:.2f}")
            N.set(k + "Hi90", r.hi90, "{:.2f}")
            N.p(k + "Ptost", r.p_tost)
    for h, k in (("H1b", "RepHoneB"), ("H2", "RepHtwo"), ("H3", "RepHthree"), ("H4", "RepHfour"), ("H5", "RepHfive")):
        if h in sec.index:
            N.p(k + "Pholm", sec.loc[h, "p_holm"])
            N.p(k + "Praw", sec.loc[h, "p"])
    N.set("RepEqBound", EQ_BOUND, "{:.2f}")
    N.set("RepEqOrLo", np.exp(-EQ_BOUND), "{:.2f}")
    N.set("RepEqOrHi", np.exp(EQ_BOUND), "{:.2f}")
    me = _t("rep_h1_marginal")
    N.set("RepAme", 100 * me.ame.mean(), "{:.1f}")
    N.set("RepAmeMin", 100 * me.ame.min(), "{:.1f}")
    N.set("RepAmeMax", 100 * me.ame.max(), "{:.1f}")
    s1b = _t("rep_h1b_slopes")
    N.set("RepHoneBDropped", int(s1b.se.isna().sum()), "{}")
    h2 = _t("rep_h2_contextual").iloc[0]
    for key, k in (("b_within", "Within"), ("b_between", "Between"), ("contextual", "Context")):
        N.set("RepHtwo" + k, h2[key], "{:.3f}")
    N.set("RepHtwoWithinLo", h2.within_lo, "{:.3f}")
    N.set("RepHtwoWithinHi", h2.within_hi, "{:.3f}")
    N.set("RepHtwoBetweenLo", h2.between_lo, "{:.3f}")
    N.set("RepHtwoBetweenHi", h2.between_hi, "{:.3f}")
    N.set("RepHtwoContextLo", h2.lo, "{:.3f}")
    N.set("RepHtwoContextHi", h2.hi, "{:.3f}")
    N.set("RepHtwoNboot", int(h2.n_boot), "{}")
    h3 = _t("rep_h3_summary").iloc[0]
    N.set("RepHthreeK", int(h3.k), "{}")
    N.set("RepHthreeBetter", int(h3.n_better), "{}")
    N.set("RepHthreeDelta", h3.mean_delta, "{:.3f}")
    N.p("RepHthreePsign", h3.p_sign)
    N.p("RepHthreePflip", h3.p_signflip)
    cv = _t("rep_h3_cv")
    N.set("RepHthreeBase", cv.logloss_base.mean(), "{:.3f}")
    N.set("RepHthreeSkin", cv.logloss_skin.mean(), "{:.3f}")
    N.set("RepHthreePct", 100 * (cv.logloss_skin.mean() / cv.logloss_base.mean() - 1), "{:.1f}")
    se = _t("rep_sensitivity")
    for _, r in se.iterrows():
        k = "RepSens" + {"a": "Binary", "b": "Gradient", "c": "NoExcl", "e": "Loo"}.get(r.analysis[0], "")
        if r.analysis.startswith("d"):
            k = "RepSens" + r.analysis.split()[-1].title()
        if r.analysis.startswith("f: heart rate"):
            k = "RepSensHrFourteen"
        if r.analysis.startswith("f: resting"):
            k = "RepSensRestingHr"
        if np.isfinite(r.est):
            N.set(k, r.est, "{:.2f}")
        if np.isfinite(r.lo):
            N.set(k + "Lo", r.lo, "{:.2f}")
            N.set(k + "Hi", r.hi, "{:.2f}")
        if np.isfinite(r.get("p", np.nan)):
            N.p(k + "P", r.p)
        if np.isfinite(r.get("n_pos", np.nan)):
            N.set(k + "Npos", int(r.n_pos), "{}")
        N.set(k + "K", int(r.k), "{}")
    act = _t("rep_activity")
    for _, r in act.iterrows():
        k = "RepAct" + ("Skin" if r.variable == "tskin" else "Hr") + ("Stand" if r.contrast.startswith("standing") else "Sit")
        N.set(k, r["mean"], "{:.2f}")
        N.set(k + "N", int(r.n), "{}")
        N.set(k + "Npos", int(r.n_pos), "{}")
        N.p(k + "P", r.p)
    dh = _t("rep_descriptive_hr").iloc[0]
    N.set("RepHrSlope", dh.est, "{:.3f}")
    N.set("RepHrSlopeLo", dh.lo, "{:.3f}")
    N.set("RepHrSlopeHi", dh.hi, "{:.3f}")
    N.set("RepHrNpos", int(dh.n_pos), "{}")
    N.set("RepHrK", int(dh.k), "{}")
    xt = _t("repx_tests")
    for _, r in xt.iterrows():
        k = "RepX" + {"skin | environment + near-body": "SkinNb", "air temperature alone": "Air",
                      "air temperature | skin": "AirSkin", "skin | air temperature": "SkinAir",
                      "skin, within day": "Day"}[r.analysis]
        N.set(k, r.est, "{:.2f}")
        N.set(k + "Lo", r.lo, "{:.2f}")
        N.set(k + "Hi", r.hi, "{:.2f}")
        N.p(k + "P", r.p)
        N.set(k + "Npos", int(r.n_pos), "{}")
        N.set(k + "K", int(r.k), "{}")
    bk = _t("repx_book").iloc[0]
    N.set("RepXrSkinNb", bk.r_skin_nb, "{:.2f}")
    N.set("RepXseRatio", bk.se_ratio_day, "{:.2f}")
    N.set("RepHfiveSoundFailed", int(bk.h5_noise10_failed), "{}")
    N.set("RepHfiveLightFailed", int(bk.h5_light2_failed), "{}")
    N.set("RepHfiveSoundSd", 10 * bk.h5_noise10_sd_within, "{:.1f}")
    N.set("RepHfiveSoundPerSd", bk.h5_noise10_sd_within * t[t.term.str.contains("sound")].est.iloc[0], "{:.2f}")
    N.set("RepHthreeSkipped", int(bk.h3_skipped_participants), "{}")
    N.set("RepNoiseN", int(bk.Noise_n), "{}")
    N.set("RepLightN", int(bk.Light_n), "{}")
    N.set("RepExcluded", int(fl.n_participants_all - fl.n_participants), "{}")
    facts.write(N)
    N.write()


# ============================================================================================ figures
def fig1_design() -> None:
    """The three layers of evidence, the laboratory session and the field dataset."""
    fig = plt.figure(figsize=(DOUBLE, 96 * MM))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.62, 1], hspace=0.28, wspace=0.16, width_ratios=[1.25, 1])
    ax = fig.add_subplot(gs[0, :])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 10)
    ax.axis("off")
    boxes = [(1, "1  Registered laboratory experiment", "10 adults, 2 sessions; frozen, blind analysis",
              "What moves wrist temperature, heart rate\nand thermal votes: work, session order,\nlight colour, soundscape?", LAB),
             (35, "2  Discovery within occupants", "same data, exploratory",
              "Does the session with more wrist warming\nhave the larger loss of thermal satisfaction?", LAB),
             (69, "3  Pre-specified field replication", "19 adults, 6 months, 9 562 surveys; plan committed first",
              "Within a person, does a warmer wrist go\nwith preferring cooler, beyond the\nmeasured environment?", FIELD)]
    fl = _t("rep_flow").iloc[0]
    boxes[2] = (69, "3  Pre-specified field replication",
                f"{int(fl.n_participants)} adults, 6 months, " + f"{int(fl.n_votes):,}".replace(",", " ") + " surveys",
                boxes[2][3], FIELD)
    for x, title, sub, q, col in boxes:
        ax.add_patch(patches.FancyBboxPatch((x, 0.6), 30, 8.8, boxstyle="round,pad=0,rounding_size=1.2", fc="white", ec=col,
                                            lw=1.2))
        ax.text(x + 1.4, 8.3, title, fontsize=6.7, fontweight="bold", color=col, va="center")
        ax.text(x + 1.4, 6.9, sub, fontsize=5.8, color=INK2, va="center")
        ax.text(x + 1.4, 3.4, q, fontsize=6.2, color=INK, va="center", linespacing=1.25)
    for x in (31.6, 65.6):
        ax.annotate("", xy=(x + 2.8, 5), xytext=(x, 5), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.0))
    panel(ax, "a", x=-0.035, y=0.9)
    # b: laboratory session
    ax = fig.add_subplot(gs[1, 0])
    ax.set_xlim(-0.5, 41.5)
    ax.set_ylim(-3.2, 2.9)
    ax.axis("off")
    ax.text(-0.5, 2.8, "Laboratory session (26 °C office; two per participant, one per light colour)", fontsize=6.4,
            color=INK, va="top")
    for name, a, b in PHASES:
        col = "#DADADA" if name == "Rest" else "#F2D9A6"
        ax.add_patch(patches.FancyBboxPatch((a, 0.0), b - a, 1.35, boxstyle="round,pad=0,rounding_size=0.3", fc=col,
                                            ec="none"))
        sub = "silent,\nno headphones" if name == "Rest" else "cognitive tasks,\nsoundscape over headphones"
        ax.text((a + b) / 2, 1.02, name, ha="center", va="center", fontsize=6.6, fontweight="bold", color=INK)
        ax.text((a + b) / 2, 0.45, sub, ha="center", va="center", fontsize=5.0, color=INK2, linespacing=1.1)
    for t, x in VOTES_AT:
        ax.plot([x, x], [-0.1, 1.45], color=INK, lw=0.6, ls=(0, (2, 1.5)))
        ax.add_patch(patches.FancyBboxPatch((x - 0.9, 1.55), 1.8, 0.62, boxstyle="round,pad=0,rounding_size=0.25", fc=INK,
                                            ec="none"))
        ax.text(x, 1.86, t, ha="center", va="center", fontsize=5.4, color="white", fontweight="bold")
    ax.text(VOTES_AT[1][1] + 1.3, 1.86, "comfort votes", ha="left", va="center", fontsize=5.6, color=INK2)
    for i, lab in enumerate(["Wristband: skin temperature, heart rate", "Thermal camera: facial temperature (relative)",
                             "Room: air temperature, humidity, CO$_2$, sound level"]):
        y = -0.75 - 0.72 * i
        ax.plot([0, 41], [y, y], color="#B0B0B0", lw=1.3, solid_capstyle="round")
        ax.text(0.2, y + 0.1, lab, fontsize=5.5, color=INK2, va="bottom")
    for v in (0, 10, 20, 30, 40):
        ax.text(v, -2.95, f"{v}" + (" min" if v == 40 else ""), ha="center" if v < 40 else "left", va="center",
                fontsize=5.6, color=INK2)
    panel(ax, "b", x=-0.06, y=0.97)
    # c: field dataset, surveys per participant by preference
    ax = fig.add_subplot(gs[1, 1])
    from .replication import eligible, prepared
    parts = eligible(prepared())
    rows = sorted(((u, (g.y == -1).sum(), (g.y == 0).sum(), (g.y == 1).sum()) for u, g in parts.items()),
                  key=lambda r: -(r[1] + r[2] + r[3]))
    for i, (u, w_, n_, c_) in enumerate(rows):
        ax.bar(i, w_, color=SENS[0], width=0.8, ec="white", lw=0.3)
        ax.bar(i, n_, bottom=w_, color="#D9D9D9", width=0.8, ec="white", lw=0.3)
        ax.bar(i, c_, bottom=w_ + n_, color=SENS[4], width=0.8, ec="white", lw=0.3)
    ax.set_xticks([])
    ax.set_xlabel(f"Field participants ({len(rows)}), by number of surveys", fontsize=6.6)
    ax.set_ylabel("Surveys")
    hs = [patches.Patch(color=SENS[4], label="prefer cooler"), patches.Patch(color="#D9D9D9", label="no change"),
          patches.Patch(color=SENS[0], label="prefer warmer")]
    ax.legend(handles=hs, loc="upper right", fontsize=5.6, handlelength=1.0)
    ax.set_title(f"Field dataset (Singapore; air temperature {fl.tenv_p5:.0f}–{fl.tenv_p95:.0f} °C)", fontsize=6.4,
                 color=INK, loc="left")
    _grid(ax, "y")
    panel(ax, "c", x=-0.17, y=1.03)
    save(fig, "fig1_design")


def fig2_registered() -> None:
    """Registered blind estimates: what moved the wearable signals and the thermal votes in the laboratory."""
    reg = _t("registered_results")
    reg = reg[reg.analysis == "primary"]
    blocks = [("Wrist skin temperature (°C)", "skin_temp", "bTask"), ("Heart rate (bpm)", "hr", "bTask"),
              ("Thermal sensation (log-odds)", "thermal_sensation", "bsnd"),
              ("Thermal satisfaction (log-odds)", "thermal_satisfaction", "bsnd")]
    terms = [("work", "Work with sound − rest", WORKC), ("bO", "Second − first session", ORDERC),
             ("bL", "Cool − warm light", LIGHTC), ("bS", "Traffic − babble", SOUNDC)]
    fig, axes = plt.subplots(1, 4, figsize=(DOUBLE, 50 * MM), gridspec_kw=dict(wspace=0.12))
    for j, (title, o, wterm) in enumerate(blocks):
        ax = axes[j]
        for i, (t, lab, col) in enumerate(terms):
            r = reg[(reg.outcome == o) & (reg.term == (wterm if t == "work" else t))]
            y = len(terms) - 1 - i
            if not len(r):
                continue
            r = r.iloc[0]
            cred = r.lo > 0 or r.hi < 0
            ax.plot([r.lo, r.hi], [y, y], color=col, lw=1.8, solid_capstyle="butt")
            ax.scatter([r["median"]], [y], s=30, fc=col if cred else "white", ec=col, lw=1.2, zorder=3)
            ax.text(0.98, y + 0.3, f"{_fmt(r['median'])}", transform=ax.get_yaxis_transform(), ha="right", fontsize=5.4,
                    color=INK2)
        ax.axvline(0, color="#7A7A7A", lw=0.7)
        ax.set_ylim(-0.6, len(terms) - 0.3)
        ax.set_yticks(range(len(terms) - 1, -1, -1), [t[1] for t in terms] if j == 0 else [""] * len(terms))
        ax.set_title(title, fontsize=6.6, color=INK, loc="left")
        m = max(abs(ax.get_xlim()[0]), abs(ax.get_xlim()[1]))
        ax.set_xlim(-m * 1.1, m * 1.1)
        _grid(ax, "x")
        panel(ax, "abcd"[j], x=-0.02 if j else -0.9, y=1.1)
    fig.text(0.5, -0.04, "Posterior median and 95 % credible interval (registered models); filled: interval excludes zero",
             ha="center", fontsize=6.4, color=INK2)
    save(fig, "fig2_registered")


def _boot_band(x, y, xs, n=4000):
    rng = np.random.default_rng(SEED)
    out = np.empty((n, len(xs)))
    for b in range(n):
        i = rng.integers(0, len(x), len(x))
        if np.std(x[i]) == 0:
            out[b] = np.nan
            continue
        k, a = np.polyfit(x[i], y[i], 1)
        out[b] = a + k * xs
    return np.nanquantile(out, 0.025, axis=0), np.nanquantile(out, 0.975, axis=0)


def fig3_discovery() -> None:
    """Laboratory discovery: votes from rest to work and the within-occupant association with wrist warming."""
    v = _t("lab_votes")
    c = _t("lab_contrasts")
    wi = _t("lab_within")
    wv = _t("lab_within_values")
    fig = plt.figure(figsize=(DOUBLE, 66 * MM))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1, 1], wspace=0.55)
    # a: vote distributions (sensation, satisfaction) at T1-T3
    ax = fig.add_subplot(gs[0, 0])
    items = [("thermal_sensation", "Thermal sensation", SENS, ("cold", "hot")),
             ("thermal_satisfaction", "Thermal satisfaction", EVAL, ("very dissatisfied", "very satisfied"))]
    for i, (it, lab, cols, poles) in enumerate(items):
        base = (1 - i) * 5.3
        for j, t in enumerate(("T1", "T2", "T3")):
            y = base + (2 - j) * 1.05
            x = v[v.time == t][it].dropna()
            sh = np.array([(x == l).mean() for l in (1, 2, 3, 4, 5)]) * 100
            left = -(sh[:2].sum() + sh[2] / 2)
            for w, col in zip(sh, cols):
                if w > 0:
                    ax.barh(y, w, left=left, height=0.86, color=col, ec="white", lw=0.6)
                left += w
            ax.text(-103, y, {"T1": "rest", "T2": "work 1", "T3": "work 2"}[t], ha="right", va="center", fontsize=5.6,
                    color=INK2)
        r = c[(c.variable == it) & (c.contrast == "work - rest")].iloc[0]
        ax.text(-100, base + 3.7, f"{lab}", fontsize=6.6, fontweight="bold", color=INK, va="bottom")
        ax.text(-100, base + 3.1, f"work − rest {_fmt(r.estimate)} points [{_fmt(r.lo)}, {_fmt(r.hi)}]", fontsize=5.4,
                color=INK2, va="bottom", ha="left")
    ax.axvline(0, color="#7A7A7A", lw=0.7)
    ax.set_xlim(-100, 100)
    ax.set_xticks([-100, -50, 0, 50, 100], ["100", "50", "0", "50", "100"])
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.7, 10.0)
    ax.set_xlabel("Share of votes (%), centred on neutral")
    panel(ax, "a", x=-0.22, y=1.02)
    # b: within-occupant scatter
    ax = fig.add_subplot(gs[0, 1])
    e = wv[(wv.y == "thermal_satisfaction") & (wv.x == "skin")]
    xs = np.linspace(e.dx.min() - 0.1, e.dx.max() + 0.1, 50)
    lo, hi = _boot_band(e.dx.values, e.dy.values, xs)
    k, a = np.polyfit(e.dx, e.dy, 1)
    ax.fill_between(xs, lo, hi, color=LAB, alpha=0.14, lw=0)
    ax.plot(xs, a + k * xs, color=LAB, lw=1.4)
    ax.scatter(e.dx, e.dy, s=26, fc=LAB, ec="white", lw=0.6, zorder=3)
    ax.axhline(0, color="#7A7A7A", lw=0.6, zorder=0)
    ax.axvline(0, color="#7A7A7A", lw=0.6, zorder=0)
    w = wi[(wi.window == 5) & (wi.y == "thermal_satisfaction") & (wi.x == "skin")].iloc[0]
    ax.text(0.0, 1.03, f"r = {_fmt(w.r)}, exact p = {w.p_exact:.3f}; {int(w.n)} occupants\n"
            f"Holm-adjusted over 12 pairings: p = {w.p_holm:.2f}", transform=ax.transAxes, fontsize=5.4, color=INK2,
            va="bottom")
    ax.set_xlabel("Second − first session:\nwrist warming, rest to work (°C)")
    ax.set_ylabel("Second − first session:\nchange in thermal satisfaction (points)")
    _grid(ax, "both")
    panel(ax, "b", x=-0.36, y=1.14)
    # c: within vs between correlations, items on wrist warming
    ax = fig.add_subplot(gs[0, 2])
    its = [("thermal_satisfaction", "Thermal\nsatisfaction"), ("thermal_sensation", "Thermal\nsensation"),
           ("acoustic_satisfaction", "Acoustic\nsatisfaction"), ("acoustic_assessment", "Acoustic\nassessment")]
    for i, (it, lab) in enumerate(its):
        q = wi[(wi.window == 5) & (wi.y == it) & (wi.x == "skin")].iloc[0]
        y = len(its) - 1 - i
        ax.plot([q.r, q.r_between], [y, y], color="#D0D0D0", lw=1.0, zorder=1)
        ax.scatter([q.r], [y], s=30, fc=LAB if q.p_exact < 0.05 else "white", ec=LAB, lw=1.1, zorder=3,
                   label="within occupants" if i == 0 else None)
        ax.scatter([q.r_between], [y], s=24, marker="s", fc="white", ec="#8A8A8A", lw=1.0, zorder=3,
                   label="between occupants" if i == 0 else None)
    ax.axvline(0, color="#7A7A7A", lw=0.7)
    ax.set_xlim(-1, 1)
    ax.set_yticks(range(len(its) - 1, -1, -1), [i[1] for i in its])
    ax.set_ylim(-0.6, len(its) - 0.2)
    ax.set_xlabel("Correlation with wrist warming (r)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), fontsize=5.4, ncol=1, handletextpad=0.2)
    _grid(ax, "x")
    panel(ax, "c", x=-0.5, y=1.14)
    save(fig, "fig3_discovery")


def fig4_replication() -> None:
    """Primary replication: participant slopes with the pooled estimate, and the dose-response within persons."""
    s1, s1b = _t("rep_h1_slopes"), _t("rep_h1b_slopes")
    t = _t("rep_tests").set_index("test")
    cur = _t("rep_curve")
    fig = plt.figure(figsize=(DOUBLE, 92 * MM))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1], wspace=0.3)
    ax = fig.add_subplot(gs[0, 0])
    order = s1.sort_values("b").userid.tolist()
    n = len(order)
    for i, u in enumerate(order):
        y = n - i + 1.5
        if i % 2 == 0:
            ax.axhspan(y - 0.5, y + 0.5, color="#F7F7F7", lw=0, zorder=0)
        for d_, col, off, filled in ((s1, FIELD, 0.17, True), (s1b, "#7FB5DA", -0.17, True)):
            r = d_[d_.userid == u]
            if not len(r) or not np.isfinite(r.se.iloc[0]):
                continue
            r = r.iloc[0]
            ax.plot([r.b - 1.96 * r.se, r.b + 1.96 * r.se], [y + off, y + off], color=col, lw=1.1, solid_capstyle="butt")
            ax.scatter([r.b], [y + off], s=11, fc=col, ec="white", lw=0.3, zorder=3)
    for name, col, y in (("H1", FIELD, 0.6), ("H1b", "#7FB5DA", -0.4)):
        m = t.loc[name]
        ax.plot([m.pred_lo, m.pred_hi], [y, y], color=col, lw=0.8, ls=(0, (2, 1.5)))
        ax.add_patch(patches.Polygon([[m.lo, y], [m.est, y + 0.32], [m.hi, y], [m.est, y - 0.32]], fc=col, ec=INK, lw=0.6,
                                     zorder=4))
        ax.text(1.02, y, f"{_fmt(m.est)} [{_fmt(m.lo)}, {_fmt(m.hi)}]", transform=ax.get_yaxis_transform(), fontsize=5.4,
                color=INK2, va="center")
    ax.axvline(0, color="#7A7A7A", lw=0.7)
    lab_of = {u: f"P{j + 1:02d}" for j, u in enumerate(s1.userid)}
    ax.set_yticks([n + 1.5 - i for i in range(n)] + [0.6, -0.4], [lab_of[u] for u in order] +
                  ["Pooled, skin only", "Pooled, + environment"], fontsize=5.4)
    ax.set_ylim(-1.1, n + 2.3)
    ax.set_xlabel("Log-odds of preferring a cooler environment per °C of wrist skin temperature")
    hs = [plt.Line2D([], [], color=FIELD, marker="o", lw=1.1, ms=3, label="skin temperature only (H1)"),
          plt.Line2D([], [], color="#7FB5DA", marker="o", lw=1.1, ms=3, label="+ air temperature, humidity, clothing,\n"
                     "activity, air movement, time of day (H1b)")]
    ax.legend(handles=hs, loc="lower left", fontsize=5.4, handlelength=1.4, bbox_to_anchor=(0.0, 1.0), ncol=1)
    _grid(ax, "x")
    panel(ax, "a", x=-0.2, y=1.08)
    # b: share preferring cooler / warmer by within-person skin temperature
    ax = fig.add_subplot(gs[0, 1])
    cur = cur[cur.n >= 8].copy()
    pmn = _t("rep_person_means").set_index("userid")
    tot = cur.groupby("userid").apply(lambda g: pd.Series({"cooler": np.average(g.cooler, weights=g.n),
                                                            "warmer": np.average(g.warmer, weights=g.n)}))
    for col_ in ("cooler", "warmer"):                              # relative to the participant's own overall share
        cur[col_] = cur[col_] - cur.userid.map(tot[col_])
    for col_, colr, lab in (("cooler", SENS[4], "prefer cooler"), ("warmer", SENS[0], "prefer warmer")):
        g = cur.groupby("mid")[col_]
        mid = np.array(sorted(cur.mid.unique()))
        mean = g.mean().reindex(mid).values * 100
        k = g.count().reindex(mid).values
        sem = g.std().reindex(mid).values * 100 / np.sqrt(k)
        ok = k >= 8
        h = stats.t.ppf(0.975, np.maximum(k - 1, 1)) * sem
        ax.fill_between(mid[ok], (mean - h)[ok], (mean + h)[ok], color=colr, alpha=0.15, lw=0)
        ax.plot(mid[ok], mean[ok], color=colr, lw=1.5, marker="o", ms=3.2, mec="white", mew=0.5, label=lab)
    ax.axvline(0, color="#7A7A7A", lw=0.6)
    ax.set_xlabel("Wrist skin temperature relative to the\nparticipant's own mean (°C)")
    ax.axhline(0, color="#7A7A7A", lw=0.6)
    ax.set_ylabel("Share of surveys relative to the participant's\nown average (percentage points)")
    ax.legend(loc="upper left", fontsize=5.8)
    ax.text(0.0, 1.02, "mean over participants, 95 % CI (bins with at least 8 participants)", transform=ax.transAxes,
            fontsize=5.4, color=INK2, va="bottom")
    _grid(ax, "both")
    panel(ax, "b", x=-0.24, y=1.08)
    save(fig, "fig4_replication")


def fig5_secondary() -> None:
    """Secondary pre-specified tests: within vs between persons, out-of-sample value, first exposure, non-thermal
    environment."""
    pm = _t("rep_person_means")
    h2 = _t("rep_h2_contextual").iloc[0]
    cv = _t("rep_h3_cv")
    f4 = _t("rep_h4_slopes")
    t = _t("rep_tests")
    sec = _t("rep_secondary").set_index("test")
    fig = plt.figure(figsize=(DOUBLE, 60 * MM))
    gs = fig.add_gridspec(1, 4, wspace=0.75, width_ratios=[1.1, 0.8, 0.8, 1.0])
    # a: H2
    ax = fig.add_subplot(gs[0, 0])
    ax.scatter(pm.tskin, pm.y, s=20, fc="white", ec="#8A8A8A", lw=1.0, marker="s", zorder=3)
    xs = np.linspace(pm.tskin.min() - 0.2, pm.tskin.max() + 0.2, 20)
    xm, ym = pm.tskin.mean(), pm.y.mean()
    ax.plot(xs, ym + h2.b_between * (xs - xm), color="#8A8A8A", lw=1.2, ls=(0, (3, 2)), label="between persons")
    ax.plot(xs, ym + h2.b_within * (xs - xm), color=FIELD, lw=1.5, label="within persons")
    ax.set_xlabel("Participant mean wrist\nskin temperature (°C)")
    ax.set_ylabel("Mean preference\n(−1 warmer … +1 cooler)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.42), fontsize=5.4, handlelength=1.6, ncol=2, columnspacing=0.8)
    ax.text(0.0, 1.03, f"between − within {_fmt(h2.contextual)} [{_fmt(h2.lo)}, {_fmt(h2.hi)}]\nHolm {_pt(sec.loc['H2', 'p_holm'])}",
            transform=ax.transAxes, fontsize=5.3, color=INK2, va="bottom")
    _grid(ax, "both")
    panel(ax, "a", x=-0.42, y=1.16)
    # b: H3
    ax = fig.add_subplot(gs[0, 1])
    d = np.sort(cv.delta.values)
    jit = np.random.default_rng(SEED).uniform(-0.18, 0.18, len(d))
    ax.scatter(jit, d, s=14, fc=FIELD, ec="white", lw=0.4, alpha=0.85, zorder=3)
    ax.plot([-0.3, 0.3], [d.mean(), d.mean()], color=INK, lw=1.5)
    ax.axhline(0, color="#7A7A7A", lw=0.7)
    ax.set_xlim(-0.6, 0.6)
    ax.set_xticks([])
    ax.set_ylabel("Cross-validated log-loss:\nwith − without skin temperature")
    ax.text(0.0, 1.03, f"lower in {int((d < 0).sum())}/{len(d)}\nHolm {_pt(sec.loc['H3', 'p_holm'])}", transform=ax.transAxes,
            fontsize=5.3, color=INK2, va="bottom")
    _grid(ax, "y")
    panel(ax, "b", x=-0.75, y=1.16)
    # c: H4
    ax = fig.add_subplot(gs[0, 2])
    b = np.sort(f4.b.values)
    jit = np.random.default_rng(SEED + 1).uniform(-0.18, 0.18, len(b))
    ax.scatter(jit, b, s=14, fc=ORDERC, ec="white", lw=0.4, alpha=0.9, zorder=3)
    m4 = t[t.test == "H4"].iloc[0]
    ax.plot([0.42, 0.42], [m4.lo, m4.hi], color=INK, lw=1.5, solid_capstyle="butt")
    ax.scatter([0.42], [m4.est], s=22, marker="D", fc="white", ec=INK, lw=1.0, zorder=4)
    ax.axhline(0, color="#7A7A7A", lw=0.7)
    ax.set_xlim(-0.6, 0.7)
    ax.set_xticks([])
    ax.set_ylabel("Heart rate, first week −\nweeks 2–4 (bpm)")
    ax.text(0.0, 1.03, f"pooled {_fmt(m4.est)} [{_fmt(m4.lo)}, {_fmt(m4.hi)}]\nHolm {_pt(sec.loc['H4', 'p_holm'])}",
            transform=ax.transAxes, fontsize=5.3, color=INK2, va="bottom")
    _grid(ax, "y")
    panel(ax, "c", x=-0.75, y=1.16)
    # d: H5
    ax = fig.add_subplot(gs[0, 3])
    ax.axvspan(-EQ_BOUND, EQ_BOUND, color="#EAF3EA", lw=0, zorder=0)
    h5 = t[t.test == "H5"]
    for i, (_, r) in enumerate(h5.iterrows()):
        y = len(h5) - 1 - i
        col = SOUNDC if "sound" in r.term else LIGHTC
        ax.plot([r.lo, r.hi], [y, y], color=col, lw=0.9, solid_capstyle="butt")
        ax.plot([r.lo90, r.hi90], [y, y], color=col, lw=2.4, solid_capstyle="butt")
        ax.scatter([r.est], [y], s=26, fc=col, ec="white", lw=0.5, zorder=3)
    ax.axvline(0, color="#7A7A7A", lw=0.7)
    ax.set_yticks(range(len(h5) - 1, -1, -1), ["Sound level, home\n(per 10 dB)" if "sound" in x else
                                              "Illuminance, work\n(per doubling)" for x in h5.term])
    ax.set_ylim(-0.7, len(h5) - 0.3)
    ax.set_xlabel("Log-odds of preferring cooler (thick: 90 %,\nthin: 95 % CI; band: equivalence bounds)")
    if "H5" in sec.index:
        ax.text(0.0, 1.03, f"equivalence, Holm {_pt(sec.loc['H5', 'p_holm'])}", transform=ax.transAxes, fontsize=5.3,
                color=INK2, va="bottom")
    _grid(ax, "x")
    panel(ax, "d", x=-0.62, y=1.16)
    save(fig, "fig5_secondary")


# ============================================================================================ supplement, tables
def supplement() -> None:
    reg_pairs = [(o, t) for o in ("skin_temp", "hr", "face_temp_bg", "thermal_sensation", "thermal_satisfaction",
                                  "acoustic_satisfaction", "A1")
                 for t in ("bTask", "bsnd", "bO", "bL", "bS")]
    r = _t("registered_results")
    r = r[r.analysis == "primary"]
    reg_pairs = [(o, t) for o, t in reg_pairs if len(r[(r.outcome == o) & (r.term == t)])]
    tests = _t("rep_tests")
    sec = _t("rep_secondary").set_index("test")
    rows = []
    for _, q in tests.iterrows():
        ph = sec.loc[q.test, "p_holm"] if q.test in sec.index else np.nan
        rows.append([q.test, q.term, str(int(q.k)), f"{supp.f(q.est)} [{supp.f(q.lo)}, {supp.f(q.hi)}]", supp.fp(q.p),
                     f"{int(q.n_pos)}/{int(q.k)}", supp.f(q.tau), f"[{supp.f(q.pred_lo)}, {supp.f(q.pred_hi)}]",
                     supp.fp(ph) if np.isfinite(ph) else "--"])
    t_tests = supp.table(rows, "Test & Term & $k$ & Pooled [95\\% CI] & $p$ & Positive & $\\tau$ & 95\\% prediction interval & "
                         "$p_\\mathrm{Holm}$", "llccccccc",
                         "Pre-specified replication: random-effects meta-analysis of the participant estimates (REML, "
                         "Hartung--Knapp). H1, H1b and H5 in log-odds of preferring cooler; H4 in bpm. H5 is an equivalence "
                         "test; its Holm-adjusted $p$ refers to the two one-sided tests.", "tab:reptests", "\\scriptsize")
    se = _t("rep_sensitivity")
    rows = [[q.analysis, str(int(q.k)), supp.f(q.est) if np.isfinite(q.est) else "--",
             f"[{supp.f(q.lo)}, {supp.f(q.hi)}]" if np.isfinite(q.lo) else "--",
             supp.fp(q.p) if np.isfinite(q.get("p", np.nan)) else "--",
             f"{int(q.n_pos)}/{int(q.k)}" if np.isfinite(q.get("n_pos", np.nan)) else "--"] for _, q in se.iterrows()]
    t_sens = supp.table(rows, "Analysis & $k$ & Pooled & 95\\% CI (or range) & $p$ & Positive", "lccccc",
                        "Pre-specified sensitivity analyses of the replication (plan section 5).", "tab:repsens")
    s1, s1b = _t("rep_h1_slopes"), _t("rep_h1b_slopes").set_index("userid")
    rows = []
    for i, (_, q) in enumerate(s1.iterrows()):
        b = s1b.loc[q.userid] if q.userid in s1b.index else None
        rows.append([f"P{i + 1:02d}", str(int(q.n)), str(int(q.categories)), f"{supp.f(q.b)} ({supp.f(q.se)})",
                     f"{supp.f(b.b)} ({supp.f(b.se)})" if b is not None else "--"])
    t_part = supp.table(rows, "Participant & Surveys & Categories used & H1 slope (SE) & H1b slope (SE)", "lcccc",
                        "Replication: participant-level proportional-odds slopes of thermal preference on wrist skin "
                        "temperature (log-odds per \\textdegree C), alone (H1) and with the environmental and self-report "
                        "covariates (H1b). A missing SE means the model's information matrix could not be inverted; that "
                        "participant is not pooled.", "tab:repparts")
    supp.write(PAPER / "generated" / "supp_tables.tex",
               supp.registered(reg_pairs, "tab:registered",
                               "Registered blind estimates (primary models). Physiology in model units (\\textdegree C, "
                               "bpm), ratings in log-odds of a higher category, response time in percent. Registered wording: "
                               "credible when the 95\\% credible interval excludes zero, probable when the probability of "
                               "direction (pd) is at least 0.90."),
               supp.within("tab:within", "Laboratory discovery: second minus first session of the rest-to-work change "
                           "(9 occupants; facial temperature 8). Pearson $r$ with the exact permutation $p$, Holm-adjusted "
                           "over the 12 item--signal pairings; order-adjusted slope with 95\\% CI; slope and $p$ with a "
                           "lighting covariate; Spearman's $\\rho$; between occupants: participant means, $r$ and exact $p$."),
               t_tests, t_part, t_sens)


def copy_tables() -> None:
    gen = PAPER / "generated"
    gen.mkdir(parents=True, exist_ok=True)
    for f in sorted(TAB.glob("rep_*.tsv")) + sorted(TAB.glob("lab_*.tsv")):
        shutil.copy(f, gen / f.name)
    shutil.copy(PAPER.parents[1] / "code" / "results_final" / "REPLICATION_PLAN.md", PAPER / "REPLICATION_PLAN.md")


def run() -> None:
    style()
    numbers()
    copy_tables()
    supplement()
    fig1_design()
    fig2_registered()
    fig3_discovery()
    fig4_replication()
    fig5_secondary()
