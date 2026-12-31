"""Thermophysiological simulation with the JOS-3 multi-segment model (Takahashi et al., 2021; pythermalcomfort,
Tartarini & Schiavon, 2020) and whole-body comfort indices. JOS-3 is a validated population model of human thermoregulation (17 body
segments, each with core, muscle, fat and skin nodes, and vasomotor, sweating and shivering control); its outputs are
predictions for an average occupant, not data.

The article reports the predicted mean vote at rest and during work (``thermo_pmv.tsv``); the headset simulation is a
plausibility check. The headset and the work transition: occupants rested 5 min without headphones and then worked about 30 min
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
Room conditions are the mean over sessions of the room monitor during the rest period (operative temperature taken as
the air temperature, air speed 0.1 m/s), and clothing the mean of the T0 questionnaire, represented by the closest
typical ensemble of the JOS-3 library with a bare head. Anthropometry: JOS-3 defaults (the background questionnaire has
no height or weight), age 28, female (6 of 10 participants). Simulated: 60 min of rest to steady state, 5 min of
rest (the SYNAPSE baseline), then 15 min of round 1 and 15 min of round 2 (sessions' median rounds 16 and 13 min).
Whole-body PMV/PPD (ISO 7730) and SET (ASHRAE 55) at rest and at work show how far the predicted sensation moves on a
continuous scale; SYNAPSE's thermal sensation scale has five categories without 'slightly' levels, so a change counts as
visible only if it crosses a category boundary (half a scale step of the 7-point scale is not enough).

The local head sensation model of Zhang et al. (2010) is not implemented: its static and dynamic coefficients are
segment-specific values from tables that could not be checked here, and an improvised version would not be that model.
Head and mean skin temperatures are reported instead.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pythermalcomfort.classes_return import get_attribute_values
from pythermalcomfort.jos3_functions.parameters import local_clo_typical_ensembles
from pythermalcomfort.models import JOS3, pmv_ppd_iso, set_tmp
from pythermalcomfort.utilities import met_to_w_m2

from . import data
from .common import TAB, tsv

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


def _conditions() -> tuple[float, float, float]:
    """Air temperature (deg C) and relative humidity (%) at rest, and clothing (clo): means over the 20 sessions."""
    r, tl = data.room(), data.timeline()
    rest = [r[(r.time_unix >= x.onset_unix) & (r.time_unix < x.offset_unix)][["air_temperature", "relative_humidity"]].mean()
            for x in tl[tl.phase == "baseline"].itertuples()]
    clo = pd.concat([tsv(f"phenotype/T0_pre_session_session{s}.tsv").clothing_clo_est for s in "AB"])
    ta, rh = pd.DataFrame(rest).mean()
    return float(ta), float(rh), float(clo.mean())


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


def run() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    h, hs, pm = headset()
    h["to"], h["rh"], h["clo"], h["ensemble"] = h.attrs["to"], h.attrs["rh"], h.attrs["clo"], h.attrs["ensemble"]
    h.to_csv(TAB / "thermo_headset.tsv", sep="\t", index=False, float_format="%.5g")
    hs.to_csv(TAB / "thermo_headset_series.tsv", sep="\t", index=False, float_format="%.5g")
    pm.to_csv(TAB / "thermo_pmv.tsv", sep="\t", index=False, float_format="%.5g")
