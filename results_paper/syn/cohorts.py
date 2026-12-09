"""Descriptive display data for the three field cohorts (no new tests): per-participant within-person slopes, binned
shares of thermal preference by within-person wrist skin temperature, temperature coverage and vote composition.

Cohorts: S = Singapore six-month cohort (Tartarini et al. 2022), B = Bay Area cohort (Liu et al. 2019),
E = ENTH campus cohort (Quintana et al. 2021). The confirmatory estimates are in ``replication`` (S) and ``validation``
(B, E); the per-participant slopes here are maximum-likelihood fits for display only.
Tables: ``coh_slopes.tsv``, ``coh_curve.tsv``, ``coh_temps.tsv``, ``coh_votes.tsv``.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from .common import TAB
from .replication import _ordinal, eligible, prepared


def _cohorts() -> dict[str, pd.DataFrame]:
    from . import validation as v
    from .field_explore import as_validation
    s = as_validation(eligible(prepared()))
    s["air"] = s["tenv"]
    b = v.eligible(v.load("B"))
    b["air"] = b["nb"]
    e = v.eligible(v.load("E"))
    e["air"] = e["room"]
    return {"S": s, "B": b, "E": e}


def slopes(c: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for key, d in c.items():
        for pid, g in d.groupby("pid"):
            if g.y.nunique() < 2:
                continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    m = _ordinal(g.assign(skin=g.skin - g.skin.mean()), ["skin"])
                b, se = float(m.params["skin"]), float(m.bse["skin"])
            except Exception:                                          # noqa: BLE001
                continue
            if np.isfinite(se) and se < 5:
                rows.append(dict(cohort=key, pid=pid, b=b, se=se, n=len(g), categories=int(g.y.nunique())))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "coh_slopes.tsv", sep="\t", index=False, float_format="%.6g")
    return out


def curves(c: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Share preferring cooler / warmer by wrist skin temperature relative to the participant's mean (1 degC bins),
    each relative to the participant's own overall share; mean over participants per bin with a t interval."""
    from scipy import stats
    rows = []
    for key, d in c.items():
        x = d.copy()
        x["tw"] = x.skin - x.groupby("pid").skin.transform("mean")
        x["bin"] = pd.cut(x.tw, np.arange(-4.5, 4.51, 1.0))
        x["cooler"], x["warmer"] = (x.y == 1).astype(float), (x.y == -1).astype(float)
        tot = x.groupby("pid")[["cooler", "warmer"]].mean()
        per = x.groupby(["pid", "bin"], observed=True).agg(cooler=("cooler", "mean"), warmer=("warmer", "mean"),
                                                          n=("y", "size")).reset_index()
        per = per[per.n >= 5]
        for col in ("cooler", "warmer"):
            per[col] = per[col] - per.pid.map(tot[col])
        per["mid"] = per.bin.apply(lambda b_: b_.mid).astype(float)
        for mid, g in per.groupby("mid"):
            if len(g) < max(4, int(0.4 * d.pid.nunique())):
                continue
            for col in ("cooler", "warmer"):
                m_, s_ = g[col].mean(), g[col].std(ddof=1) / np.sqrt(len(g))
                h = stats.t.ppf(0.975, len(g) - 1) * s_
                rows.append(dict(cohort=key, mid=mid, outcome=col, mean=100 * m_, lo=100 * (m_ - h), hi=100 * (m_ + h),
                                 k=len(g)))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "coh_curve.tsv", sep="\t", index=False, float_format="%.6g")
    return out


def temps(c: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for key, d in c.items():
        for var in ("skin", "nb", "air"):
            x = d[var].dropna().to_numpy()
            rows += [dict(cohort=key, variable=var, value=float(v)) for v in x]
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "coh_temps.tsv", sep="\t", index=False, float_format="%.4g")
    return out


def votes(c: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for key, d in c.items():
        sh = d.y.value_counts(normalize=True)
        rows.append(dict(cohort=key, k=d.pid.nunique(), n=len(d), warmer=float(sh.get(-1, 0)),
                         no_change=float(sh.get(0, 0)), cooler=float(sh.get(1, 0)),
                         per_person_min=int(d.groupby("pid").size().min()),
                         per_person_max=int(d.groupby("pid").size().max())))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "coh_votes.tsv", sep="\t", index=False, float_format="%.6g")
    return out


def run() -> None:
    c = _cohorts()
    slopes(c)
    curves(c)
    temps(c)
    votes(c)


if __name__ == "__main__":
    run()
