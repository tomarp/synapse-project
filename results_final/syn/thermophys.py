"""Thermophysiological simulation with the JOS-3 multi-segment model (Takahashi et al., 2021; pythermalcomfort,
Tartarini & Schiavon, 2020) for both papers. JOS-3 is a validated population model of human thermoregulation (17 body
segments, each with core, muscle, fat and skin nodes, and vasomotor, sweating and shivering control); its outputs are
predictions for an average occupant, not data.

Paper 1, the headset and the work transition. Occupants rested 5 min without headphones and then worked about 30 min
wearing over-ear headphones. Two physical changes accompany that transition: a small rise in metabolic rate (seated
quiet 1.0 met to seated reading or typing 1.1-1.2 met; ASHRAE 55-2023, Table 5.2.1.2) and local insulation of the head
by the ear cups and headband. The ear cups are represented as added insulation on JOS-3's head segment (local clo, set
per segment). Derivation of the bracket: the head segment (face, scalp and ears; about 0.11 m^2) has a boundary-layer
resistance of about 0.11 m^2K/W (0.7 clo) when bare; under a cushion of 2 cm foam (k ~ 0.04 W/mK, R ~ 0.5 m^2K/W) the
covered skin has about 0.61 m^2K/W. With parallel heat flow, a covered fraction f gives an effective head resistance
1 / ((1 - f) / 0.11 + f / 0.61), i.e. an increase of about 0.1, 0.2 and 0.3 clo for f = 15, 27 and 36 % (two ear cups of
about 50 cm^2 each plus the headband, against a head area of about 0.11 m^2). In JOS-3 the added clothing
insulation also raises the segment's evaporative resistance (through the default permeation index), and simulated skin
wettedness stays near 0.1, so evaporation contributes little either way. JOS-3 has a single node for the head, so the result is
a segment average that dilutes the warming under the cups; it is a plausibility bound, not a measurement.
Room conditions are the session means of the room monitor at rest (activity_room.tsv; operative temperature taken as
the air temperature, air speed 0.1 m/s), and clothing the T0 mean (activity_arrival.tsv) represented by the closest
typical ensemble of the JOS-3 library with a bare head. Anthropometry: JOS-3 defaults (the background questionnaire has
no height or weight), age 28, female (6 of 10 participants). Simulated: 60 min of rest to steady state, 5 min of
rest (the SYNAPSE baseline), then 15 min of round 1 and 15 min of round 2 (sessions' median rounds 16 and 13 min).
Whole-body PMV/PPD (ISO 7730) and SET (ASHRAE 55) at rest and at work show how far the predicted sensation moves on a
continuous scale; SYNAPSE's thermal sensation scale has five categories without 'slightly' levels, so a change counts as
visible only if it crosses a category boundary (half a scale step of the 7-point scale is not enough).

The local head sensation model of Zhang et al. (2010) is not implemented: its static and dynamic coefficients are
segment-specific values from tables that could not be checked here, and an improvised version would not be that model.
Head and mean skin temperatures are reported instead.

Paper 2, physical kinetics of thermal steps. Seated occupant (1.1 met, 0.6 clo ensemble), RH 50 %, air speed 0.1 m/s,
steady state at 24 C, then operative-temperature steps 24 -> 28 (warming), 28 -> 24 (cooling), 24 -> 20 (cooling) and
20 -> 24 (warming), each held 120 min; a convective step at 28 C (air speed 0.1 -> 0.8 m/s, the personal fan) and its
removal; and a radiant-only step (mean radiant temperature 24 -> 28 C at air temperature 24 C) and its removal. For mean
skin temperature and for a wrist proxy (forearm skin; the hand is also reported), a first-order response
y0 + d (1 - exp(-t/tau)) and a two-rate response y0 + d (1 - a exp(-t/tau_fast) - (1 - a) exp(-t/tau_slow)) are fitted
to the 120 min after each onset (y0 fixed at the simulated onset value; time constants bounded at 240 min), and the times to 63 % and 90 % of the change are read from the simulated series. The
time constants are compared with the slow time constant of SYNAPSE skin temperature (state model, gp_state.tsv) and the
WESAD stress-onset value (wesad_kinetics_summary.tsv).
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from pythermalcomfort.classes_return import get_attribute_values
from pythermalcomfort.jos3_functions.parameters import local_clo_typical_ensembles
from pythermalcomfort.models import JOS3, pmv_ppd_iso, set_tmp
from pythermalcomfort.utilities import met_to_w_m2
from scipy.optimize import curve_fit

from .common import TAB

ENSEMBLES = {k: v for k, v in local_clo_typical_ensembles.items() if v["local_body_part"]["head"] == 0}
HEAD_R_BARE, HEAD_R_COVERED = 0.11, 0.61                         # m2K/W: bare boundary layer; 2 cm foam cushion + layer
CLO = 0.155                                                       # m2K/W per clo
HEAD_CLO = (0.0, 0.1, 0.2, 0.3)
WORK_MET = (1.1, 1.2)
REST_SS, REST, ROUND = 60, 5, 15                                  # minutes


def covered_fraction(dclo: float) -> float:
    """Covered fraction of the head that gives an effective added insulation of ``dclo`` (parallel heat flow)."""
    r = HEAD_R_BARE + dclo * CLO
    return float((1 / HEAD_R_BARE - 1 / r) / (1 / HEAD_R_BARE - 1 / HEAD_R_COVERED))


def _ensemble(clo: float) -> tuple[str, np.ndarray]:
    name = min(ENSEMBLES, key=lambda k: abs(ENSEMBLES[k]["whole_body"] - clo))
    local = np.asarray(get_attribute_values(ENSEMBLES[name]["local_body_part"]), dtype=float)
    return name, local


def _model(age: int = 28, sex: str = "female") -> JOS3:
    m = JOS3(age=age, sex=sex)
    m.posture = "sitting"
    return m


def _par(m: JOS3, met: float) -> float:
    return met * met_to_w_m2 / m.bmr


def _series(m: JOS3, names: dict[str, str]) -> pd.DataFrame:
    d = m.dict_results()
    out = pd.DataFrame({k: np.asarray(d[v], dtype=float) for k, v in names.items()})
    out.insert(0, "minute", np.arange(len(out)) + 1.0)
    return out


VARS = {"t_skin_head": "t_skin_head", "t_skin_mean": "t_skin_mean", "t_core_head": "t_core_head",
        "t_core_pelvis": "t_core_pelvis", "w_mean": "w_mean", "t_skin_forearm": "t_skin_left_arm",
        "t_skin_hand": "t_skin_left_hand"}


# ---------------------------------------------------------------------------------------------------- Paper 1
def _conditions() -> tuple[float, float, float]:
    room = pd.read_csv(TAB / "activity_room.tsv", sep="\t").set_index("variable")
    arr = pd.read_csv(TAB / "activity_arrival.tsv", sep="\t").set_index("sessions")
    return float(room.loc["air_temperature", "rest"]), float(room.loc["relative_humidity", "rest"]), float(arr.loc["all", "clo"])


def headset() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    to, rh, clo = _conditions()
    ens, local = _ensemble(clo)
    rows, series, pm = [], [], []
    for met in WORK_MET:
        for dclo in HEAD_CLO:
            m = _model()
            m.to, m.rh, m.v = to, rh, 0.1
            m.clo = local
            m.par = _par(m, 1.0)
            m.simulate(times=REST_SS + REST, dtime=60)
            work_clo = local.copy()
            work_clo[0] += dclo                                   # head segment
            m.clo = work_clo
            m.par = _par(m, met)
            m.simulate(times=2 * ROUND, dtime=60)
            s = _series(m, VARS)
            s["phase"] = np.where(s.minute <= REST_SS, "steady", np.where(s.minute <= REST_SS + REST, "rest", "work"))
            scen = "no headphones" if dclo == 0 else f"headphones +{dclo:.1f} clo"
            s.insert(0, "met", met)
            s.insert(0, "head_clo", dclo)
            s.insert(0, "scenario", scen)
            series.append(s)
            t_rest, t1, t2 = REST_SS + REST, REST_SS + REST + ROUND, REST_SS + REST + 2 * ROUND
            for v in VARS:
                y = s.set_index("minute")[v]
                rows.append(dict(scenario=scen, met=met, head_clo=dclo, covered_fraction=covered_fraction(dclo) if dclo else 0.0,
                                 variable=v, rest_value=y[t_rest], end_round1_change=y[t1] - y[t_rest],
                                 end_round2_change=y[t2] - y[t_rest]))
    out = pd.DataFrame(rows)
    out.attrs.update(to=to, rh=rh, clo=clo, ensemble=ens)
    # whole-body comfort indices (ISO 7730 PMV/PPD; ASHRAE 55 SET), rest vs work
    for met in (1.0,) + WORK_MET:
        vr = 0.1 + 0.3 * (met - 1.0) if met > 1 else 0.1           # ISO 7730 / ASHRAE 55 relative air speed
        p = pmv_ppd_iso(tdb=to, tr=to, vr=vr, rh=rh, met=met, clo=clo, limit_inputs=False)
        st = set_tmp(tdb=to, tr=to, v=0.1, rh=rh, met=met, clo=clo, position="sitting", limit_inputs=False)
        pm.append(dict(met=met, tdb=to, rh=rh, clo=clo, vr=vr, pmv=float(p.pmv), ppd=float(p.ppd), set=float(st.set)))
    pm = pd.DataFrame(pm)
    pm["pmv_change"] = pm.pmv - pm.loc[pm.met == 1.0, "pmv"].iloc[0]
    pm["set_change"] = pm.set - pm.loc[pm.met == 1.0, "set"].iloc[0]
    # SYNAPSE 5-point scale (cold, cool, neutral, warm, hot) mapped onto the 7-point PMV axis: neutral spans -1 to +1
    # (ASHRAE 'slightly' categories absorbed), so a vote changes category only when |PMV| crosses 1.
    pm["category_5pt_rest"] = np.where(pm.pmv.iloc[0] > 1, "warm", np.where(pm.pmv.iloc[0] < -1, "cool", "neutral"))
    pm["category_5pt"] = np.where(pm.pmv > 1, "warm", np.where(pm.pmv < -1, "cool", "neutral"))
    pm["ensemble"] = ens
    return out, pd.concat(series, ignore_index=True), pm


# ---------------------------------------------------------------------------------------------------- Paper 2
TAU_MAX = 240.0                                                    # min; fits at this bound are flagged


def _fit(t: np.ndarray, y: np.ndarray) -> list[dict]:
    """First-order and two-rate fits with the start value fixed at the simulated value at the onset (exact), so that
    only the amplitude and the time constants are estimated. A two-rate fit is reported as supported only if both
    rates are interior (not at their bounds), at least 2.5-fold apart, and each carries at least 10 % of the change;
    otherwise the step is effectively first order (or slower than the 120-min window) and that is what is reported."""
    y0, yend = float(y[0]), float(y[-1])
    d = yend - y0
    ch = (y - y0) / d if abs(d) > 1e-6 else np.zeros_like(y)
    t63 = float(t[np.argmax(ch >= 0.632)]) if (ch >= 0.632).any() else np.nan
    t90 = float(t[np.argmax(ch >= 0.90)]) if (ch >= 0.90).any() else np.nan
    first = lambda tt, dd, tau: y0 + dd * (1 - np.exp(-tt / tau))                                       # noqa: E731
    two = lambda tt, dd, a, tf, ts: y0 + dd * (1 - a * np.exp(-tt / tf) - (1 - a) * np.exp(-tt / ts))  # noqa: E731
    out = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            p, _ = curve_fit(first, t, y, p0=[d, 10.0], bounds=([-np.inf, 0.05], [np.inf, TAU_MAX]), maxfev=20000)
            r = float(np.sqrt(np.mean((y - first(t, *p)) ** 2)))
            out.append(dict(model="first order", tau=p[1], tau_fast=np.nan, tau_slow=np.nan, frac_fast=np.nan,
                            delta=p[0], rmse=r, at_bound=bool(p[1] >= TAU_MAX * 0.99), two_rate_supported=np.nan))
        except RuntimeError:
            out.append(dict(model="first order", tau=np.nan, delta=d, rmse=np.nan))
        best = None
        for tf0, ts0 in ((1.0, 20.0), (3.0, 60.0), (5.0, 120.0)):
            try:
                p, _ = curve_fit(two, t, y, p0=[d, 0.5, tf0, ts0],
                                 bounds=([-np.inf, 0.0, 0.05, 0.05], [np.inf, 1.0, TAU_MAX, TAU_MAX]), maxfev=40000)
            except RuntimeError:
                continue
            r = float(np.sqrt(np.mean((y - two(t, *p)) ** 2)))
            if best is None or r < best[1]:
                best = (p, r)
        if best is None:
            out.append(dict(model="two-rate", delta=d, rmse=np.nan, two_rate_supported=False))
        else:
            (df, a, tf, ts), r = best
            if tf > ts:                                                   # order the two rates
                a, tf, ts = 1 - a, ts, tf
            ok = (ts < TAU_MAX * 0.99) and (tf > 0.06) and (ts / tf >= 2.5) and (0.1 <= a <= 0.9)
            out.append(dict(model="two-rate", tau=np.nan, tau_fast=tf, tau_slow=ts, frac_fast=a, delta=df, rmse=r,
                            at_bound=bool(ts >= TAU_MAX * 0.99), two_rate_supported=bool(ok)))
    for o in out:
        o.update(t63=t63, t90=t90, observed_delta=d)
    return out


def steps(hold: int = 120) -> tuple[pd.DataFrame, pd.DataFrame]:
    name, local = _ensemble(0.6)
    seqs = {
        "operative temperature": [("steady", dict(to=24.0)), ("24 to 28 C", dict(to=28.0)), ("28 to 24 C", dict(to=24.0)),
                                  ("24 to 20 C", dict(to=20.0)), ("20 to 24 C", dict(to=24.0))],
        "air speed at 28 C": [("steady", dict(to=28.0, v=0.1)), ("0.1 to 0.8 m/s", dict(v=0.8)), ("0.8 to 0.1 m/s", dict(v=0.1))],
        "radiant temperature": [("steady", dict(tdb=24.0, tr=24.0)), ("tr 24 to 28 C", dict(tr=28.0)),
                                ("tr 28 to 24 C", dict(tr=24.0))],
    }
    direction = {"24 to 28 C": "warming", "28 to 24 C": "cooling", "24 to 20 C": "cooling", "20 to 24 C": "warming",
                 "0.1 to 0.8 m/s": "cooling", "0.8 to 0.1 m/s": "warming", "tr 24 to 28 C": "warming",
                 "tr 28 to 24 C": "cooling"}
    rows, series = [], []
    for kind, seq in seqs.items():
        m = _model()
        m.rh, m.v = 50, 0.1
        m.clo = local
        m.par = _par(m, 1.1)
        bounds = []
        for label, cond in seq:
            for k, v in cond.items():
                setattr(m, k, v)
            n = 180 if label == "steady" else hold
            m.simulate(times=n, dtime=60)
            bounds.append((label, n))
        s = _series(m, VARS)
        start = 0
        for label, n in bounds:
            seg = s.iloc[start:start + n].copy()
            seg["step"], seg["kind"], seg["t"] = label, kind, np.arange(n) + 1.0
            if label != "steady":
                prev = s.iloc[start - 1]
                seg0 = pd.concat([prev.to_frame().T.assign(step=label, kind=kind, t=0.0), seg], ignore_index=True)
                series.append(seg0)
                for v in ("t_skin_mean", "t_skin_forearm", "t_skin_hand"):
                    for r in _fit(seg0.t.to_numpy(float), seg0[v].to_numpy(float)):
                        rows.append(dict(kind=kind, step=label, direction=direction[label], variable=v, **r))
            start += n
    out = pd.DataFrame(rows)
    out["ensemble"] = name
    # references
    ref = []
    gp = pd.read_csv(TAB / "gp_state.tsv", sep="\t").set_index("signal")
    ref.append(dict(kind="reference", step="SYNAPSE state model, slow process", direction="n/a", variable="t_skin_wrist",
                    model="state model", tau=gp.loc["skin_temp", "tau_slow"], tau_fast=gp.loc["skin_temp", "tau_fast"],
                    tau_slow=gp.loc["skin_temp", "tau_slow"]))
    w = pd.read_csv(TAB / "wesad_kinetics_summary.tsv", sep="\t")
    w = w[(w.signal == "skin_temp") & (w.transition == "stress onset") & (w.anchor == "nominal")].iloc[0]
    ref.append(dict(kind="reference", step="WESAD stress onset (median)", direction="cooling", variable="t_skin_wrist",
                    model="first order", tau=w.tau_median, delta=w.delta_median))
    out = pd.concat([out, pd.DataFrame(ref)], ignore_index=True)
    return out, pd.concat(series, ignore_index=True)


def run() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    h, hs, pm = headset()
    h["to"], h["rh"], h["clo"], h["ensemble"] = h.attrs["to"], h.attrs["rh"], h.attrs["clo"], h.attrs["ensemble"]
    h.to_csv(TAB / "thermo_headset.tsv", sep="\t", index=False, float_format="%.5g")
    hs.to_csv(TAB / "thermo_headset_series.tsv", sep="\t", index=False, float_format="%.5g")
    pm.to_csv(TAB / "thermo_pmv.tsv", sep="\t", index=False, float_format="%.5g")
    st, ss = steps()
    st.to_csv(TAB / "thermo_steps.tsv", sep="\t", index=False, float_format="%.5g")
    ss.to_csv(TAB / "thermo_steps_series.tsv", sep="\t", index=False, float_format="%.5g")
