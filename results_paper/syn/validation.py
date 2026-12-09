"""Pre-specified validation (VALIDATION_PLAN.md) in two independent public datasets:

B  Liu et al. (2019), Berkeley, 14 adults, December 2016 - June 2017 (``raw_data_Liu.csv``, CC0)
E  ENTH, Quintana et al. (2021), Singapore, 17 students, 2021 (``enth_tabular_merged.csv``, CC BY 4.0)

Only the two CSV files are read. Blind mode (the default) permutes the outcome within participants; the frozen code is run
once with ``SYNAPSE_VALIDATION_UNBLIND=1``. Tables go to ``TAB`` with the prefix ``val_`` (``valblind_`` in blind mode).
"""
from __future__ import annotations

import hashlib
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.miscmodels.ordinal_model import OrderedModel

from .common import CACHE, SEED, TAB
from .replication import _ordinal, meta

UNBLIND = os.environ.get("SYNAPSE_VALIDATION_UNBLIND") == "1"
PREFIX = "val_" if UNBLIND else "valblind_"
EXT = CACHE / "external"
FILES = {"B": (EXT / "liu" / "raw_data_Liu.csv", "5cf458abe9bcf3dc607f8807f8e2502bcdde69c78a4affa9fbbca238233471c2"),
         "E": (EXT / "enth" / "enth_tabular_merged.csv",
               "fe6d5b6978fd273007964fa865e2af8dd79e3bafdecefcb00286f9650e83c50a")}
TZ = {"B": "America/Los_Angeles", "E": "Asia/Singapore"}
COVS = {"B": ["hs", "hc", "act", "tout"], "E": ["hs", "hc", "clo", "met_stand", "air", "rh_room"]}
# deviation decided in blind mode: resting was almost never reported in E, so sitting and standing indicators sum to one;
# activity is coded as standing vs sitting or resting
AMBIENT = {"B": ["nb"], "E": ["nb", "room"], "D": ["nb", "tenv"]}         # D: field test 1 (exploratory use)
MIN_N, MIN_CAT = 20, 5
MAX_MISS = 0.40
EQ = 0.01                                                              # P3 equivalence margin, nats per vote
DRAWS = int(os.environ.get("SYNAPSE_VAL_DRAWS", 1000))
NBOOT = 4000


# ------------------------------------------------------------------------------------------------- data
def _read(key: str) -> pd.DataFrame:
    path, sha = FILES[key]
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise RuntimeError(f"dataset {key} differs from the file the plan was written for")
    return pd.read_csv(path, low_memory=False)


def _hour(t: pd.Series, key: str) -> tuple[pd.Series, pd.Series]:
    local = t.dt.tz_convert(TZ[key]) if t.dt.tz is not None else t
    h = local.dt.hour + local.dt.minute / 60
    return np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)


def load(key: str, outdoor: bool = False, window: int = 5) -> pd.DataFrame:
    """Plan section 3. ``outdoor=True`` keeps outdoor votes (sensitivity c); ``window`` = 5 or 15 min (B; sensitivity b)."""
    d = _read(key)
    n0 = len(d)
    if key == "B":
        d["pid"] = d.ID.astype(str)
        d["time"] = pd.to_datetime(d.Vote_time, errors="coerce")
        if d.time.dt.tz is None:
            d["time"] = d.time.dt.tz_localize(TZ["B"], ambiguous="NaT", nonexistent="NaT")
        d["y"] = -pd.to_numeric(d.therm_pref, errors="coerce")
        d["skin"], d["nb"] = d[f"mean.WristT_{window}"], d[f"mean.PantT_{window}"]
        d["ankle"] = d[f"mean.AnkleT_{window}"]
        d["act"] = np.log1p(d[f"mean.act_{window}"].clip(lower=0))
        d["tout"] = d["mean.Temperature_60"]
        d["sens"] = pd.to_numeric(d.therm_sens, errors="coerce")
        keep = d.y.notna() & d.skin.between(25, 38) & d.nb.between(10, 40)
        if not outdoor:
            keep &= d.location == 1
    else:
        d["pid"] = d.user_id.astype(str)
        d["time"] = pd.to_datetime(d.time, utc=True, errors="coerce")
        d["y"] = pd.to_numeric(d.thermal, errors="coerce") - 10
        d["skin"], d["nb"], d["room"], d["rh_room"] = d.skin_temp, d.nb_temp, d.temp_zone, d.humidity_zone
        d["clo"] = d.clothing.map({8: 0.0, 9: 1.0, 10: 2.0, 11: 3.0})
        d["met_sit"], d["met_stand"] = (d.met == 9).astype(float), (d.met == 10).astype(float)
        d["air"] = (d.air_vel == 11).astype(float)
        keep = (d.change == 10) & (d.met != 11) & (d.response_speed >= 3.2) & (d.nb < d.skin + 1)
        keep &= d.y.isin([-1, 0, 1]) & d.skin.between(25, 38)
        if not outdoor:
            keep &= d["indoor/outdoor"] == 11
    d = d[keep.fillna(False)].copy()
    d["y"] = d.y.astype(int)
    d["hs"], d["hc"] = _hour(d.time, key)
    d = d.sort_values(["pid", "time"]).reset_index(drop=True)
    if not UNBLIND:                                                    # blind mode: outcome permuted within participants
        rng = np.random.default_rng(SEED)
        d["y"] = d.groupby("pid").y.transform(lambda s: rng.permutation(s.values))
        if "sens" in d:
            d["sens"] = d.groupby("pid").sens.transform(lambda s: rng.permutation(s.values))
    d.attrs["n_raw"] = n0
    return d


def eligible(d: pd.DataFrame) -> pd.DataFrame:
    ok = [p for p, g in d.groupby("pid") if len(g) >= MIN_N and (g.y.value_counts() >= MIN_CAT).sum() >= 2]
    return d[d.pid.isin(ok)].copy()


# ------------------------------------------------------------------------------------------------- hierarchical model
def hier(d: pd.DataFrame, terms: list[str], binary: str | None = None, prior: float = 1.0, centre: bool = True) -> dict:
    """One-stage Bayesian hierarchical cumulative logit (or logit if ``binary``) with person-specific thresholds and random
    slopes for the person-centred predictors (plan section 4). Returns the posterior draws of the population slopes."""
    import arviz as az
    import pymc as pm

    a = d.dropna(subset=terms).copy()
    pids = sorted(a.pid.unique())
    a["j"] = a.pid.map({p: i for i, p in enumerate(pids)})
    if centre:
        for t in terms:
            a[t] = a[t] - a.groupby("j")[t].transform("mean")
    X, j = a[terms].to_numpy(float), a.j.to_numpy(int)
    J, P = len(pids), len(terms)
    target = 0.8
    for attempt in range(2):
        with pm.Model():
            mu = pm.Normal("mu", 0, prior, shape=P)
            tau = pm.HalfNormal("tau", 0.5 * prior, shape=P)
            z = pm.Normal("z", 0, 1, shape=(J, P))
            beta = mu + z * tau
            eta = (X * beta[j]).sum(1)
            if binary:
                yb = (a.y == (1 if binary == "cooler" else -1)).astype(int).to_numpy()
                c = pm.Normal("c", -1, 2, shape=J)
                pm.Bernoulli("y", logit_p=c[j] + eta, observed=yb)
            else:
                c0 = pm.Normal("c0", -2, 2, shape=J)
                gap = pm.LogNormal("gap", 1, 0.75, shape=J)
                cut = pm.math.stack([c0, c0 + gap], axis=1)
                pm.OrderedLogistic("y", eta=eta, cutpoints=cut[j], observed=(a.y + 1).to_numpy(int))
            idata = pm.sample(draws=DRAWS, tune=1000 * (attempt + 1), chains=4, random_seed=SEED, nuts_sampler="nutpie",
                              progressbar=False, target_accept=target)
        s = az.summary(idata, var_names=["mu", "tau"])
        div = int(idata.sample_stats.diverging.values.sum())
        if s.r_hat.max() <= 1.01 and s.ess_bulk.min() >= 400 and div == 0:
            break
        target = 0.95
    mu = idata.posterior["mu"].values.reshape(-1, P)
    tau = idata.posterior["tau"].values.reshape(-1, P)
    return dict(terms=terms, mu=mu, tau=tau, n=len(a), k=J, rhat=float(s.r_hat.max()), ess=float(s.ess_bulk.min()),
                div=div, retuned=attempt > 0)


def _row(name: str, key: str, h: dict, i: int = 0, draws: np.ndarray | None = None) -> dict:
    x = h["mu"][:, i] if draws is None else draws
    return dict(dataset=key, analysis=name, est=float(np.median(x)), lo=float(np.percentile(x, 2.5)),
                hi=float(np.percentile(x, 97.5)), pd=float(max((x > 0).mean(), (x < 0).mean())), p_pos=float((x > 0).mean()),
                tau=float(np.median(h["tau"][:, i])), n=h["n"], k=h["k"], rhat=h["rhat"], ess=h["ess"], div=h["div"],
                retuned=h["retuned"])


# ------------------------------------------------------------------------------------------------- components (P2)
def components(d: pd.DataFrame, key: str, signal: str = "skin") -> pd.DataFrame:
    amb = AMBIENT[key]
    out = []
    for _, g in d.dropna(subset=[signal] + amb).groupby("pid"):
        g = g.copy()
        X = np.column_stack([np.ones(len(g))] + [g[c].to_numpy(float) for c in amb])
        coef, *_ = np.linalg.lstsq(X, g[signal].to_numpy(float), rcond=None)
        fit = X @ coef
        g["amb"], g["spec"] = fit, g[signal].to_numpy(float) - fit
        sa, ss = g.amb.std(), g.spec.std()
        if sa > 0 and ss > 0:
            g["amb_z"], g["spec_z"] = (g.amb - g.amb.mean()) / sa, g.spec / ss
            g["r2"] = 1 - ss ** 2 / g[signal].var()
            out.append(g)
    return pd.concat(out)


# ------------------------------------------------------------------------------------------------- cross-validation (P3)
def cv(d: pd.DataFrame, models: dict[str, list[str]]) -> pd.DataFrame:
    """Blocked 5-fold CV of pooled proportional-odds models with person indicators; per-participant mean log-loss."""
    need = sorted({c for v in models.values() for c in v})
    a = d.dropna(subset=need).sort_values(["pid", "time"]).copy()
    a["fold"] = a.groupby("pid").cumcount() * 5 // a.groupby("pid").y.transform("size")
    dummies = pd.get_dummies(a.pid, prefix="p", drop_first=True, dtype=float)
    classes = np.array([-1, 0, 1])
    ll = {m: pd.Series(np.nan, index=a.index) for m in models}
    for f in range(5):
        tr, te = a.fold != f, a.fold == f
        for m, cols in models.items():
            X = pd.concat([a[cols].astype(float), dummies], axis=1)
            X = X.loc[:, X[tr].std() > 0]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fit = OrderedModel(a.y[tr], X[tr], distr="logit").fit(method="bfgs", disp=0, maxiter=1000)
            p = np.asarray(fit.model.predict(fit.params, exog=X[te]))
            idx = np.searchsorted(classes, a.y[te].to_numpy())
            ll[m][te] = -np.log(np.clip(p[np.arange(te.sum()), idx], 1e-6, 1))
    out = pd.DataFrame({m: s for m, s in ll.items()})
    out["pid"] = a.pid
    return out.groupby("pid").mean()


def equivalence(delta: pd.Series, margin: float = EQ) -> dict:
    rng = np.random.default_rng(SEED)
    x = delta.to_numpy(float)
    boot = x[rng.integers(0, len(x), (NBOOT, len(x)))].mean(1)
    lo90, hi90 = np.percentile(boot, [5, 95])
    lo95, hi95 = np.percentile(boot, [2.5, 97.5])
    return dict(est=float(x.mean()), lo90=float(lo90), hi90=float(hi90), lo=float(lo95), hi=float(hi95),
                equivalent=bool(lo90 > -margin and hi90 < margin), n_better=int((x < 0).sum()), k=len(x))


# ------------------------------------------------------------------------------------------------- run
def analyse(key: str) -> tuple[list[dict], list[dict], dict]:
    d = eligible(load(key))
    # deviation decided in blind mode (missingness only): a covariate missing in more than 40 % of the retained votes is
    # dropped, so that the adjusted models do not lose most of the data (B: wrist activity; E: room humidity)
    miss = {c: float(d[c].isna().mean()) for c in COVS[key]}
    cov = [c for c in COVS[key] if miss[c] <= MAX_MISS]
    rows, cvrows = [], []
    info = dict(dataset=key, n_raw=load(key).attrs["n_raw"], n_retained=len(load(key)), n=len(d), k=d.pid.nunique(),
                n_all=load(key).pid.nunique(), votes_min=int(d.groupby("pid").size().min()),
                votes_max=int(d.groupby("pid").size().max()),
                share_cooler=float((d.y == 1).mean()), share_warmer=float((d.y == -1).mean()),
                skin_sd_within=float(d.groupby("pid").skin.std().mean()), nb_sd_within=float(d.groupby("pid").nb.std().mean()),
                r_skin_nb=float(np.mean([np.corrcoef(g.skin, g.nb)[0, 1] for _, g in d.dropna(subset=["nb"]).groupby("pid")])),
                tnb_lo=float(d.nb.quantile(0.05)), tnb_hi=float(d.nb.quantile(0.95)))
    info.update({f"miss_{c}": m for c, m in miss.items()}, covariates="+".join(cov))
    if key == "E":
        info["troom_lo"], info["troom_hi"] = float(d.room.quantile(0.05)), float(d.room.quantile(0.95))
    # P1
    h = hier(d, ["skin"])
    rows.append(_row("P1 skin", key, h))
    # P2
    c = components(d, key)
    info["r2_median"] = float(c.groupby("pid").r2.first().median())
    h = hier(c, ["amb_z", "spec_z"] + cov)
    rows += [_row("P2 ambient component", key, h, 0), _row("P2 skin-specific component", key, h, 1),
             _row("P2 difference ambient - skin-specific", key, h, draws=h["mu"][:, 0] - h["mu"][:, 1])]
    if key == "E":                                                     # descriptive: ambient = near-body only (all surveys)
        cn = components(d, "B")
        hb = hier(cn, ["amb_z", "spec_z"] + cov)
        rows.append(_row("P2 difference, ambient = near-body only", key, hb, draws=hb["mu"][:, 0] - hb["mu"][:, 1]))
        info["p2_n_nb_only"] = len(cn)
    info["p2_n"], info["p2_k"] = len(c), c.pid.nunique()
    hs = hier(c, ["amb_z", "spec_z"])                                  # sensitivity e
    rows.append(_row("sens e: P2 difference without covariates", key, hs, draws=hs["mu"][:, 0] - hs["mu"][:, 1]))
    hn = hier(d, ["skin"] + AMBIENT[key] + cov)                        # descriptive: skin slope with ambient temperature(s)
    rows.append(_row("skin | ambient + covariates (per degC)", key, hn, 0))
    # P3 and S2
    models = {"nb": cov + ["nb"], "skin": cov + ["skin"], "nb+skin": cov + ["nb", "skin"], "covariates": cov}
    ll = cv(d, models)
    ll.to_csv(TAB / f"{PREFIX}{key}_cv.tsv", sep="\t", float_format="%.6g")
    cvrows.append(dict(dataset=key, analysis="P3 skin minus near-body", **equivalence(ll["skin"] - ll["nb"])))
    cvrows.append(dict(dataset=key, analysis="S2 near-body+skin minus near-body", **equivalence(ll["nb+skin"] - ll["nb"])))
    cvrows.append(dict(dataset=key, analysis="near-body minus covariates only", **equivalence(ll["nb"] - ll["covariates"])))
    cvrows.append(dict(dataset=key, analysis="skin minus covariates only", **equivalence(ll["skin"] - ll["covariates"])))
    if key == "E":                                                     # descriptive ladder on surveys with a room sensor
        lr = cv(d, {"room": cov + ["room"], "room+nb": cov + ["room", "nb"], "room+nb+skin": cov + ["room", "nb", "skin"],
                    "room+skin": cov + ["room", "skin"]})
        lr.to_csv(TAB / f"{PREFIX}{key}_cv_room.tsv", sep="\t", float_format="%.6g")
        cvrows.append(dict(dataset=key, analysis="room+near-body minus room", **equivalence(lr["room+nb"] - lr["room"])))
        cvrows.append(dict(dataset=key, analysis="room+skin minus room", **equivalence(lr["room+skin"] - lr["room"])))
        cvrows.append(dict(dataset=key, analysis="room+near-body+skin minus room+near-body",
                           **equivalence(lr["room+nb+skin"] - lr["room+nb"])))
    for m in models:
        info[f"ll_{m}"] = float(ll[m].mean())
    # S1 cool side
    nw = (d[d.y == -1].groupby("pid").size() >= 5).sum()
    info["s1_participants_warmer5"] = int(nw)
    if nw >= 10:
        h = hier(d, ["skin"], binary="warmer")
        rows.append(_row("S1 prefer warmer on skin", key, h))
    # S3 ankle (B)
    if key == "B":
        h = hier(d, ["ankle"])
        rows.append(_row("S3 P1 ankle", key, h))
        ca = components(d, key, "ankle")
        h = hier(ca, ["amb_z", "spec_z"] + cov)
        rows += [_row("S3 P2 ankle ambient component", key, h, 0), _row("S3 P2 ankle skin-specific component", key, h, 1),
                 _row("S3 P2 ankle difference", key, h, draws=h["mu"][:, 0] - h["mu"][:, 1])]
        # S4 thermal sensation
        s = d.dropna(subset=["sens", "skin", "nb"]).copy()
        for t in ("skin", "nb"):
            s[t + "_c"] = s[t] - s.groupby("pid")[t].transform("mean")
        for name, f, re in (("S4 sensation on skin", "sens ~ skin_c", "~skin_c"),
                            ("S4 sensation on skin | near-body", "sens ~ skin_c + nb_c", "~skin_c")):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = smf.mixedlm(f, s, groups=s.pid, re_formula=re).fit(reml=True)
            ci = m.conf_int().loc["skin_c"]
            rows.append(dict(dataset=key, analysis=name, est=float(m.params["skin_c"]), lo=float(ci[0]), hi=float(ci[1]),
                             p=float(m.pvalues["skin_c"]), n=len(s), k=s.pid.nunique()))
    # sensitivity analyses a, b, c, d, f, g
    parts = {p: g for p, g in d.groupby("pid") if len(g) >= 50 and (g.y.value_counts() >= 10).sum() >= 2}
    sl = []
    for p, g in parts.items():
        try:
            m = _ordinal(g, ["skin"])
            sl.append((float(m.params["skin"]), float(m.bse["skin"])))
        except Exception:                                              # noqa: BLE001
            continue
    if len(sl) >= 3:
        mm = meta([s[0] for s in sl], [s[1] for s in sl])
        rows.append(dict(dataset=key, analysis="sens a: two-stage P1", est=mm["est"], lo=mm["lo"], hi=mm["hi"], p=mm["p"],
                         k=mm["k"], n_pos=mm["n_pos"], tau=mm["tau"]))
    if key == "B":
        rows.append(_row("sens b: P1 15-min means", key, hier(eligible(load(key, window=15)), ["skin"])))
    rows.append(_row("sens c: P1 incl. outdoor votes", key, hier(eligible(load(key, outdoor=True)), ["skin"])))
    rows.append(_row("sens d: P1 binary cooler", key, hier(d, ["skin"], binary="cooler")))
    rows.append(_row("sens f: P1 priors x2", key, hier(d, ["skin"], prior=2.0)))
    hf = hier(c, ["amb_z", "spec_z"] + cov, prior=2.0)
    rows.append(_row("sens f: P2 difference priors x2", key, hf, draws=hf["mu"][:, 0] - hf["mu"][:, 1]))
    # g: per-participant CV (participants with >= 50 votes)
    gd = []
    for p, g in d.groupby("pid"):
        g = g.dropna(subset=cov + ["nb", "skin"]).sort_values("time").reset_index(drop=True)
        if len(g) < 50 or g.y.nunique() < 2:
            continue
        fold = np.minimum(np.arange(len(g)) * 5 // len(g), 4)
        cl = np.sort(g.y.unique())
        tot, used = {"nb": 0.0, "skin": 0.0}, 0
        for f in range(5):
            tr, te = g[fold != f], g[fold == f]
            if set(tr.y.unique()) != set(cl):
                continue
            try:
                res = {}
                for m_, cols in (("nb", cov + ["nb"]), ("skin", cov + ["skin"])):
                    cols = [x for x in cols if tr[x].std() > 0]
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        fit = _ordinal(tr, cols)
                    if len(cl) == 2:
                        import statsmodels.api as sm
                        pb = np.asarray(fit.predict(sm.add_constant(te[cols].astype(float), has_constant="add")))
                        pr = np.column_stack([1 - pb, pb])
                    else:
                        pr = np.asarray(fit.model.predict(fit.params, exog=te[cols].astype(float)))
                    idx = np.searchsorted(cl, te.y.values)
                    res[m_] = -np.log(np.clip(pr[np.arange(len(te)), idx], 1e-6, 1)).sum()
            except Exception:                                          # noqa: BLE001
                continue
            for m_ in res:
                tot[m_] += res[m_]
            used += len(te)
        if used:
            gd.append(dict(pid=p, delta=(tot["skin"] - tot["nb"]) / used))
    if len(gd) >= 3:
        cvrows.append(dict(dataset=key, analysis="sens g: P3 per-participant models",
                           **equivalence(pd.DataFrame(gd).set_index("pid").delta)))
    return rows, cvrows, info


def run() -> None:
    rows, cvrows, info = [], [], []
    for key in ("B", "E"):
        r, c, i = analyse(key)
        rows += r
        cvrows += c
        info.append(i)
    pd.DataFrame(rows).to_csv(TAB / f"{PREFIX}tests.tsv", sep="\t", index=False, float_format="%.6g")
    pd.DataFrame(cvrows).to_csv(TAB / f"{PREFIX}cv.tsv", sep="\t", index=False, float_format="%.6g")
    pd.DataFrame(info).to_csv(TAB / f"{PREFIX}info.tsv", sep="\t", index=False, float_format="%.6g")


if __name__ == "__main__":
    run()
