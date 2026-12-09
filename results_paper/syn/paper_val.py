"""Numbers, tables and figures of the pre-specified validation (study 3) and of the exploratory field analyses that
motivated it; called by ``paper.run``. Three field datasets share one colour code: field test 1 (Singapore, D) blue,
dataset B (Berkeley) bluish green, dataset E (ENTH, Singapore) reddish purple; the laboratory stays vermillion."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from matplotlib import patches
from matplotlib import pyplot as plt

from . import supp
from .common import CACHE, DOUBLE, INK, INK2, MM, NUM, PAPER, TAB, panel, save
from .field_explore import PRECISE_HALF_WIDTH

DS = {"D": ("Field test 1", "Singapore, 6 months", "#3D3D3D"),
      "B": ("Dataset B", "Bay Area, Dec–Jun", "#009E73"),
      "E": ("Dataset E", "Singapore campus, 4 weeks", "#CC79A7")}
GRID = "#EDEDED"
EQ = 0.01


def _t(name: str) -> pd.DataFrame:
    """Analysis table; validation tables (val_*) are read from the first unblinded run kept in the audit repository, so
    that the reported values are those of the single confirmatory run (re-runs differ only by Monte Carlo error)."""
    first = CACHE / "prespec" / f"{name}.tsv"
    if name.startswith("val_") and first.exists():
        return pd.read_csv(first, sep="\t")
    return pd.read_csv(TAB / f"{name}.tsv", sep="\t")


def _tests() -> pd.DataFrame:
    """Validation tests of B and E together with the same-estimator analyses of field test 1."""
    return pd.concat([_t("fx_same_tests"), _t("val_tests")], ignore_index=True)


def _cv() -> pd.DataFrame:
    return pd.concat([_t("fx_same_cv"), _t("val_cv")], ignore_index=True)


def _get(t: pd.DataFrame, ds: str, analysis: str) -> pd.Series:
    r = t[(t.dataset == ds) & (t.analysis == analysis)]
    if len(r) != 1:
        raise KeyError(f"{ds}: {analysis}")
    return r.iloc[0]


# ============================================================================================ numbers
def numbers() -> None:
    N = NUM
    fl = _t("fx_flow")
    for i, r in fl.iterrows():
        N.set(f"FlowS{'ABCDEFGHIJKLMNOP'[i]}", int(r.surveys), "{}")
    fx = _t("fx_one_stage")
    N.set("FxOneStage", fx.est.iloc[0], "{:.2f}")
    N.set("FxOneStageLo", fx.lo.iloc[0], "{:.2f}")
    N.set("FxOneStageHi", fx.hi.iloc[0], "{:.2f}")
    N.set("FxOneStageNb", fx.est.iloc[1], "{:.2f}")
    N.set("FxOneStageNbLo", fx.lo.iloc[1], "{:.2f}")
    N.set("FxOneStageNbHi", fx.hi.iloc[1], "{:.2f}")
    dc = _t("fx_decompose").set_index("component")
    for k, c in (("Amb", "ambient (near-body and air)"), ("Spec", "skin-specific remainder")):
        r = dc.loc[c]
        N.set(f"FxDec{k}", r.est, "{:.2f}")
        N.set(f"FxDec{k}Lo", r.lo, "{:.2f}")
        N.set(f"FxDec{k}Hi", r.hi, "{:.2f}")
        N.set(f"FxDec{k}Npos", int(r.n_pos), "{}")
        N.set(f"FxDec{k}K", int(r.k), "{}")
    N.set("FxDecRtwo", dc.r2_median.iloc[0], "{:.2f}")
    N.set("FxDecRtwoLo", dc.r2_lo.iloc[0], "{:.2f}")
    N.set("FxDecRtwoHi", dc.r2_hi.iloc[0], "{:.2f}")
    sv = _t("fx_sensor_summary").set_index("model")
    for k, m in (("Self", "self-report and time"), ("Air", "+ air temperature and humidity"),
                 ("Nb", "+ near-body temperature"), ("Skin", "+ wrist skin temperature"), ("Both", "+ near-body and skin"),
                 ("Hr", "+ near-body, skin and heart rate")):
        N.set(f"FxCv{k}", sv.loc[m, "logloss"], "{:.3f}")
        N.set(f"FxCv{k}Acc", 100 * sv.loc[m, "accuracy"], "{:.1f}")
    for k, m in (("NbGain", "+ near-body temperature"), ("SkinGain", "+ wrist skin temperature"),
                 ("SkinOverNb", "skin added to near-body"), ("NbForSkin", "near-body instead of skin"),
                 ("HrGain", "heart rate added")):
        r = sv.loc[m]
        N.set(f"FxCv{k}", r.delta_vs_air, "{:.4f}")
        N.set(f"FxCv{k}Lo", r.delta_lo, "{:.4f}")
        N.set(f"FxCv{k}Hi", r.delta_hi, "{:.4f}")
        N.set(f"FxCv{k}Nbetter", int(r.n_better), "{}")
        N.set(f"FxCv{k}K", int(r.k), "{}")
        N.p(f"FxCv{k}P", r.p_flip)
    # ---- validation
    info = _t("val_info").set_index("dataset")
    for ds in ("B", "E"):
        r = info.loc[ds]
        p = f"Val{ds}"
        for k, c, f in (("Nraw", "n_raw", "{:.0f}"), ("Nretained", "n_retained", "{:.0f}"), ("N", "n", "{:.0f}"),
                        ("K", "k", "{:.0f}"), ("Kall", "n_all", "{:.0f}"), ("VotesMin", "votes_min", "{:.0f}"),
                        ("VotesMax", "votes_max", "{:.0f}"), ("SkinSd", "skin_sd_within", "{:.2f}"),
                        ("NbSd", "nb_sd_within", "{:.2f}"), ("RSkinNb", "r_skin_nb", "{:.2f}"),
                        ("NbLo", "tnb_lo", "{:.1f}"), ("NbHi", "tnb_hi", "{:.1f}"), ("Rtwo", "r2_median", "{:.2f}"),
                        ("PtwoN", "p2_n", "{:.0f}"), ("PtwoK", "p2_k", "{:.0f}"),
                        ("WarmerFive", "s1_participants_warmer5", "{:.0f}")):
            N.set(p + k, r[c], f)
        N.set(p + "ShareCooler", 100 * r.share_cooler, "{:.0f}")
        N.set(p + "ShareWarmer", 100 * r.share_warmer, "{:.0f}")
        for c in [c for c in info.columns if c.startswith("miss_")]:
            if np.isfinite(r[c]):
                N.set(p + "Miss" + c[5:].replace("_", "").title().replace("Rh", "Rh"), 100 * r[c], "{:.0f}")
        for m in ("nb", "skin", "nb+skin", "covariates"):
            N.set(p + "Ll" + {"nb": "Nb", "skin": "Skin", "nb+skin": "Both", "covariates": "Cov"}[m], r[f"ll_{m}"], "{:.3f}")
    N.set("ValETroomLo", info.loc["E", "troom_lo"], "{:.1f}")
    N.set("ValETroomHi", info.loc["E", "troom_hi"], "{:.1f}")
    N.set("ValEPtwoNnbOnly", info.loc["E", "p2_n_nb_only"], "{:.0f}")
    t = _tests()
    names = {"P1 skin": "Pone", "P2 ambient component": "PtwoAmb", "P2 skin-specific component": "PtwoSpec",
             "P2 difference ambient - skin-specific": "PtwoDiff", "sens e: P2 difference without covariates": "SensE",
             "skin | ambient + covariates (per degC)": "SkinAmb", "P2 difference, ambient = near-body only": "PtwoNbOnly",
             "S1 prefer warmer on skin": "Sone", "S3 P1 ankle": "SthreeAnkle",
             "S3 P2 ankle ambient component": "SthreeAmb", "S3 P2 ankle skin-specific component": "SthreeSpec",
             "S3 P2 ankle difference": "SthreeDiff", "S4 sensation on skin": "Sfour",
             "S4 sensation on skin | near-body": "SfourNb", "sens a: two-stage P1": "SensA",
             "sens b: P1 15-min means": "SensB", "sens c: P1 incl. outdoor votes": "SensC",
             "sens d: P1 binary cooler": "SensD", "sens f: P1 priors x2": "SensF",
             "sens f: P2 difference priors x2": "SensFtwo"}
    for _, r in t.iterrows():
        k = {"D": "Fx", "B": "ValB", "E": "ValE"}[r.dataset] + names[r.analysis]
        N.set(k, r.est, "{:.2f}")
        N.set(k + "Lo", r.lo, "{:.2f}")
        N.set(k + "Hi", r.hi, "{:.2f}")
        if "pd" in r and np.isfinite(r.get("pd", np.nan)):
            N.set(k + "Pd", 100 * r.pd, "{:.1f}")
        if r.analysis in ("P1 skin", "sens a: two-stage P1", "S3 P1 ankle", "S1 prefer warmer on skin"):
            N.set(k + "Or", np.exp(r.est), "{:.2f}")
            N.set(k + "OrLo", np.exp(r.lo), "{:.2f}")
            N.set(k + "OrHi", np.exp(r.hi), "{:.2f}")
        if np.isfinite(r.get("tau", np.nan)):
            N.set(k + "Tau", r.tau, "{:.2f}")
        if np.isfinite(r.get("k", np.nan)):
            N.set(k + "K", int(r.k), "{}")
        if np.isfinite(r.get("n", np.nan)):
            N.set(k + "Nvotes", int(r.n), "{}")
        if np.isfinite(r.get("n_pos", np.nan)):
            N.set(k + "Npos", int(r.n_pos), "{}")
        if np.isfinite(r.get("p", np.nan)):
            N.p(k + "P", r.p)
    cv = _cv()
    names = {"P3 skin minus near-body": "Pthree", "S2 near-body+skin minus near-body": "Stwo",
             "near-body minus covariates only": "NbGain", "skin minus covariates only": "SkinGain",
             "room+near-body minus room": "RoomNb", "room+skin minus room": "RoomSkin",
             "room+near-body+skin minus room+near-body": "RoomNbSkin", "sens g: P3 per-participant models": "SensG"}
    for _, r in cv.iterrows():
        k = {"D": "FxPool", "B": "ValB", "E": "ValE"}[r.dataset] + "Cv" + names[r.analysis]
        N.set(k, r.est, "{:.4f}")
        N.set(k + "Lo", r.lo90, "{:.4f}")
        N.set(k + "Hi", r.hi90, "{:.4f}")
        N.set(k + "Nbetter", int(r.n_better), "{}")
        N.set(k + "K", int(r.k), "{}")
        N.set(k + "Eq", "yes" if r.equivalent else "no")
    N.set("ValEqMargin", EQ, "{:.2f}")
    pdg = _t("dx_per_degree")
    for ds in ("D", "B", "E"):
        for k_, an in (("Amb", "ambient per degC"), ("Spec", "skin-specific per degC"),
                       ("Ratio", "ratio skin-specific / ambient"), ("Diff", "difference ambient - skin-specific per degC")):
            r = pdg[(pdg.dataset == ds) & (pdg.analysis == an)].iloc[0]
            N.set(f"Deg{ds}{k_}", r.est, "{:.2f}")
            N.set(f"Deg{ds}{k_}Lo", r.lo, "{:.3f}" if abs(r.lo) < 0.005 else "{:.2f}")   # keep the sign near zero
            N.set(f"Deg{ds}{k_}Hi", r.hi, "{:.3f}" if abs(r.hi) < 0.005 else "{:.2f}")
    nul = _t("dx_null")
    for ds in ("D", "B", "E"):
        for k_, mdl in (("Obs", "observed"), ("S", "S: wrist skin temperature only"),
                        ("N", "N: measured air at the person only"), ("A", "A: true air, measured with noise by both sensors")):
            r = nul[(nul.dataset == ds) & (nul.model == mdl)].iloc[0]
            N.set(f"Null{ds}{k_}", r["diff"], "{:.2f}")
            if k_ != "Obs":
                N.set(f"Null{ds}{k_}Lo", r.diff_lo, "{:.2f}")
                N.set(f"Null{ds}{k_}Hi", r.diff_hi, "{:.2f}")
    from .decomp_null import N_SIM
    N.set("NullNsim", N_SIM, "{}")
    reg = _t("registered_results")
    r6 = reg[(reg.analysis == "S6") & (reg.outcome == "thermal_satisfaction") & (reg.term == "bsnd")].iloc[0]
    N.set("RegSixThermSatWork", r6["median"], "{:.2f}")
    N.set("RegSixThermSatWorkLo", r6.lo, "{:.2f}")
    N.set("RegSixThermSatWorkHi", r6.hi, "{:.2f}")
    lc = _t("fx_learning").set_index(["dataset", "n"])
    for ds in ("D", "B"):
        for n, nm in ((50, "Fifty"), (100, "Hundred"), (200, "TwoHundred")):
            r = lc.loc[(ds, n)]
            N.set(f"Learn{ds}{nm}Se", r.se_median, "{:.2f}")
            N.set(f"Learn{ds}{nm}Precise", 100 * r.share_precise, "{:.0f}")
            N.set(f"Learn{ds}{nm}Failed", 100 * r.share_failed, "{:.0f}")
        N.set(f"Learn{ds}K", int(lc.loc[(ds, 200)].k), "{}")
        N.set(f"Learn{ds}PerWeek", lc.loc[(ds, 200)].votes_per_week, "{:.0f}")
        N.set(f"Learn{ds}HundredWeeks", 100 / lc.loc[(ds, 200)].votes_per_week, "{:.1f}")
    N.set("LearnPreciseHalfWidth", PRECISE_HALF_WIDTH, "{:.1f}")
    # commissioning illustration: votes needed at a fixed rate of three a working day (five working days a week)
    rate = 3
    N.set("LearnRateIllus", rate, "{}")
    N.set("LearnRateIllusWeek", 5 * rate, "{}")
    for n, nm in ((50, "Fifty"), (100, "Hundred"), (200, "TwoHundred")):
        days = math.ceil(n / rate)
        N.set(f"Learn{nm}Days", days, "{}")
        N.set(f"Learn{nm}WorkWeeks", days / 5, "{:.1f}")
    tp = _t("fx_timeparse").iloc[0]
    N.set("RepNfile", int(tp.n_file), "{}")
    N.set("RepNbadTime", int(tp.n_bad_time), "{}")
    N.set("RepNbadTimePeople", int(tp.n_bad_time_people), "{}")
    N.set("RepNbadTimeKept", int(tp.n_bad_time_kept), "{}")
    N.set("RepIsoNvotes", int(tp.iso_n_votes), "{}")
    N.set("RepIsoHone", tp.iso_h1_est, "{:.2f}")
    N.set("RepIsoHoneLo", tp.iso_h1_lo, "{:.2f}")
    N.set("RepIsoHoneHi", tp.iso_h1_hi, "{:.2f}")
    # a difference of d nats per vote: the better model gives the observed votes exp(d) times the probability (geometric mean)
    N.set("ValEqMarginPct", 100 * (math.exp(float(EQ)) - 1), "{:.0f}")
    mo = _t("dx_moments").set_index("dataset")
    for ds in ("D", "B", "E"):
        N.set(f"Null{ds}SdSkin", mo.loc[ds, "sd_skin"], "{:.2f}")
        N.set(f"Null{ds}SdNb", mo.loc[ds, "sd_nb"], "{:.2f}")
        N.set(f"Null{ds}LamNb", mo.loc[ds, "lam_nb"], "{:.2f}")
        N.set(f"Null{ds}LamSkin", mo.loc[ds, "lam_skin"], "{:.2f}")
    lx = _t("labx_rest_tail").set_index("measure")
    for k_, c in (("Whole", "whole"), ("Tail", "tail"), ("Slope", "rest_slope")):
        r = lx.loc[c]
        N.set("LabX" + k_, r.est, "{:.2f}")
        N.set("LabX" + k_ + "Lo", r.lo, "{:.2f}")
        N.set("LabX" + k_ + "Hi", r.hi, "{:.2f}")
        N.set("LabX" + k_ + "Npos", int(r.n_pos), "{}")
        N.set("LabX" + k_ + "N", int(r.n), "{}")
    from .replication import meta
    rows = [_get(t, d, "P1 skin") for d in ("D", "B", "E")]
    mm = meta([r.est for r in rows], [(r.hi - r.lo) / 3.92 for r in rows])
    for k_, v_ in (("", mm["est"]), ("Lo", mm["lo"]), ("Hi", mm["hi"]), ("Tau", mm["tau"])):
        N.set("PoneAll" + k_, v_, "{:.2f}")
    N.set("PoneAllOr", np.exp(mm["est"]), "{:.2f}")
    N.set("PoneAllOrLo", np.exp(mm["lo"]), "{:.2f}")
    N.set("PoneAllOrHi", np.exp(mm["hi"]), "{:.2f}")
    vt = _t("val_tests")
    rt = vt[vt.retuned.astype(str) == "True"]
    N.set("ValRetunedN", len(rt), "{}")
    N.set("ValRetuned", "; ".join(f"{r.dataset}: {r.analysis}" for _, r in rt.iterrows()).replace("_", " "))
    cvw = _cv()
    N.set("ValCvWidthMin", float((cvw.hi90 - cvw.lo90)[cvw.analysis == "P3 skin minus near-body"].min()), "{:.3f}")
    N.set("ValCvWidthMax", float((cvw.hi90 - cvw.lo90)[cvw.analysis == "P3 skin minus near-body"].max()), "{:.3f}")
    # Monte Carlo reproducibility: this run against the audited first unblinded run of the frozen code
    first = pd.read_csv(CACHE / "prespec" / "val_tests.tsv", sep="\t")
    now = pd.read_csv(TAB / "val_tests.tsv", sep="\t")
    mg = first.merge(now, on=["dataset", "analysis"], suffixes=("_a", "_b"))
    mg = mg[mg.rhat_a.notna()]                                          # Bayesian rows only
    N.set("ValMcMax", float(np.nanmax(np.abs(mg[["est_a", "lo_a", "hi_a"]].to_numpy() -
                                             mg[["est_b", "lo_b", "hi_b"]].to_numpy()))), "{:.2f}")
    N.set("ValMcSame", "yes" if (((mg.lo_a > 0) | (mg.hi_a < 0)) == ((mg.lo_b > 0) | (mg.hi_b < 0))).all() else "no")
    # odds ratio per within-person SD of wrist skin temperature (P1 slope x mean within-person SD)
    fl = _t("rep_flow").iloc[0]
    sd = {"D": fl.tskin_sd_within, "B": info.loc["B", "skin_sd_within"], "E": info.loc["E", "skin_sd_within"]}
    orsd = {d: float(np.exp(_get(t, d, "P1 skin").est * sd[d])) for d in sd}
    N.set("OrSdMin", min(orsd.values()), "{:.1f}")
    N.set("OrSdMax", max(orsd.values()), "{:.1f}")


# ============================================================================================ tables
def tables() -> None:
    """Table 1: the four data sources (transposed: one column per source)."""
    gen = PAPER / "generated"
    info = _t("val_info").set_index("dataset")
    fl = _t("rep_flow").iloc[0]
    nv = lambda x: f"{int(x):,}".replace(",", "\\,")                                    # noqa: E731
    act = _t("fx_activity_shares").set_index("dataset")
    cols = ["Laboratory (L)", "Singapore cohort (S)", "Bay Area cohort (B)", "Campus cohort (E)"]
    rows = [
        ("Role in the design", ["mechanism; source of the hypothesis", "confirmation", "generalisation (climate, cool side, sensor position)",
                                "generalisation (cohort, room sensor)"]),
        ("Data and source", ["this study \\citep{Dataset2026,DD2026}", "Tartarini et al. \\citep{Tartarini2022,TartariniData2022}",
                             "Liu et al. \\citep{Liu2019,LiuData2020}", "Quintana et al. \\citep{Quintana2021,QuintanaData2021}"]),
        ("Setting and period", ["office-like laboratory, Lyngby (DK), June 2025", "daily life, Singapore, Apr--Nov 2020",
                                "daily life, San Francisco Bay Area, Dec 2016--Jun 2017",
                                "university campus, Singapore, Mar--Apr 2021"]),
        ("Thermal environment", ["air held at 26 \\textdegree C", "tropical", "temperate (winter to summer)", "tropical"]),
        ("Participants analysed / enrolled", ["10 / 10", f"{int(fl.n_participants)} / 20",
                                              f"{int(info.loc['B', 'k'])} / 14", f"{int(info.loc['E', 'k'])} / 17"]),
        ("Follow-up per person", ["two sessions on one day", "about 180 days", "2--4 weeks", "4 weeks"]),
        ("Votes analysed", ["60 per item", nv(fl.n_votes), nv(info.loc["B", "n"]), nv(info.loc["E", "n"])]),
        ("Thermal vote", ["sensation, satisfaction (5 points); preference (3 levels)",
                          "preference (warmer, no change, cooler)",
                          "preference; sensation ($-3$ to $+3$)", "preference (warmer, no change, cooler)"]),
        ("Wrist skin temperature", ["ActiGraph LEAP v2, every 12 s", "iButton DS1925 on the inner side of the band, every 180 s",
                                    "iButton DS1923 taped to the skin, every 60 s; also ankle", "iButton at wrist level"]),
        ("Near-body temperature", ["--", "iButton on the band, above the watch display", "iButton on a badge on the lower trouser leg",
                                   "iButton at wrist level"]),
        ("Air temperature at the person", ["room monitor", "loggers at home and at work (bag logger without humidity, not analysed)", "--",
                                           "fixed room sensors in part of the spaces"]),
        ("Activity at the analysed votes", ["seated (rest and computer work)",
                                            f"sitting or resting {100 * act.loc['S', 'sit_rest']:.0f}~\\%, standing "
                                            f"{100 * act.loc['S', 'stand']:.0f}~\\% (exercise excluded)",
                                            f"no self-report; wrist acceleration at {100 * (1 - info.loc['B', 'miss_act']):.0f}~\\% "
                                            "of the votes (not used)",
                                            f"sitting or resting {100 * act.loc['E', 'sit_rest']:.0f}~\\%, standing "
                                            f"{100 * act.loc['E', 'stand']:.0f}~\\% (exercise excluded)"]),
        ("Air movement", ["not measured (0.1 m\\,s$^{-1}$ assumed for the PMV); preference rated", "perceived or not (vote); covariate",
                          "not recorded indoors", "perceived or not (vote); covariate"]),
        ("Access and licence", ["Zenodo, CC BY 4.0", "GitHub, no licence stated", "Dryad, CC0", "Zenodo, CC BY 4.0"]),
        ("Status of our analysis", ["registered, blind", "pre-specified (plan 1: H1--H5)", "pre-specified (plan 2: P1--P3)",
                                    "pre-specified (plan 2: P1--P3)"])]
    body = "\n".join(" & ".join([f"\\textbf{{{r}}}"] + v) + " \\\\" for r, v in rows)
    (gen / "table_datasets.tex").write_text(
        "% Generated by syn/paper_val.py\n\\scriptsize\\setlength{\\tabcolsep}{4pt}\\renewcommand{\\arraystretch}{1.15}\n"
        "\\begin{tabular}{>{\\raggedright}p{2.6cm}>{\\raggedright}p{3.1cm}>{\\raggedright}p{3.1cm}>{\\raggedright}p{3.1cm}"
        ">{\\raggedright\\arraybackslash}p{3.1cm}}\n\\toprule\n & " + " & ".join(f"\\textbf{{{c}}}" for c in cols) + " \\\\\n\\midrule\n" + body +
        "\n\\bottomrule\n\\end{tabular}\n")


def supplement() -> list[str]:
    """Supplementary tables of the field analyses (flow, sensor ladder, validation results, cross-validation) and the two
    field plans typeset from their Markdown sources (words unchanged)."""
    f, fp = supp.f, supp.fp
    out = []
    fl = _t("fx_flow")
    rows = [[supp._esc(r.step).replace("\\textless{}", "$<$"), f"{int(r.surveys):,}".replace(",", "\\,"),
             str(int(r.participants))] for _, r in fl.iterrows()]
    out.append(supp.table(rows, "Step (cumulative) & Surveys & Participants", "lrr",
                          "Singapore cohort (S): surveys and participants after each pre-specified exclusion step \\citep{Tartarini2022,TartariniData2022}. The first two rows differ by \\nRepNbadTime{} time stamps the frozen code could not read (article Section~\\ref{M-sec:deviations}); reading them gives \\nRepIsoNvotes{} votes and the same H1 slope (\\nRepIsoHone). The source study's near-body rule also drops surveys without a wearable reading (shown separately); it attributes near-body readings above the skin to a loosely worn watch, contact with another body part or direct sun \\citep{Tartarini2022}.",
                          "tab:flow"))
    sv = _t("fx_sensor_summary")
    rows = []
    for _, r in sv.iterrows():
        rows.append([supp._esc(r.model), f(r.logloss, 3) if np.isfinite(r.logloss) else "--",
                     f(100 * r.accuracy, 1) if np.isfinite(r.accuracy) else "--",
                     f"{f(r.delta_vs_air, 4)} [{f(r.delta_lo, 4)}, {f(r.delta_hi, 4)}]" if r.model != "+ air temperature and humidity" else "reference",
                     f"{int(r.n_better)}/{int(r.k)}" if r.model != "+ air temperature and humidity" else "--",
                     fp(r.p_flip) if np.isfinite(r.p_flip) else "--"])
    out.append(supp.table(rows, "Model or comparison & Log-loss & Accuracy (\\%) & $\\Delta$ log-loss [95\\% CI] & Better & $p$",
                          "lccccc",
                          "Singapore cohort (S), exploratory: out-of-sample value of each sensor (per-participant proportional-odds models, five time-blocked folds; mean over participants). Rows 3--6 add to row 2 the sensor(s) named and are compared with row 2; the last three rows compare two models (negative: the first is better). $p$: exact sign-flip test. The P3 margin (0.01) is the near-body gain of row 3.",
                          "tab:sensors", "\\scriptsize"))
    t = _tests()
    lab = {"D": "S", "B": "B", "E": "E"}
    rows = []
    for _, r in t.iterrows():
        extra = (f"{r.pd * 100:.1f}" if np.isfinite(r.get("pd", np.nan)) and r.get("pd", 0) <= 1 else
                 (fp(r.p) if np.isfinite(r.get("p", np.nan)) else "--"))
        rows.append([lab[r.dataset], supp._esc(r.analysis), f"{f(r.est)} [{f(r.lo)}, {f(r.hi)}]", extra,
                     f(r.tau) if np.isfinite(r.get("tau", np.nan)) else "--",
                     f"{int(r.n)}" if np.isfinite(r.get("n", np.nan)) else "--", f"{int(r.k)}"])
    out.append(supp.table(rows, "Data & Analysis & Estimate [95\\% interval] & pd (\\%) or $p$ & $\\tau$ & Votes & Persons",
                          "llccccc",
                          "Bay Area (B) and campus (E) cohorts \\citep{LiuData2020,QuintanaData2021}, and the same estimators in S (exploratory). Hierarchical cumulative-logit models: posterior median, 95\\% credible interval, probability of direction (pd), between-person SD ($\\tau$). Log-odds of preferring cooler per \\textdegree C (components: per within-person SD); S4: sensation units per \\textdegree C (linear mixed model, 95\\% CI, $p$); sensitivity a: two-stage meta-analysis (95\\% CI, $p$).",
                          "tab:valtests", "\\scriptsize"))
    cv = _cv()
    rows = [[lab[r.dataset], supp._esc(r.analysis), f"{f(r.est, 4)}", f"[{f(r.lo90, 4)}, {f(r.hi90, 4)}]",
             f"{int(r.n_better)}/{int(r.k)}", "yes" if r.equivalent else "no"] for _, r in cv.iterrows()]
    out.append(supp.table(rows, "Data & Comparison & Mean $\\Delta$ & 90\\% CI & Better & Within $\\pm$0.01",
                          "llcccc",
                          "Out-of-sample comparisons (pooled models with person-specific intercepts, five folds blocked in time "
                          "within each person): mean difference in log-loss (nats per vote) over participants with the 90\\% "
                          "participant-bootstrap interval; negative values favour the first model. Room-sensor comparisons "
                          "in E use the surveys with a room value.", "tab:valcv", "\\scriptsize"))
    dx = _t("dx_null")
    lab = {"D": "S", "B": "B", "E": "E"}
    relabel = {"S: ": "W: ", "N: ": "M: ", "A: ": "A: "}                 # models W, M, A as in the article
    dx["model"] = [next((relabel[k] + m_[len(k):] for k in relabel if m_.startswith(k)), m_) for m_ in dx.model]
    rows = [[lab[r.dataset], supp._esc(r.model), f(r.amb), f(r.spec), f(r["diff"]),
             f"[{f(r.diff_lo)}, {f(r.diff_hi)}]" if np.isfinite(r.diff_lo) else "--"] for _, r in dx.iterrows()]
    out.append(supp.table(rows, "Data & Votes generated from & Ambient & Skin-specific & Difference & Middle 95\\% of replicates",
                          "llcccc",
                          "Exploratory (post hoc): the per-SD comparison of P2 under three generating models, with the observed "
                          "predictors kept and only the votes simulated (300 replicates each; person-specific slopes from the "
                          "best-fitting version of each model; per-participant models pooled by random-effects meta-analysis). "
                          "Slopes in log-odds of preferring cooler per within-person SD.",
                          "tab:null", "\\scriptsize"))
    pdg = _t("dx_per_degree")
    rows = [[lab[r.dataset], supp._esc(r.analysis), f"{f(r.est)} [{f(r.lo)}, {f(r.hi)}]"] for _, r in pdg.iterrows()]
    out.append(supp.table(rows, "Data & Quantity & Posterior median [95\\% CrI]", "llc",
                          "Exploratory (post hoc): ambient and skin-specific components of wrist skin temperature per degree "
                          "Celsius (hierarchical cumulative-logit model with the covariates; ambient = near-body and logged air "
                          "temperature in S, near-body temperature in B and E).", "tab:perdeg", "\\scriptsize"))
    return out


def plans() -> None:
    gen = PAPER / "generated"
    code = PAPER.parents[1] / "code" / "results_paper"
    (gen / "plan_fieldtest1.tex").write_text(supp.markdown_plan((code / "REPLICATION_PLAN.md").read_text()))
    (gen / "plan_validation.tex").write_text(supp.markdown_plan((code / "VALIDATION_PLAN.md").read_text()))
    dev = (CACHE / "prespec" / "DEVIATIONS_BLIND.md").read_text()
    dev = "\n".join(line for line in dev.splitlines() if not line.startswith("# "))     # the heading is in the supplement
    (gen / "deviations_blind.tex").write_text(supp.markdown_plan(dev.replace("1. ", "- ", 1).replace("\n2. ", "\n- ")
                                                                   .replace("\n3. ", "\n- ").replace("\n4. ", "\n- ")))


def run() -> None:
    numbers()
    tables()
    plans()
