"""Analysis tables built from the published SYNAPSE dataset: sessions, trials, ratings and a minute-level table.

Coding: lighting L = +1/2 cool, -1/2 warm; soundscape S = +1/2 traffic, -1/2 babble; session order O = +1/2 second
session; round R = +1/2 round 2. Cleaning rules follow the dataset README (superseded runs removed, implausible response
times flagged by ``rt_flag``, response-strategy blocks marked) and the earlier analysis of this dataset (inter-beat
interval and EEG epoch criteria).
"""
from __future__ import annotations

import gzip
import json
import re
from functools import lru_cache

import numpy as np
import pandas as pd

from . import eeg
from .common import BIDS, CACHE, EARLY, STRATEGY_BLOCKS, SUBS, TASKS, tsv

PHASES = ("baseline", "T1", "round1", "T2", "round2", "T3")


@lru_cache(maxsize=None)
def timeline() -> pd.DataFrame:
    return tsv("derivatives/session_timeline/timeline.tsv")


@lru_cache(maxsize=None)
def room() -> pd.DataFrame:
    return tsv("environment/room_monitor_1min.tsv")


def units() -> pd.Series:
    """Test group of every participant (participants.tsv). Participants tested together shared the room, the session
    times and the lighting sequence, so the group is the unit to which the lighting sequence was allocated."""
    return tsv("participants.tsv").set_index("participant_id").group


@lru_cache(maxsize=None)
def sessions() -> pd.DataFrame:
    s = pd.concat([tsv(f"{p}/{p}_sessions.tsv").assign(participant_id=p) for p in SUBS], ignore_index=True)
    s["L"] = np.where(s.light == "cool", 0.5, -0.5)
    s["O"] = np.where(s.session_order == 2, 0.5, -0.5)
    s["start_unix"] = [pd.Timestamp(x).timestamp() for x in s.session_start]
    s["end_unix"] = [pd.Timestamp(x).timestamp() for x in s.session_end]
    first = s[s.session_order == 1].set_index("participant_id").light
    s["sequence"] = s.participant_id.map(lambda p: f"{first[p]}_first")
    r = room()
    s["illuminance_median"] = [r[(r.time_unix >= a) & (r.time_unix <= b)].illuminance.median()
                               for a, b in zip(s.start_unix, s.end_unix)]
    return s


def _codes() -> dict[tuple[str, str], pd.Series]:
    return {(x.participant_id, x.session_id): x for _, x in sessions().iterrows()}


# ------------------------------------------------------------------------------------------------- trials
@lru_cache(maxsize=None)
def trials() -> pd.DataFrame:
    """One row per trial of the six analysed task variants, superseded runs removed.

    ``y`` is the log response time minus the mean of its task cell (n-back level x target, flanker condition, Stroop),
    so that contrasts between sessions or rounds are not affected by differences in trial composition."""
    rows = []
    for f in sorted(BIDS.glob("sub-*/ses-*/beh/*_beh.tsv")):
        task = re.search(r"task-([a-z]+)_", f.name)[1]
        if task not in TASKS:
            continue
        d = tsv(f)
        d = d[d.superseded_run.astype(str).str.lower() != "true"].copy()
        d["participant_id"], d["session_id"], d["task"] = f.parts[-4], f.parts[-3], task
        d["pos"] = np.arange(len(d))                               # trial position within the block
        rows.append(d)
    t = pd.concat(rows, ignore_index=True)
    sc = _codes()
    t["L"] = [sc[k].L for k in zip(t.participant_id, t.session_id)]
    t["O"] = [sc[k].O for k in zip(t.participant_id, t.session_id)]
    t["light"] = [sc[k].light for k in zip(t.participant_id, t.session_id)]
    t["session_order"] = [sc[k].session_order for k in zip(t.participant_id, t.session_id)]
    t["S"] = np.where(t.soundscape == "traffic", 0.5, -0.5)
    t["R"] = np.where(t["round"] == 2, 0.5, -0.5)
    is_nb, is_fl = t.task.str.startswith("nback"), t.task.str.startswith("flanker")
    tgt = np.where(t.is_target.astype(str).str.lower() == "true", "T", "N")
    t["cell"] = t.task + ":" + np.select(
        [is_nb, is_fl], ["L" + t.level.fillna(0).astype(int).astype(str) + pd.Series(tgt, index=t.index),
                         t.condition.astype(str)], "all")
    t["rt_ok"] = t.rt_flag == "ok"
    t["strategy"] = [k in STRATEGY_BLOCKS for k in zip(t.participant_id, t.session_id, t.task)]
    t["early"] = [k in EARLY for k in zip(t.participant_id, t.session_id)]
    t["log_rt"] = np.log(t.rt_ms.where(t.rt_ms > 0) / 1000)
    use = t.rt_ok & ~t.strategy & (t.correct == 1)
    t["use_rt"] = use
    cm = t[use].groupby("cell").log_rt.mean()
    t["y"] = t.log_rt - t.cell.map(cm)
    t["log_pos"] = np.log1p(t.pos)
    t["log_pos"] -= t.groupby("task").log_pos.transform("mean")
    return t


# ------------------------------------------------------------------------------------------------ ratings
@lru_cache(maxsize=None)
def ratings() -> pd.DataFrame:
    """Long table: one row per participant, session, questionnaire (T1-T3) and item code.

    ``work`` = 1 after a task round with a soundscape (T2, T3), 0 at rest (T1, after the baseline without sound)."""
    sc = _codes()
    rows = []
    for q, tp in (("T1_ieq", "T1"), ("T2_task_affect_ieq", "T2"), ("T3_task_affect_ieq", "T3")):
        for ses in "AB":
            d = tsv(f"phenotype/{q}_session{ses}.tsv")
            for _, x in d.iterrows():
                c = sc[(x.participant_id, x.session_id)]
                snd = None if tp == "T1" else c[f"soundscape_round{1 if tp == 'T2' else 2}"]
                for col in d.columns:
                    if col.endswith("_code") and pd.notna(x[col]):
                        rows.append(dict(participant_id=x.participant_id, session_id=x.session_id, time=tp,
                                         item=col[:-5], value=float(x[col]), submitted_unix=pd.Timestamp(x.submitted_time).timestamp(),
                                         link_quality=x.get("link_quality"), light=c.light, L=c.L, O=c.O,
                                         session_order=c.session_order, soundscape=snd or "none",
                                         work=0.0 if snd is None else 1.0,
                                         S=0.0 if snd is None else (0.5 if snd == "traffic" else -0.5),
                                         R={"T1": 0.0, "T2": -0.5, "T3": 0.5}[tp]))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ physiology
def clean_ibi(ibi: pd.DataFrame) -> pd.DataFrame:
    """Inter-beat intervals within 0.33-1.5 s and within 20 % of the median of the 11 surrounding intervals."""
    v = ibi.ibi_s.where(ibi.ibi_s.between(0.33, 1.5))
    med = v.rolling(11, center=True, min_periods=3).median()
    return ibi[v.notna() & ((v - med).abs() <= 0.2 * med)]


def _skin(p: str, ses: str) -> pd.DataFrame | None:
    f = BIDS / f"{p}/{ses}/beh/{p}_{ses}_task-cogbattery_recording-skintemp_physio.tsv.gz"
    if not f.exists():
        return None
    j = json.loads(f.with_name(f.name.replace(".tsv.gz", ".json")).read_text())
    with gzip.open(f, "rt") as h:
        v = np.loadtxt(h)
    return pd.DataFrame({"time_unix": j["SYNAPSE_StartTimeUnix"] + np.arange(len(v)) / j["SamplingFrequency"], "v": v})


def minutes() -> pd.DataFrame:
    """One row per 60-s window of every session (session clock): phase, task block, condition codes, heart rate,
    wrist skin temperature, facial temperature (T_median of valid snapshots; relative, so used within sessions only),
    frontal EEG theta and alpha power, room air temperature, and the number and mean cell-centred log response time
    of the trials submitted in the window."""
    f = CACHE / "minutes.parquet"
    if f.exists():
        return pd.read_parquet(f)
    tl, rm, ep = timeline(), room(), eeg.epoch_features()
    for b in ("theta", "alpha"):
        ep[b] = np.nanmean(np.where(ep[["ok_AF7", "ok_AF8"]].values, ep[[f"{b}_AF7", f"{b}_AF8"]].values, np.nan), axis=1)
    t = trials()
    t = t[t.use_rt]
    rows = []
    for _, x in sessions().iterrows():
        p, ses = x.participant_id, x.session_id
        w = tl[(tl.participant_id == p) & (tl.session_id == ses)]
        fi = BIDS / f"derivatives/wristband_vendor_metrics/{p}/{ses}/{p}_{ses}_task-cogbattery_desc-ibi_timeseries.tsv"
        ibi = clean_ibi(tsv(fi)) if fi.exists() else None
        sk = _skin(p, ses)
        ff = next((BIDS / f"derivatives/facial_temperature/{p}/{ses}").glob("*desc-facetemp_timeseries.tsv"), None)
        ft = tsv(ff) if ff is not None else None
        if ft is not None:
            ft = ft[ft.valid.astype(str).str.lower() == "true"]
        ee = ep[(ep.participant_id == p) & (ep.session_id == ses)]
        tt = t[(t.participant_id == p) & (t.session_id == ses)]
        for a in np.arange(x.start_unix, x.end_unix - 30, 60.0):
            b, mid = a + 60, a + 30
            ph = w[(w.onset_unix <= mid) & (w.offset_unix > mid) & w.phase.isin(PHASES)]
            blk = w[(w.onset_unix <= mid) & (w.offset_unix > mid) & (w.phase == "block")]
            phase = ph.phase.iloc[0] if len(ph) else "other"
            rnd = 1 if phase == "round1" else 2 if phase == "round2" else 0
            snd = x[f"soundscape_round{rnd}"] if rnd else "none"
            rec = dict(participant_id=p, session_id=ses, minute=int((a - x.start_unix) // 60), t_mid=mid, phase=phase,
                       block=blk.task.iloc[0] if len(blk) else "", light=x.light, L=x.L, O=x.O,
                       session_order=x.session_order, soundscape=snd, work=float(rnd > 0),
                       S=0.0 if not rnd else (0.5 if snd == "traffic" else -0.5),
                       R={0: 0.0, 1: -0.5, 2: 0.5}[rnd])
            if ibi is not None:
                v = ibi[(ibi.time_unix >= a) & (ibi.time_unix < b)].ibi_s
                rec["hr"] = float((60 / v).mean()) if len(v) >= 20 else np.nan
            if sk is not None:
                v = sk[(sk.time_unix >= a) & (sk.time_unix < b)].v
                rec["skin_temp"] = float(v.mean()) if len(v) else np.nan
            if ft is not None:
                v = ft[(ft.time_unix >= a) & (ft.time_unix < b)].T_median
                rec["face_temp"] = float(v.mean()) if len(v) >= 2 else np.nan
            v = ee[(ee.time_unix >= a) & (ee.time_unix < b)]
            for k in ("theta", "alpha"):
                rec[k] = float(np.nanmean(v[k])) if np.isfinite(v[k]).sum() >= 5 else np.nan
            v = rm[(rm.time_unix >= a) & (rm.time_unix < b)]
            rec["air_temp"] = float(v.air_temperature.mean()) if len(v) else np.nan
            v = tt[(tt.submitted_unix >= a) & (tt.submitted_unix < b)]
            rec["n_trials"] = len(v)
            rec["y_rt"] = float(v.y.mean()) if len(v) >= 3 else np.nan
            rows.append(rec)
    out = pd.DataFrame(rows)
    CACHE.mkdir(parents=True, exist_ok=True)
    out.to_parquet(f)
    return out


PHYSIO = ["hr", "skin_temp", "face_temp", "theta", "alpha"]


def phase_means() -> pd.DataFrame:
    """Mean of each physiological signal per participant, session and phase (baseline = rest; round1/2 = work)."""
    m = minutes()
    m = m[m.phase.isin(["baseline", "round1", "round2"])]
    keys = ["participant_id", "session_id", "phase", "light", "L", "O", "session_order", "soundscape", "work", "S", "R"]
    return m.groupby(keys)[PHYSIO + ["air_temp"]].mean().reset_index()
