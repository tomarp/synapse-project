"""Design facts quoted in both results papers (sample, schedule, allocation, exposure), written to a paper's numbers."""
from __future__ import annotations

from math import comb

import numpy as np
import pandas as pd

from . import data
from .common import tsv


def write(N) -> None:
    s = data.sessions()
    ss = tsv("background_questionnaire/sample_summary.tsv").set_index("statistic").value
    N.set("NForms", int(ss["background_forms_received"]), "{}")
    N.set("NFemale", int(ss["female"]), "{}")
    N.set("NMale", int(ss["male"]), "{}")
    N.set("AgeMean", float(ss["age_mean_years"]), "{:.1f}")
    N.set("AgeSd", float(ss["age_sd_years"]), "{:.1f}")
    N.set("AgeMin", int(ss["age_min_years"]), "{}")
    N.set("AgeMax", int(ss["age_max_years"]), "{}")
    dur = (s.end_unix - s.start_unix) / 60
    N.set("SessionMedianMin", dur.median(), "{:.0f}")
    g = s.pivot_table(index="participant_id", columns="session_order", values=["start_unix", "end_unix"])
    br = (g["start_unix"][2] - g["end_unix"][1]) / 60
    N.set("BreakMedian", br.median(), "{:.0f}")
    N.set("BreakMin", br.min(), "{:.0f}")
    N.set("BreakMax", br.max(), "{:.0f}")
    gap = (g["start_unix"][2] - g["start_unix"][1]) / 60
    N.set("GapMedian", gap.median(), "{:.0f}")
    tl = data.timeline()
    N.set("RoundMedianMin", (tl[tl.phase.isin(["round1", "round2"])].duration_s / 60).median(), "{:.0f}")
    N.set("RestMedianMin", (tl[tl.phase == "baseline"].duration_s / 60).median(), "{:.0f}")
    u = data.units()
    N.set("NUnits", u.nunique(), "{}")
    N.set("NPairs", int((u.value_counts() == 2).sum()), "{}")
    N.set("NSingles", int((u.value_counts() == 1).sum()), "{}")
    seq = s.drop_duplicates("participant_id").set_index("participant_id").sequence
    us = seq.groupby(u.reindex(seq.index).values).first()
    N.set("NCoolFirst", int((seq == "cool_first").sum()), "{}")
    N.set("NWarmFirst", int((seq == "warm_first").sum()), "{}")
    N.set("PFloorUnit", 2 / comb(u.nunique(), int((us == "warm_first").sum())), "{:.2f}")
    cct = s.assign(k=pd.to_numeric(s.cct_logged_K, errors="coerce")).groupby("light").k
    for light, w in (("cool", "Cool"), ("warm", "Warm")):
        N.set(f"Cct{w}LogMin", int(cct.min()[light]), "{}")
        N.set(f"Cct{w}LogMax", int(cct.max()[light]), "{}")
    ill = s.groupby("light").illuminance_median.median()
    N.set("IllumCool", ill["cool"], "{:.0f}")
    N.set("IllumWarm", ill["warm"], "{:.0f}")
    start = sorted(pd.Timestamp(x).strftime("%H:%M") for x in s[s.session_order == 1].session_start)
    N.set("StartFirst", start[0])
    N.set("StartLast", start[-1])
    r1 = s.pivot_table(index="participant_id", columns="session_order", values="soundscape_round1", aggfunc="first")
    N.set("NSoundReversed", int((r1[1] != r1[2]).sum()), "{}")
    r = data.ratings()
    N.set("NIeqForms", int(r[r.item == "thermal_satisfaction"].shape[0]), "{}")
    N.set("NAffForms", int(r[r.item == "task_difficulty"].shape[0]), "{}")
    m = data.minutes()
    cov = m[m.phase.isin(["baseline", "round1", "round2"])]
    for c, k in (("hr", "Hr"), ("skin_temp", "Skin"), ("face_temp", "Face")):
        N.set(f"Cov{k}", 100 * cov[c].notna().mean(), "{:.0f}")
        N.set(f"Ses{k}", int(cov.groupby(["participant_id", "session_id"])[c].apply(lambda x: x.notna().any()).sum()), "{}")
