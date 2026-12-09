"""Exploratory analyses of the field dataset (Tartarini et al. 2022) added after unblinding (not in REPLICATION_PLAN.md).

1. ``flow``: the number of surveys and participants left after each pre-specified exclusion step (for the flow diagram).
2. ``sensor_value``: which sensors carry out-of-sample information on a person's thermal preference. For each participant
   a ladder of proportional-odds models is compared by 5-fold cross-validation blocked in time (the folds of H3): self-report
   and time of day only; plus the air temperature and humidity logged near the participant; plus the wristband's near-body
   temperature; plus wrist skin temperature instead of near-body temperature; plus both; plus heart rate.
3. ``decompose``: within each participant, wrist skin temperature is split into the part predicted by the near-body and
   air temperature (ambient component) and the remainder (skin-specific component); both enter one model, scaled per
   within-person standard deviation, so that their associations with preference can be compared on a common scale.
4. ``one_stage``: a Bayesian hierarchical cumulative-logit model of all surveys (person-specific thresholds, random slopes),
   as a cross-check of the two-stage meta-analysis of H1 and of the skin slope with near-body temperature.
Tables: ``fx_*.tsv`` in ``TAB``.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .common import SEED, TAB, signflip_p
from .replication import COV, _ordinal, eligible, meta, prepared, raw

PRECISE_HALF_WIDTH = 0.2   # illustrative precision target: 95 % interval of a person's slope within +-0.2 log-odds/degC


SELF = ["clo", "met_sit", "met_stand", "air", "hs", "hc"]
LADDER = {"self-report and time": SELF,
          "+ air temperature and humidity": SELF + ["tenv", "rhenv"],
          "+ near-body temperature": SELF + ["tenv", "rhenv", "tnb"],
          "+ wrist skin temperature": SELF + ["tenv", "rhenv", "tskin"],
          "+ near-body and skin": SELF + ["tenv", "rhenv", "tnb", "tskin"],
          "+ near-body, skin and heart rate": SELF + ["tenv", "rhenv", "tnb", "tskin", "heartRate"]}
REF = "+ air temperature and humidity"


def time_parse() -> pd.DataFrame:
    """Rows of the shared file whose time stamp the frozen loader (pd.to_datetime with an inferred format) reads as missing
    although it is a valid ISO 8601 time (no fractional seconds), and how many of them would have passed every survey-level
    exclusion of plan 1. Reported as a deviation; the frozen analysis is unchanged."""
    from .replication import FILE
    f = pd.read_csv(FILE)
    frozen = pd.to_datetime(f["time"], utc=True, errors="coerce")
    iso = pd.to_datetime(f["time"], utc=True, errors="coerce", format="ISO8601")
    bad = frozen.isna() & iso.notna()
    g = f[bad]
    ok = ((g.indoorOutdoor == "Indoor") & (g.change == "No") & (g.met != "exercising") & (g.responseSpeed >= 3.2)
          & (g["t-nb"] < g["t-skin"] + 1) & g[["t-skin", "t-env", "rh-env", "thermal"]].notna().all(axis=1)
          & g["t-skin"].between(25, 38) & g.thermal.isin(["Warmer", "No Change", "Cooler"])
          & g.clothing.isin(["Very light", "Light", "Medium", "Heavy"]) & g.met.notna())
    # post hoc check: H1 with every time stamp read (ISO 8601), same exclusions, eligibility and estimator
    from . import replication as rp
    frozen_raw = rp.raw

    def raw_iso() -> pd.DataFrame:
        d = pd.read_csv(FILE)
        d["time"] = pd.to_datetime(d["time"], utc=True, errors="coerce", format="ISO8601")
        d = d.dropna(subset=["time", "userid"]).sort_values(["userid", "time"]).reset_index(drop=True)
        d["day"] = (d.time - d.groupby("userid").time.transform("min")).dt.total_seconds() / 86400
        return d

    rp.raw = raw_iso
    try:
        parts = rp.eligible(rp.prepared())
        sl = rp.slopes(parts, "tskin")
        m = rp.meta(sl.b, sl.se)
    finally:
        rp.raw = frozen_raw
    out = pd.DataFrame([dict(n_file=len(f), n_bad_time=int(bad.sum()), n_bad_time_people=int(g.userid.nunique()),
                             n_bad_time_kept=int(ok.sum()), n_read=int(frozen.notna().sum()),
                             iso_n_votes=int(sum(len(x) for x in parts.values())), iso_k=len(parts),
                             iso_h1_est=m["est"], iso_h1_lo=m["lo"], iso_h1_hi=m["hi"])])
    out.to_csv(TAB / "fx_timeparse.tsv", sep="\t", index=False)
    return out


def activity_shares() -> pd.DataFrame:
    """Descriptive: activity reported at the analysed votes of S and E (exercising was excluded by the plans; B recorded
    no activity), for Table 1."""
    from . import validation as v
    rows = []
    s = pd.concat(eligible(prepared()).values())
    rows.append(dict(dataset="S", n=len(s), sit_rest=float(s.met.isin(["sitting", "resting"]).mean()),
                     stand=float((s.met == "standing").mean())))
    e = v.eligible(v.load("E"))
    rows.append(dict(dataset="E", n=len(e), sit_rest=float(1 - e.met_stand.mean()), stand=float(e.met_stand.mean())))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "fx_activity_shares.tsv", sep="\t", index=False, float_format="%.5g")
    return out


def flow() -> pd.DataFrame:
    d = raw()
    tp = time_parse().iloc[0]
    steps = [("time stamp read by the frozen code", pd.Series(True, index=d.index)),
             ("answered indoors", d.indoorOutdoor == "Indoor"),
             ("not in a transitory situation", d.change == "No"),
             ("not exercising", d.met != "exercising"),
             ("response time at least 3.2 s", d.responseSpeed >= 3.2),
             # the plan's rule t-nb < t-skin + 1 also drops surveys without either reading; shown as two steps
             ("skin and near-body temperature recorded", d[["t-skin", "t-nb"]].notna().all(axis=1)),
             ("near-body < skin + 1 °C", d["t-nb"] < d["t-skin"] + 1),
             ("skin 25-38 °C; air temperature, humidity, preference present",
              d[["t-skin", "t-env", "rh-env", "thermal"]].notna().all(axis=1) & d["t-skin"].between(25, 38)),
             ("clothing and activity answered", d.clothing.notna() & d.met.notna())]
    keep = pd.Series(True, index=d.index)
    from .replication import FILE
    rows = [dict(step="surveys in the shared file", surveys=int(tp.n_file),
                 participants=int(pd.read_csv(FILE, usecols=["userid"]).userid.nunique()))]
    for name, m in steps:
        keep &= m.fillna(False)
        rows.append(dict(step=name, surveys=int(keep.sum()), participants=int(d[keep].userid.nunique())))
    p = prepared()
    parts = eligible(p)
    rows.append(dict(step="participants with >= 100 surveys and >= 10 in two categories",
                     surveys=int(sum(len(g) for g in parts.values())), participants=len(parts)))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "fx_flow.tsv", sep="\t", index=False)
    return out


def _predict(m, te, cols, binary):
    X = te[cols].astype(float)
    if binary:
        pb = np.asarray(m.predict(sm.add_constant(X, has_constant="add")[m.params.index]))
        return np.column_stack([1 - pb, pb])
    return np.asarray(m.model.predict(m.params, exog=X))


def sensor_value(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for u, g in parts.items():
        g = g.dropna(subset=["tnb", "heartRate"]).sort_values("time").reset_index(drop=True)
        classes = np.sort(g.y.unique())
        fold = np.minimum((np.arange(len(g)) * 5) // len(g), 4)
        tot = {k: 0.0 for k in LADDER}
        hit = {k: 0 for k in LADDER}
        used = 0
        for f in range(5):
            tr, te = g[fold != f], g[fold == f]
            if set(tr.y.unique()) != set(classes) or len(te) < 5:
                continue
            res, acc = {}, {}
            try:
                for name, cols in LADDER.items():
                    cols = [c for c in cols if tr[c].std() > 0]
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        m = _ordinal(tr, cols)
                    p = _predict(m, te, cols, len(classes) == 2)
                    idx = np.searchsorted(classes, te.y.values)
                    res[name] = -np.log(np.clip(p[np.arange(len(te)), idx], 1e-6, 1)).sum()
                    acc[name] = int((p.argmax(1) == idx).sum())
            except Exception:                                          # noqa: BLE001
                continue                                               # the fold is skipped for every model
            for k in LADDER:
                tot[k] += res[k]
                hit[k] += acc[k]
            used += len(te)
        if used:
            prior = g.y.value_counts(normalize=True)
            rows.append(dict(userid=u, n_test=used, entropy=float(-(prior * np.log(prior)).sum()),
                             **{f"ll::{k}": tot[k] / used for k in LADDER}, **{f"acc::{k}": hit[k] / used for k in LADDER}))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "fx_sensor_cv.tsv", sep="\t", index=False, float_format="%.6g")
    summ = []
    for k in LADDER:
        dlt = out[f"ll::{k}"] - out[f"ll::{REF}"]
        summ.append(dict(model=k, logloss=out[f"ll::{k}"].mean(), accuracy=out[f"acc::{k}"].mean(),
                         delta_vs_air=dlt.mean(), delta_lo=np.percentile(_boot(dlt), 2.5),
                         delta_hi=np.percentile(_boot(dlt), 97.5), n_better=int((dlt < 0).sum()), k=len(dlt),
                         p_flip=signflip_p(dlt.values) if k != REF else np.nan))
    # skin over near-body, the decisive comparison for a sensor choice
    for a, b, lab in (("+ near-body and skin", "+ near-body temperature", "skin added to near-body"),
                      ("+ near-body temperature", "+ wrist skin temperature", "near-body instead of skin"),
                      ("+ near-body, skin and heart rate", "+ near-body and skin", "heart rate added")):
        dlt = out[f"ll::{a}"] - out[f"ll::{b}"]
        summ.append(dict(model=lab, logloss=np.nan, accuracy=np.nan, delta_vs_air=dlt.mean(),
                         delta_lo=np.percentile(_boot(dlt), 2.5), delta_hi=np.percentile(_boot(dlt), 97.5),
                         n_better=int((dlt < 0).sum()), k=len(dlt), p_flip=signflip_p(dlt.values)))
    s = pd.DataFrame(summ)
    s.to_csv(TAB / "fx_sensor_summary.tsv", sep="\t", index=False, float_format="%.6g")
    return s


def _boot(x, n=4000):
    rng = np.random.default_rng(SEED)
    x = np.asarray(x, float)
    return x[rng.integers(0, len(x), (n, len(x)))].mean(1)


def decompose(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Ambient and skin-specific components of wrist skin temperature, per within-person SD."""
    rows, comp = [], []
    for u, g in parts.items():
        g = g.dropna(subset=["tnb"]).copy()
        X = sm.add_constant(g[["tnb", "tenv"]])
        f = sm.OLS(g.tskin, X).fit()
        g["amb"], g["spec"] = f.fittedvalues, f.resid
        comp.append(dict(userid=u, r2=f.rsquared, sd_skin=g.tskin.std(), sd_amb=g.amb.std(), sd_spec=g.spec.std()))
        g["amb_z"], g["spec_z"] = (g.amb - g.amb.mean()) / g.amb.std(), g.spec / g.spec.std()
        cols = ["amb_z", "spec_z"] + [c for c in COV if c not in ("tenv",)]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = _ordinal(g, [c for c in cols if g[c].std() > 0])
            rows.append(dict(userid=u, b_amb=m.params["amb_z"], se_amb=m.bse["amb_z"], b_spec=m.params["spec_z"],
                             se_spec=m.bse["spec_z"]))
        except Exception:                                              # noqa: BLE001
            continue
    r = pd.DataFrame(rows)
    c = pd.DataFrame(comp)
    out = pd.DataFrame([dict(component="ambient (near-body and air)", **meta(r.b_amb, r.se_amb)),
                        dict(component="skin-specific remainder", **meta(r.b_spec, r.se_spec))])
    out["r2_median"], out["r2_lo"], out["r2_hi"] = c.r2.median(), c.r2.min(), c.r2.max()
    out["sd_spec_mean"], out["sd_skin_mean"] = c.sd_spec.mean(), c.sd_skin.mean()
    out.to_csv(TAB / "fx_decompose.tsv", sep="\t", index=False, float_format="%.6g")
    c.to_csv(TAB / "fx_decompose_parts.tsv", sep="\t", index=False, float_format="%.6g")
    return out


def one_stage(parts: dict[str, pd.DataFrame], draws: int = 1000) -> pd.DataFrame:
    """Hierarchical cumulative logit: person-specific ordered thresholds; random slopes for the person-centred predictors."""
    import pymc as pm

    rows = []
    for name, terms in (("skin (H1)", ["tskin"]), ("skin | environment + near-body", ["tskin", "tnb"] + COV)):
        frames = []
        for j, (u, g) in enumerate(parts.items()):
            g = g.dropna(subset=terms).copy()
            for t in terms:
                g[t] = g[t] - g[t].mean()
            g["pid"] = j
            frames.append(g)
        a = pd.concat(frames)
        X = a[terms].to_numpy(float)
        y = (a.y + 1).to_numpy(int)
        pid = a.pid.to_numpy(int)
        J, P = len(parts), len(terms)
        with pm.Model():
            mu = pm.Normal("mu", 0, 1, shape=P)
            tau = pm.HalfNormal("tau", 0.5, shape=P)
            z = pm.Normal("z", 0, 1, shape=(J, P))
            beta = pm.Deterministic("beta", mu + z * tau)
            c0 = pm.Normal("c0", -2, 2, shape=J)
            gap = pm.LogNormal("gap", 1, 0.75, shape=J)
            cut = pm.math.stack([c0, c0 + gap], axis=1)
            eta = (X * beta[pid]).sum(1)
            pm.OrderedLogistic("y", eta=eta, cutpoints=cut[pid], observed=y)
            idata = pm.sample(draws=draws, tune=1000, chains=4, random_seed=SEED, nuts_sampler="nutpie", progressbar=False)
        import arviz as az
        post = idata.posterior["mu"].values[..., 0].ravel()
        summ = az.summary(idata, var_names=["mu", "tau"])
        rows.append(dict(analysis=name, est=np.median(post), lo=np.percentile(post, 2.5), hi=np.percentile(post, 97.5),
                         pd=float((post > 0).mean()), tau=float(np.median(idata.posterior["tau"].values[..., 0])),
                         rhat_max=float(summ.r_hat.max()), ess_min=float(summ.ess_bulk.min()),
                         divergences=int(idata.sample_stats.diverging.values.sum()), n=len(a), k=J))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "fx_one_stage.tsv", sep="\t", index=False, float_format="%.6g")
    return out


def as_validation(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Field test 1 in the column layout of ``validation`` (pid, y, skin, nb, covariates)."""
    d = pd.concat(parts.values()).rename(columns={"userid": "pid", "tskin": "skin", "tnb": "nb"})
    d["pid"] = d.pid.astype(str)
    return d


def same_estimators(parts: dict[str, pd.DataFrame]) -> None:
    """P1, P2 and P3 of VALIDATION_PLAN.md applied to field test 1 with the estimators of the validation (exploratory:
    these analyses generated the hypotheses), so that the three field datasets can be compared on one scale."""
    from . import validation as v
    d = as_validation(parts)
    cov = [c for c in COV if c != "tenv"]                           # tenv is part of the ambient signal here
    rows = []
    h = v.hier(d, ["skin"])
    rows.append(v._row("P1 skin", "D", h))
    c = v.components(d.dropna(subset=["nb"]), "D")
    h = v.hier(c, ["amb_z", "spec_z"] + cov)
    rows += [v._row("P2 ambient component", "D", h, 0), v._row("P2 skin-specific component", "D", h, 1),
             v._row("P2 difference ambient - skin-specific", "D", h, draws=h["mu"][:, 0] - h["mu"][:, 1])]
    pd.DataFrame(rows).to_csv(TAB / "fx_same_tests.tsv", sep="\t", index=False, float_format="%.6g")
    ll = v.cv(d.dropna(subset=["nb"]), {"nb": COV + ["nb"], "skin": COV + ["skin"], "nb+skin": COV + ["nb", "skin"],
                                        "covariates": COV, "self": SELF})
    ll.to_csv(TAB / "fx_same_cv_parts.tsv", sep="\t", float_format="%.6g")
    cv = [dict(dataset="D", analysis="P3 skin minus near-body", **v.equivalence(ll["skin"] - ll["nb"])),
          dict(dataset="D", analysis="S2 near-body+skin minus near-body", **v.equivalence(ll["nb+skin"] - ll["nb"])),
          dict(dataset="D", analysis="near-body minus covariates only", **v.equivalence(ll["nb"] - ll["covariates"])),
          dict(dataset="D", analysis="skin minus covariates only", **v.equivalence(ll["skin"] - ll["covariates"]))]
    pd.DataFrame(cv).to_csv(TAB / "fx_same_cv.tsv", sep="\t", index=False, float_format="%.6g")


def run() -> None:
    flow()
    activity_shares()
    parts = eligible(prepared())
    sensor_value(parts)
    decompose(parts)
    one_stage(parts)
    same_estimators(parts)
    learning_curve()


if __name__ == "__main__":
    run()


def learning_curve(grid=(50, 100, 200), min_votes: int = 200) -> pd.DataFrame:
    """How many votes a personal model needs to estimate a person's slope (exploratory; field test 1 and dataset B). Fixed
    participant set: those with at least ``min_votes`` retained votes. For each, the proportional-odds slope of preference
    on wrist skin temperature is fitted on the first n votes (time order); the standard error of that slope is reported
    (it does not depend on a reference fitted on the same votes), with the share of fits that failed or had one category.
    Also the median number of retained votes per participant per week of participation."""
    from . import validation as v
    sets = {"D": as_validation(eligible(prepared())), "B": v.eligible(v.load("B"))}
    rows, rate = [], {}
    for ds, d in sets.items():
        per_week = d.groupby("pid").apply(lambda g: len(g) / max((g.time.max() - g.time.min()).total_seconds() / 604800, 1))
        rate[ds] = float(per_week.median())
        for pid, g in d.groupby("pid"):
            g = g.sort_values("time").reset_index(drop=True)
            if len(g) < min_votes:
                continue
            for n in grid:
                h = g.iloc[:n]
                se, failed = np.nan, True
                if h.y.nunique() >= 2 and h.skin.std() > 0:
                    try:
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            se = float(_ordinal(h, ["skin"]).bse["skin"])
                        failed = not (np.isfinite(se) and se < 10)
                    except Exception:                                  # noqa: BLE001
                        pass
                rows.append(dict(dataset=ds, pid=pid, n=n, se=se if not failed else np.nan, failed=failed))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "fx_learning_parts.tsv", sep="\t", index=False, float_format="%.5g")
    s = out.groupby(["dataset", "n"]).agg(k=("pid", "nunique"), se_median=("se", "median"),
                                          share_failed=("failed", "mean"),
                                          share_precise=("se", lambda x: float((1.96 * x <= PRECISE_HALF_WIDTH).sum() / len(x)))).reset_index()
    s["votes_per_week"] = s.dataset.map(rate)
    s.to_csv(TAB / "fx_learning.tsv", sep="\t", index=False, float_format="%.5g")
    return s
