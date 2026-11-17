"""Laboratory study (SYNAPSE): the vote-level table and the participant-level analyses of the results paper.

1. ``votes``: each questionnaire (T1 after rest, T2 and T3 after the task rounds) with the physiology of the preceding
   minutes, the room and the arrival questionnaire.
2. ``room``, ``profile``, ``contrasts``: conditions, vote distributions and participant-level contrasts (exact sign-flip
   tests over participants and over the six co-tested groups).
3. ``within_change``: the discovery analysis. Second-minus-first-session difference of the rest-to-work change (a double
   difference) of each item against that of each signal, with exact permutation tests.
4. ``crossover``: session order and lighting separated on the allocation units.
5. ``timecourse``: minute-resolved physiology by session.
"""
from __future__ import annotations

import itertools as _it

import numpy as np
import pandas as pd

from . import data
from .common import TAB, signflip_ci, signflip_p, tsv

WINDOW = 5
PHASE_BEFORE = {"T1": "baseline", "T2": "round1", "T3": "round2"}
PRED = ["skin", "face", "hr"]
ITEMS = ["thermal_sensation", "thermal_satisfaction", "thermal_preference", "air_movement_preference",
         "acoustic_assessment", "acoustic_satisfaction", "light_assessment", "light_satisfaction",
         "air_quality_assessment", "air_quality_satisfaction"]
PHYS = ["skin", "face", "hr"]
SELF = ["cognitive_load", "emotional_arousal", "relaxation_alertness", "task_engagement", "task_focus", "task_difficulty",
        "emotional_valence", "emotional_stability"]


def t0() -> pd.DataFrame:
    d = pd.concat([tsv(f"phenotype/T0_pre_session_session{s}.tsv") for s in "AB"], ignore_index=True)
    keep = {"clothing_clo_est": "clo", "ieq_temperature_code": "t0_temperature", "ieq_overall_comfort_code": "t0_comfort",
            "mental_alert_focused_now_code": "t0_alert", "mental_energy_code": "t0_energy", "sleep_duration_h": "t0_sleep_h",
            "sleep_quality_code": "t0_sleep_quality", "caffeine_last_intake_code": "t0_caffeine"}
    return d[["participant_id", "session_id", *keep]].rename(columns=keep)


def votes(window: int = WINDOW) -> pd.DataFrame:
    """One row per questionnaire with the items, the physiology of the preceding ``window`` minutes, the room and T0."""
    r = data.ratings()
    w = r.pivot_table(index=["participant_id", "session_id", "time", "session_order", "light", "soundscape", "work"],
                      columns="item", values="value").reset_index()
    m = data.minutes()
    room = data.room()
    rows = []
    for _, x in w.iterrows():
        q = m[(m.participant_id == x.participant_id) & (m.session_id == x.session_id)]
        ph = q[q.phase == PHASE_BEFORE[x.time]].sort_values("t_mid")
        win = ph.tail(window)
        if len(win):
            t1, t0_ = win.t_mid.max() + 30, win.t_mid.min() - 30
            rr = room[(room.time_unix >= t0_) & (room.time_unix <= t1)]
        else:
            rr = room.iloc[0:0]
        rows.append(dict(hr=win.hr.mean(), skin=win.skin_temp.mean(), face=win.face_temp.mean(),
                         ta=rr.air_temperature.mean(), rh=rr.relative_humidity.mean(), co2=rr.co2.mean(),
                         spl=rr.sound_level.mean(), lux=rr.illuminance.mean()))
    v = pd.concat([w.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    v = v.merge(t0(), on=["participant_id", "session_id"], how="left")
    v["ses"] = v.participant_id + "/" + v.session_id
    return v


def group_p(v: pd.Series) -> float:
    """Exact sign-flip p over the means of the co-tested groups."""
    g = v.groupby(data.units().reindex(v.index).values).mean()
    return float(signflip_p(g.values))


def contrast(v: pd.Series, name: str, **kw) -> dict:
    v = v.dropna()
    lo, hi = signflip_ci(v.values)
    est = float(v.mean())
    return dict(contrast=name, estimate=est, lo=lo, hi=hi, p=float(signflip_p(v.values)), p_group=group_p(v), n=len(v),
                consistent=int((np.sign(v) == np.sign(est)).sum()) if est else 0, **kw)


def room() -> pd.DataFrame:
    m = data.minutes()
    r = data.room().set_index("time_unix")
    rows = []
    for ph, sel in (("rest", m.phase == "baseline"), ("work", m.phase.isin(["round1", "round2"]))):
        t = m[sel].t_mid.values
        rr = r.reindex(np.round(t / 60) * 60, method="nearest", tolerance=90).dropna(how="all")
        for c in ("air_temperature", "relative_humidity", "co2", "sound_level", "illuminance"):
            rows.append(dict(phase=ph, variable=c, mean=rr[c].mean(), sd=rr[c].std(), min=rr[c].min(), max=rr[c].max()))
    return pd.DataFrame(rows)


def profile(v: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for it in ITEMS:
        for t, g in v.groupby("time"):
            x = g[it].dropna()
            for lev in sorted(v[it].dropna().unique()):
                rows.append(dict(item=it, time=t, level=lev, share=float((x == lev).mean()), n=len(x), mean=float(x.mean())))
    return pd.DataFrame(rows)


def contrasts(v: pd.DataFrame) -> pd.DataFrame:
    rows = []
    v = v.copy()
    rest_face = v[v.time == "T1"].set_index("ses").face
    v["face"] = v.face - v.ses.map(rest_face)              # facial temperature is relative: change from the session's rest
    for var in ITEMS + PHYS:
        w = v.pivot_table(index=["participant_id", "session_id"], columns="time", values=var)
        if not {"T1", "T2", "T3"} <= set(w.columns):
            continue
        d = (w[["T2", "T3"]].mean(axis=1) - w["T1"]).groupby("participant_id").mean()
        rows.append(contrast(d, "work - rest", variable=var))
        work = v[v.time != "T1"]
        lw = work.pivot_table(index="participant_id", columns="light", values=var)
        rows.append(contrast(lw["cool"] - lw["warm"], "cool - warm", variable=var))
        sw = work.pivot_table(index="participant_id", columns="soundscape", values=var)
        if {"traffic", "people"} <= set(sw.columns):
            rows.append(contrast(sw["traffic"] - sw["people"], "traffic - babble", variable=var))
    return pd.DataFrame(rows)


def _perm_all(n: int) -> np.ndarray:
    return np.array(list(_it.permutations(range(n))), dtype=np.int8)


def within_change(windows=(2, 5, 10)) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Second-minus-first-session difference of the rest-to-work change (a double difference), per participant: removes
    stable differences between people; the intercept of the regression on the double difference of a signal absorbs the
    mean session-order effect, and a lighting covariate (+1 if the second session was under cool light) the lighting.
    Pearson r with an exact permutation p over all n! pairings, the order-adjusted slope (scale points per unit), the
    slope with the lighting covariate and its t-test p, Spearman's rho, and the leave-one-participant-out range of the
    slope. Also the between-person association: participant means of the change (n participants), exact permutation."""
    from scipy import stats
    import statsmodels.formula.api as smf
    s = data.sessions()
    L2 = s[s.session_order == 2].set_index("participant_id").light
    ys = ("thermal_satisfaction", "acoustic_satisfaction", "thermal_sensation", "acoustic_assessment",
          "thermal_preference")
    rows, vals = [], []
    perms = {}
    for w in windows:
        v = votes(w)
        v = v.merge(s[["participant_id", "session_id"]], on=["participant_id", "session_id"])
        wide = v.pivot_table(index=["participant_id", "session_order"], columns="time", values=list(ys) + ["skin", "face", "hr"])
        ch = pd.DataFrame({c: wide[c][["T2", "T3"]].mean(axis=1) - wide[c]["T1"] for c in list(ys) + ["skin", "face", "hr"]})
        for y in ys:
            for x in ("skin", "face", "hr"):
                d = ch[[x, y]].unstack("session_order").dropna()
                dx = (d[x][2] - d[x][1]).values
                dy = (d[y][2] - d[y][1]).values
                n = len(dx)
                if n not in perms:
                    perms[n] = _perm_all(n)
                P = perms[n]
                r = float(np.corrcoef(dx, dy)[0, 1])
                xs = dx[P]
                xc = xs - xs.mean(axis=1, keepdims=True)
                yc = dy - dy.mean()
                rn = (xc @ yc) / (np.sqrt((xc ** 2).sum(axis=1)) * np.sqrt((yc ** 2).sum()))
                p_exact = float((np.abs(rn) >= abs(r) - 1e-12).mean())
                lab = np.where(L2.reindex(d.index).values == "cool", 1.0, -1.0)
                f = smf.ols("dy ~ dx", pd.DataFrame(dict(dy=dy, dx=dx))).fit()
                g = smf.ols("dy ~ dx + L", pd.DataFrame(dict(dy=dy, dx=dx, L=lab))).fit()
                loo = [np.polyfit(np.delete(dx, i), np.delete(dy, i), 1)[0] for i in range(n)]
                # between-person: participant means of the change
                mx, my = ch[x].groupby("participant_id").mean(), ch[y].groupby("participant_id").mean()
                e = pd.concat([mx, my], axis=1).dropna()
                rb = float(np.corrcoef(e.iloc[:, 0], e.iloc[:, 1])[0, 1])
                nb = len(e)
                if nb not in perms:
                    perms[nb] = _perm_all(nb)
                Pb = perms[nb]
                xb = e.iloc[:, 0].values[Pb]
                xbc = xb - xb.mean(axis=1, keepdims=True)
                ybc = e.iloc[:, 1].values - e.iloc[:, 1].values.mean()
                rbn = (xbc @ ybc) / (np.sqrt((xbc ** 2).sum(axis=1)) * np.sqrt((ybc ** 2).sum()))
                rows.append(dict(window=w, y=y, x=x, n=n, r=r, p_exact=p_exact, slope=float(f.params.dx),
                                 slope_lo=float(f.conf_int().loc["dx", 0]), slope_hi=float(f.conf_int().loc["dx", 1]),
                                 p_t=float(f.pvalues.dx), intercept=float(f.params.Intercept),
                                 slope_light=float(g.params.dx), p_light=float(g.pvalues.dx),
                                 rho=float(stats.spearmanr(dx, dy)[0]), loo_min=float(min(loo)), loo_max=float(max(loo)),
                                 r_between=rb, p_between=float((np.abs(rbn) >= abs(rb) - 1e-12).mean()), n_between=nb))
                if w == 5:
                    for pid, a, b in zip(d.index, dx, dy):
                        vals.append(dict(participant_id=pid, y=y, x=x, dx=a, dy=b))
    out = pd.DataFrame(rows)
    m = out[out.window == 5].copy()
    single = m[m.y.isin(["thermal_satisfaction", "acoustic_satisfaction", "thermal_sensation", "acoustic_assessment"])]
    order = single.p_exact.sort_values().index
    adj, run = {}, 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(order) - k) * single.p_exact[i]))
        adj[i] = run
    out.loc[list(adj), "p_holm"] = pd.Series(adj)
    return out, pd.DataFrame(vals)


def crossover(v: pd.DataFrame) -> pd.DataFrame:
    """Sequence-group crossover estimates of the session order and the lighting, which are aliased within a participant
    (each participant's second-minus-first difference d_i = order + light if the second session was under cool light,
    order - light otherwise). Participants are averaged within their co-tested group (the allocation unit); with u_c units
    that started under cool light and u_w that started under warm light, order = (mean_w + mean_c) / 2 and
    light (cool - warm) = (mean_w - mean_c) / 2, with a pooled two-sample t interval on the unit means (u_c + u_w - 2 df)
    and, for the lighting, the exact re-randomisation p over all allocations of the sequences to the units. ``sd`` is the
    pooled within-sequence SD of the participant differences, used to standardise both estimates."""
    import itertools
    from scipy import stats
    s = data.sessions()
    u = data.units()
    seq = s.drop_duplicates("participant_id").set_index("participant_id").sequence
    v = v.copy()
    rf = v[v.time == "T1"].set_index("ses").face
    v["face"] = v.face - v.ses.map(rf)
    work = v[v.time != "T1"]
    m = data.minutes()
    rest = m[m.phase == "baseline"]
    rows = []
    targets = [(var, "work", work.pivot_table(index="participant_id", columns="session_order", values=var))
               for var in SELF + list(PHYS)]
    targets += [(k, "rest", rest.pivot_table(index="participant_id", columns="session_order", values=col))
                for k, col in (("hr", "hr"), ("skin", "skin_temp"))]
    for var, phase, p in targets:
        d = (p[2] - p[1]).dropna()
        g = pd.DataFrame(dict(d=d, seq=seq.reindex(d.index), unit=u.reindex(d.index)))
        gm = g.groupby("unit").agg(d=("d", "mean"), seq=("seq", "first"))
        cf, wf = gm[gm.seq == "cool_first"].d, gm[gm.seq == "warm_first"].d
        if len(cf) < 2 or len(wf) < 2:
            continue
        order, light = (wf.mean() + cf.mean()) / 2, (wf.mean() - cf.mean()) / 2
        df = len(cf) + len(wf) - 2
        sp = np.sqrt(((len(cf) - 1) * cf.var(ddof=1) + (len(wf) - 1) * wf.var(ddof=1)) / df)
        se = sp / 2 * np.sqrt(1 / len(cf) + 1 / len(wf))
        if not se > 0:                                     # identical unit means (coarse ratings): no t interval
            se = np.nan
        tq = stats.t.ppf(0.975, df)
        units = list(gm.index)
        null = []
        for comb in itertools.combinations(units, len(wf)):
            a_ = gm.d[list(comb)].mean()
            b_ = gm.d[[x for x in units if x not in comb]].mean()
            null.append((a_ - b_) / 2)
        null = np.abs(null)
        gp = g.assign(c=g.seq.map({"cool_first": 0, "warm_first": 1}))
        sd = float(np.sqrt(gp.groupby("seq").d.var(ddof=1).mean()))
        rows.append(dict(variable=var, phase=phase, order=order, order_lo=order - tq * se, order_hi=order + tq * se,
                         p_order=float(2 * stats.t.sf(abs(order / se), df)), light=light, light_lo=light - tq * se,
                         light_hi=light + tq * se, p_light_t=float(2 * stats.t.sf(abs(light / se), df)),
                         p_light_rerand=float((null >= abs(light) - 1e-12).mean()), n_alloc=len(null), df=df,
                         units_cool_first=len(cf), units_warm_first=len(wf), n=len(d), sd=sd))
    return pd.DataFrame(rows)


def timecourse() -> pd.DataFrame:
    """Mean over participants of minute values from the session start (face: change from the session's rest mean)."""
    m = data.minutes().copy()
    m["key"] = m.participant_id + "/" + m.session_id
    start = m.groupby("key").t_mid.min()
    m["t"] = np.floor((m.t_mid - m.key.map(start)) / 60).astype(int)
    rest = m[m.phase == "baseline"].groupby("key").face_temp.mean()
    m["face_rel"] = m.face_temp - m.key.map(rest)
    rows = []
    for so, g in m.groupby("session_order"):
        for col in ("hr", "skin_temp", "face_rel"):
            pm_ = g.groupby(["participant_id", "t"])[col].mean().unstack()
            for t in pm_.columns:
                x = pm_[t].dropna()
                if len(x) >= 5:
                    from scipy import stats
                    se = x.std(ddof=1) / np.sqrt(len(x)) * stats.t.ppf(0.975, len(x) - 1)
                    rows.append(dict(session_order=so, signal=col, minute=int(t), mean=float(x.mean()),
                                     lo=float(x.mean() - se), hi=float(x.mean() + se), n=len(x)))
    ph = m.groupby(["session_order", "phase"]).t.median().reset_index()
    ph.to_csv(TAB / "lab_phase_times.tsv", sep="\t", index=False)
    return pd.DataFrame(rows)

def run() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    v = votes()
    v.to_csv(TAB / "lab_votes.tsv", sep="\t", index=False, float_format="%.5g")
    room().to_csv(TAB / "lab_room.tsv", sep="\t", index=False, float_format="%.5g")
    profile(v).to_csv(TAB / "lab_profile.tsv", sep="\t", index=False, float_format="%.5g")
    contrasts(v).to_csv(TAB / "lab_contrasts.tsv", sep="\t", index=False, float_format="%.5g")
    w, vals = within_change()
    w.to_csv(TAB / "lab_within.tsv", sep="\t", index=False, float_format="%.5g")
    vals.to_csv(TAB / "lab_within_values.tsv", sep="\t", index=False, float_format="%.5g")
    crossover(v).to_csv(TAB / "lab_crossover.tsv", sep="\t", index=False, float_format="%.5g")
    timecourse().to_csv(TAB / "lab_timecourse.tsv", sep="\t", index=False, float_format="%.5g")
