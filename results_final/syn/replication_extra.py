"""Exploratory analyses of the replication dataset added after unblinding in response to review (not in the plan).

1. What the wrist sensor carries: the H1b model with the near-body temperature added; air temperature alone and with wrist
   skin temperature; the within-person correlation of wrist skin and near-body temperature.
2. Within-day slope: wrist skin temperature centred on the participant's mean of the same day.
3. Serial dependence: participant binary-logit slopes with standard errors clustered by day against the model-based ones.
4. Bookkeeping of the pre-specified run: participant models that failed in H5 and folds skipped in H3.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .common import TAB
from .replication import COV, eligible, meta, prepared, slopes


def run() -> None:
    d = prepared()
    parts = eligible(d)
    rows = []
    pn = {u: g.dropna(subset=["tnb"]) for u, g in parts.items()}
    for name, target, cov, pp in (("skin | environment + near-body", "tskin", COV + ["tnb"], pn),
                                  ("air temperature alone", "tenv", [], parts),
                                  ("air temperature | skin", "tenv", ["tskin"], parts),
                                  ("skin | air temperature", "tskin", ["tenv"], parts)):
        s = slopes(pp, target, cov)
        rows.append(dict(analysis=name, **meta(s.b, s.se)))
    wd = {}
    for u, g in parts.items():
        g = g.copy()
        day = g.time.dt.tz_convert("Asia/Singapore").dt.date
        g["tday"] = g.tskin - g.groupby(day).tskin.transform("mean")
        g = g[g.groupby(day).tskin.transform("size") >= 3]
        if len(g) >= 100 and g.y.nunique() >= 2:
            wd[u] = g
    s = slopes(wd, "tday")
    rows.append(dict(analysis="skin, within day", **meta(s.b, s.se)))
    pd.DataFrame(rows).to_csv(TAB / "repx_tests.tsv", sep="\t", index=False, float_format="%.6g")
    r = [np.corrcoef(g.dropna(subset=["tnb"]).tskin, g.dropna(subset=["tnb"]).tnb)[0, 1] for g in parts.values()]
    ratio = []
    for u, g in parts.items():
        if g.cooler.nunique() < 2 or g.cooler.sum() < 10:
            continue
        day = pd.factorize(g.time.dt.tz_convert("Asia/Singapore").dt.date)[0]
        X = sm.add_constant(g[["tskin"]])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            a = sm.Logit(g.cooler, X).fit(disp=0)
            b = sm.Logit(g.cooler, X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": day})
        ratio.append(b.bse["tskin"] / a.bse["tskin"])
    book = dict(r_skin_nb=float(np.mean(r)), se_ratio_day=float(np.median(ratio)))
    for t in ("noise10", "light2"):
        h = pd.read_csv(TAB / f"rep_h5_{t}.tsv", sep="\t")
        book[f"h5_{t}_fitted"], book[f"h5_{t}_failed"] = int(h.b.notna().sum()), int(h.b.isna().sum())
        book[f"h5_{t}_sd_within"] = float(np.mean([g[t].std() for g in eligible(d, [t]).values()]))
    cv = pd.read_csv(TAB / "rep_h3_cv.tsv", sep="\t")
    n = pd.Series({u: len(g) for u, g in parts.items()})
    cv["n"] = cv.userid.astype(str).map(n)
    book["h3_skipped_participants"] = int((cv.n_test < cv.n).sum())
    for t, loc in (("noise10", "Noise"), ("light2", "Light")):
        x = d.dropna(subset=[t])
        book[f"{loc}_location"] = "/".join(sorted(x.location.dropna().unique()))
        book[f"{loc}_n"] = len(x)
    pd.DataFrame([book]).to_csv(TAB / "repx_book.tsv", sep="\t", index=False, float_format="%.6g")
