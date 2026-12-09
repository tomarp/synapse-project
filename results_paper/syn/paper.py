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

from . import data, facts, instruments, paper_val, supp
from .common import DOUBLE, FIG, INK, INK2, MM, NUM, PAPER, SEED, TAB, panel, save, style
from .replication import EQ_BOUND, meta

LAB, FIELD = "#e87ba4", "#1baf7a"                                   # as syn/figs.py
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
        N.set(k + "Nneg", int(r.n - r.n_pos), "{}")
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
    paper_val.numbers()
    instruments.numbers(N)
    facts.write(N)
    N.write()


# ============================================================================================ figures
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
                         "Singapore cohort (S): random-effects meta-analysis of the participant estimates (REML, "
                         "Hartung--Knapp \\citep{Viechtbauer2005,Hartung2001}). H1, H1b and H5 in log-odds of preferring cooler; H4 in bpm. H5 is an equivalence "
                         "test; its Holm-adjusted $p$ refers to the two one-sided tests.", "tab:reptests", "\\scriptsize")
    se = _t("rep_sensitivity")
    rows = [[q.analysis, str(int(q.k)), supp.f(q.est) if np.isfinite(q.est) else "--",
             f"[{supp.f(q.lo)}, {supp.f(q.hi)}]" if np.isfinite(q.lo) else "--",
             supp.fp(q.p) if np.isfinite(q.get("p", np.nan)) else "--",
             f"{int(q.n_pos)}/{int(q.k)}" if np.isfinite(q.get("n_pos", np.nan)) else "--"] for _, q in se.iterrows()]
    t_sens = supp.table(rows, "Analysis & $k$ & Pooled & 95\\% CI (or range) & $p$ & Positive", "lccccc",
                        "Singapore cohort (S): pre-specified sensitivity analyses (plan section 5).", "tab:repsens")
    s1, s1b = _t("rep_h1_slopes"), _t("rep_h1b_slopes").set_index("userid")
    rows = []
    for i, (_, q) in enumerate(s1.iterrows()):
        b = s1b.loc[q.userid] if q.userid in s1b.index else None
        rows.append([f"P{i + 1:02d}", str(int(q.n)), str(int(q.categories)), f"{supp.f(q.b)} ({supp.f(q.se)})",
                     f"{supp.f(b.b)} ({supp.f(b.se)})" if b is not None else "--"])
    t_part = supp.table(rows, "Participant & Surveys & Categories used & H1 slope (SE) & H1b slope (SE)", "lcccc",
                        "Singapore cohort (S): participant-level proportional-odds slopes of thermal preference on wrist skin "
                        "temperature (log-odds per \\textdegree C), alone (H1) and with the environmental and self-report "
                        "covariates (H1b). A missing SE means the model's information matrix could not be inverted; that "
                        "participant is not pooled.", "tab:repparts")
    pv = paper_val.supplement()                     # flow, sensors, valtests, valcv, null, perdeg
    gen = PAPER / "generated"
    supp.write(gen / "supp_S.tex", pv[0], t_tests, t_part, t_sens, pv[1])
    supp.write(gen / "supp_BE.tex", pv[2], pv[3])
    supp.write(gen / "supp_posthoc.tex", pv[4], pv[5])
    supp.write(gen / "supp_lab.tex",
               supp.registered(reg_pairs, "tab:registered",
                               "Registered blind estimates (primary models). Physiology in model units (\\textdegree C, "
                               "bpm), ratings in log-odds of a higher category, response time in percent. Registered wording: "
                               "credible when the 95\\% credible interval excludes zero, probable when the probability of "
                               "direction (pd) is at least 0.90."),
               supp.within("tab:within", "Laboratory experiment (L), exploratory: second minus first session of the rest-to-work change (9 occupants; facial temperature 8). Pearson $r$ with exact permutation $p$ (Holm over the 12 pairings); order-adjusted slope (95\\% CI); slope and $p$ with a lighting covariate; Spearman's $\\rho$; between occupants: $r$ and exact $p$ of the participant means. Preference: $-1$ cooler, $+1$ warmer (negative $r$: more wrist warming, stronger wish for cooler)."),
               )


def copy_tables() -> None:
    gen = PAPER / "generated"
    gen.mkdir(parents=True, exist_ok=True)
    for f in sorted(TAB.glob("rep_*.tsv")) + sorted(TAB.glob("lab_*.tsv")) + sorted(TAB.glob("fx_*.tsv")) + \
            sorted(TAB.glob("dx_*.tsv")) + sorted(TAB.glob("coh_*.tsv")):
        shutil.copy(f, gen / f.name)
    first = TAB.parent / "prespec"                       # validation: the single confirmatory (first) unblinded run
    for f in sorted(first.glob("val_*.tsv")) if first.exists() else sorted(TAB.glob("val_*.tsv")):
        shutil.copy(f, gen / f.name)
    for plan in ("REPLICATION_PLAN.md", "VALIDATION_PLAN.md"):
        shutil.copy(PAPER.parents[1] / "code" / "results_paper" / plan, PAPER / plan)


def run() -> None:
    from . import figs
    style()
    numbers()
    copy_tables()
    supplement()
    instruments.table()                                                  # supplementary instrument table
    paper_val.tables()
    paper_val.plans()
    figs.run()
    figs.figS1_secondary()                                               # Supplementary Fig. S1
