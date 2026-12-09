"""Pre-specified replication (REPLICATION_PLAN.md) in the public longitudinal dataset of Tartarini et al. (2022):
20 adults, about 6 months, smartwatch thermal-preference surveys with wrist skin temperature, heart rate and the
environment near the participant.

Only ``df_cozie_env.csv`` is read (no pickles). Blind mode (the default) permutes the outcome ``thermal`` within
participants so that the code can be written and checked without seeing any result; ``SYNAPSE_REPLICATION_UNBLIND=1`` runs
the frozen code on the true outcome. Tables are written to ``TAB`` with the prefix ``rep_`` (``repblind_`` in blind mode).
"""
from __future__ import annotations

import hashlib
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import optimize, stats
from statsmodels.miscmodels.ordinal_model import OrderedModel

from .common import CACHE, SEED, TAB, signflip_p

FILE = CACHE / "external" / "dorn" / "df_cozie_env.csv"
SHA256 = "fc9b128de252903f8a06a1b1dddd8acc9841b00862ddc4a28b00db4f9868534c"
UNBLIND = os.environ.get("SYNAPSE_REPLICATION_UNBLIND") == "1"
PREFIX = "rep_" if UNBLIND else "repblind_"
MIN_N, MIN_CAT = 100, 10
EQ_BOUND = 0.18                                                       # H5 equivalence bound (log-odds)
N_BOOT = int(os.environ.get("SYNAPSE_REP_NBOOT", 2000))


# ------------------------------------------------------------------------------------------------- data
def raw() -> pd.DataFrame:
    h = hashlib.sha256(FILE.read_bytes()).hexdigest()
    if h != SHA256:
        raise RuntimeError("replication dataset differs from the file the plan was written for")
    d = pd.read_csv(FILE)
    d["time"] = pd.to_datetime(d["time"], utc=True, errors="coerce")
    d = d.dropna(subset=["time", "userid"]).sort_values(["userid", "time"]).reset_index(drop=True)
    first = d.groupby("userid").time.transform("min")
    d["day"] = (d.time - first).dt.total_seconds() / 86400
    if not UNBLIND:                                                    # blind mode: outcome permuted within participants
        rng = np.random.default_rng(SEED)
        d["thermal"] = d.groupby("userid").thermal.transform(lambda s: rng.permutation(s.values))
    return d


def prepared(exclusions: bool = True) -> pd.DataFrame:
    """Plan section 3. ``exclusions=False`` keeps only the indoor criterion (sensitivity c)."""
    d = raw()
    n0 = len(d)
    # the shared file stores the survey answers as labels (the plan quotes the numeric codes of the source code)
    keep = d.indoorOutdoor == "Indoor"
    if exclusions:
        keep &= (d.change == "No") & (d.met != "exercising") & (d.responseSpeed >= 3.2) & (d["t-nb"] < d["t-skin"] + 1)
    keep &= d[["t-skin", "t-env", "rh-env", "thermal"]].notna().all(axis=1) & d["t-skin"].between(25, 38)
    d = d[keep].copy()
    d["y"] = d.thermal.map({"Warmer": -1, "No Change": 0, "Cooler": 1})
    d = d.dropna(subset=["y"])
    d["y"] = d.y.astype(int)
    d["cooler"] = (d.y == 1).astype(int)
    local = d.time.dt.tz_convert("Asia/Singapore")
    hour = local.dt.hour + local.dt.minute / 60
    d["hs"], d["hc"] = np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24)
    d["air"] = (d["air-vel"] == "Yes").astype(float)                 # perceived air movement; missing = not reported
    d["clo"] = d.clothing.map({"Very light": 0.0, "Light": 1.0, "Medium": 2.0, "Heavy": 3.0})
    d = d.dropna(subset=["clo", "met"])
    d["met_sit"], d["met_stand"] = (d.met == "sitting").astype(float), (d.met == "standing").astype(float)
    d["grad"] = d["t-skin"] - d["t-nb"]
    d["noise10"] = d.Noise / 10
    d["light2"] = np.log2(d.Light.clip(lower=0) + 1)
    d.attrs["n_raw"] = n0
    return d.rename(columns={"t-skin": "tskin", "t-env": "tenv", "rh-env": "rhenv", "t-nb": "tnb"})


def eligible(d: pd.DataFrame, extra: list[str] | None = None) -> dict[str, pd.DataFrame]:
    out = {}
    for u, g in d.groupby("userid"):
        if extra:
            g = g.dropna(subset=extra)
        counts = g.y.value_counts()
        if len(g) >= MIN_N and (counts >= MIN_CAT).sum() >= 2:
            out[str(u)] = g[g.y.isin(counts[counts >= MIN_CAT].index)] if (counts < MIN_CAT).any() and False else g
    return out


# ------------------------------------------------------------------------------------------------- models
def _ordinal(g: pd.DataFrame, cols: list[str]):
    """Proportional-odds model of y on the columns; binary logit if the participant uses two categories."""
    X = g[cols].astype(float)
    X = X.loc[:, X.std() > 0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if g.y.nunique() == 2:
            yb = (g.y == g.y.max()).astype(int)
            m = sm.Logit(yb, sm.add_constant(X)).fit(disp=0, maxiter=200)
        else:
            m = OrderedModel(g.y, X, distr="logit").fit(method="bfgs", disp=0, maxiter=500)
    return m


def slopes(parts: dict[str, pd.DataFrame], target: str, covars: list[str] | None = None) -> pd.DataFrame:
    rows = []
    for u, g in parts.items():
        cols = [target] + (covars or [])
        try:
            m = _ordinal(g, cols)
            if target not in m.params.index:
                continue
            rows.append(dict(userid=u, b=float(m.params[target]), se=float(m.bse[target]), n=len(g),
                             categories=int(g.y.nunique())))
        except Exception as e:                                         # noqa: BLE001
            rows.append(dict(userid=u, b=np.nan, se=np.nan, n=len(g), categories=int(g.y.nunique()), error=str(e)[:60]))
    return pd.DataFrame(rows)


def meta(b, se) -> dict:
    """Random-effects meta-analysis: REML tau^2, Hartung-Knapp interval, 95 % prediction interval."""
    b, se = np.asarray(b, float), np.asarray(se, float)
    ok = np.isfinite(b) & np.isfinite(se) & (se > 0)
    b, v = b[ok], se[ok] ** 2
    k = len(b)

    def nll(t2):
        w = 1 / (v + t2)
        mu = (w * b).sum() / w.sum()
        return 0.5 * (np.log(v + t2).sum() + np.log(w.sum()) + (w * (b - mu) ** 2).sum())

    t2 = optimize.minimize_scalar(nll, bounds=(0, max(10 * b.var(), 1e-8)), method="bounded").x
    w = 1 / (v + t2)
    mu = (w * b).sum() / w.sum()
    q = (w * (b - mu) ** 2).sum() / (k - 1)
    se_hk = np.sqrt(max(q, 1e-12) / w.sum())
    tq = stats.t.ppf(0.975, k - 1)
    pred = stats.t.ppf(0.975, k - 2) * np.sqrt(t2 + se_hk ** 2)
    return dict(k=k, est=mu, se=se_hk, lo=mu - tq * se_hk, hi=mu + tq * se_hk, p=float(2 * stats.t.sf(abs(mu / se_hk), k - 1)),
                tau=np.sqrt(t2), pred_lo=mu - pred, pred_hi=mu + pred, n_pos=int((b > 0).sum()),
                p_sign=float(stats.binomtest(int((b > 0).sum()), k, 0.5).pvalue),
                lo90=mu - stats.t.ppf(0.95, k - 1) * se_hk, hi90=mu + stats.t.ppf(0.95, k - 1) * se_hk)


COV = ["tenv", "rhenv", "clo", "met_sit", "met_stand", "air", "hs", "hc"]


def marginal(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Average change in the probability of preferring cooler per degC of wrist skin temperature (binary logit)."""
    rows = []
    for u, g in parts.items():
        if g.cooler.nunique() < 2 or g.cooler.sum() < MIN_CAT:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = sm.Logit(g.cooler, sm.add_constant(g[["tskin"]])).fit(disp=0)
        rows.append(dict(userid=u, ame=float(m.get_margeff().margeff[0]), b=float(m.params["tskin"]),
                         se=float(m.bse["tskin"]), share_cooler=float(g.cooler.mean())))
    return pd.DataFrame(rows)


def contextual(d: pd.DataFrame, users: list[str]) -> dict:
    """H2: within- and between-person slopes of y on wrist skin temperature in a linear mixed model; the contextual
    effect (between - within) with a participant bootstrap."""
    d = d[d.userid.astype(str).isin(users)].copy()
    d["u"] = d.userid.astype(str)

    def fit(x):
        x = x.copy()
        x["tb"] = x.groupby("g").tskin.transform("mean")
        x["tw"] = x.tskin - x.tb
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = smf.mixedlm("y ~ tw + tb", x, groups="g", re_formula="~tw").fit(method="lbfgs", reml=True)
        return float(m.params["tw"]), float(m.params["tb"])

    d["g"] = d.u
    bw, bb = fit(d)
    rng = np.random.default_rng(SEED)
    ids = np.array(users)
    by = {u: g for u, g in d.groupby("u")}
    boot = []
    for _ in range(N_BOOT):
        s = rng.choice(ids, len(ids))
        x = pd.concat([by[u].assign(g=f"{i}") for i, u in enumerate(s)])
        try:
            boot.append(fit(x))
        except Exception:                                              # noqa: BLE001
            continue
    boot = np.array(boot)
    diff = boot[:, 1] - boot[:, 0]
    p = 2 * min((diff <= 0).mean(), (diff >= 0).mean())
    return dict(b_within=bw, b_between=bb, contextual=bb - bw, lo=float(np.quantile(diff, 0.025)),
                hi=float(np.quantile(diff, 0.975)), p=float(min(1.0, max(p, 1 / len(diff)))), n_boot=len(diff),
                within_lo=float(np.quantile(boot[:, 0], 0.025)), within_hi=float(np.quantile(boot[:, 0], 0.975)),
                between_lo=float(np.quantile(boot[:, 1], 0.025)), between_hi=float(np.quantile(boot[:, 1], 0.975)))


def _probs(m, g, cols, classes):
    X = g[cols].astype(float)
    if isinstance(m.model, OrderedModel):
        p = np.asarray(m.model.predict(m.params, exog=X[m.model.exog_names[:X.shape[1]]] if False else X[list(m.params.index[:len(m.model.exog_names)])]))
        return p
    pb = np.asarray(m.predict(sm.add_constant(X, has_constant="add")[m.params.index]))
    return np.column_stack([1 - pb, pb])


def cross_validated(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """H3: 5-fold cross-validation blocked in time; log-loss of the ordinal model with the environmental and self-report
    predictors, and of the same model plus wrist skin temperature."""
    rows = []
    for u, g in parts.items():
        g = g.sort_values("time").reset_index(drop=True)
        classes = np.sort(g.y.unique())
        fold = np.minimum((np.arange(len(g)) * 5) // len(g), 4)
        ll = {"base": [], "skin": []}
        used = 0
        for f in range(5):
            tr, te = g[fold != f], g[fold == f]
            if set(tr.y.unique()) != set(classes) or len(te) < 5:
                continue
            try:
                res = {}
                for name, cols in (("base", COV), ("skin", ["tskin"] + COV)):
                    cols = [c for c in cols if tr[c].std() > 0]
                    m = _ordinal(tr, cols)
                    if g.y.nunique() == 2:
                        pb = np.asarray(m.predict(sm.add_constant(te[cols].astype(float), has_constant="add")))
                        p = np.column_stack([1 - pb, pb])
                    else:
                        p = np.asarray(m.model.predict(m.params, exog=te[cols].astype(float)))
                    idx = np.searchsorted(classes, te.y.values)
                    res[name] = -np.log(np.clip(p[np.arange(len(te)), idx], 1e-6, 1)).sum()
                for k_ in res:
                    ll[k_].append(res[k_])
                used += len(te)
            except Exception:                                          # noqa: BLE001
                continue
        if used:
            rows.append(dict(userid=u, n_test=used, logloss_base=sum(ll["base"]) / used, logloss_skin=sum(ll["skin"]) / used))
    out = pd.DataFrame(rows)
    out["delta"] = out.logloss_skin - out.logloss_base
    return out


def first_exposure(d: pd.DataFrame, first=(0, 7), later=(7, 28), col: str = "heartRate") -> pd.DataFrame:
    """H4: heart rate at the surveys of the first days of participation against the following weeks, per participant,
    adjusted for activity, hour of day and air temperature."""
    rows = []
    for u, g in d.dropna(subset=[col]).groupby("userid"):
        g = g[(g.day >= first[0]) & (g.day < later[1])].copy()
        g["first"] = (g.day < first[1]).astype(float)
        if g["first"].sum() < 10 or (1 - g["first"]).sum() < 10:
            continue
        X = g[["first", "met_sit", "met_stand", "hs", "hc", "tenv"]].astype(float)
        X = sm.add_constant(X.loc[:, X.std() > 0])
        if "first" not in X:
            continue
        m = sm.OLS(g[col].astype(float), X).fit()
        rows.append(dict(userid=str(u), b=float(m.params["first"]), se=float(m.bse["first"]), n_first=int(g["first"].sum()),
                         n_later=int((1 - g["first"]).sum())))
    return pd.DataFrame(rows)


def resting_hr(first=(0, 7), later=(7, 28)) -> pd.DataFrame:
    """Sensitivity f: Fitbit daily resting heart rate, mean of the first days minus the following weeks."""
    d = raw().dropna(subset=["restingHR"])
    d["d"] = np.floor(d.day)
    daily = d.groupby(["userid", "d"]).restingHR.mean().reset_index()
    rows = []
    for u, g in daily.groupby("userid"):
        a, b_ = g[g.d < first[1]].restingHR, g[(g.d >= later[0]) & (g.d < later[1])].restingHR
        if len(a) >= 3 and len(b_) >= 5:
            rows.append(dict(userid=str(u), diff=float(a.mean() - b_.mean()), n_first=len(a), n_later=len(b_)))
    return pd.DataFrame(rows)


def by_activity(d: pd.DataFrame) -> pd.DataFrame:
    """Descriptive: wrist skin temperature and heart rate by self-reported activity, per participant (centred)."""
    rows = []
    for var in ("tskin", "heartRate"):
        x = d.dropna(subset=[var]).copy()
        x["c"] = x[var] - x.groupby("userid")[var].transform("mean")
        p = x.pivot_table(index="userid", columns="met", values="c")
        for a, b_, lab in (("standing", "sitting", "standing - sitting"), ("sitting", "resting", "sitting - resting")):
            if a in p and b_ in p:
                dd = (p[a] - p[b_]).dropna()
                rows.append(dict(variable=var, contrast=lab, mean=float(dd.mean()), n=len(dd), n_pos=int((dd > 0).sum()),
                                 p=float(signflip_p(dd.values)) if 2 <= len(dd) <= 22 else np.nan))
    return pd.DataFrame(rows)


def holm(p: dict[str, float]) -> dict[str, float]:
    items = sorted(p.items(), key=lambda kv: kv[1])
    out, run = {}, 0.0
    for i, (k, v) in enumerate(items):
        run = max(run, min(1.0, (len(items) - i) * v))
        out[k] = run
    return out


# ------------------------------------------------------------------------------------------------- run
def run() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    d = prepared()
    parts = eligible(d)
    users = list(parts)
    rows, pvals = [], {}
    flow = dict(n_raw=d.attrs["n_raw"], n_retained=len(d), n_participants_all=int(d.userid.nunique()),
                n_participants=len(parts), n_votes=int(sum(len(g) for g in parts.values())),
                votes_min=int(min(len(g) for g in parts.values())), votes_max=int(max(len(g) for g in parts.values())),
                share_cooler=float(np.mean([g.cooler.mean() for g in parts.values()])),
                share_warmer=float(np.mean([(g.y == -1).mean() for g in parts.values()])),
                tskin_mean=float(d.tskin.mean()), tskin_sd_within=float((d.tskin - d.groupby("userid").tskin.transform("mean")).std()),
                tenv_mean=float(d.tenv.mean()), tenv_p5=float(d.tenv.quantile(0.05)), tenv_p95=float(d.tenv.quantile(0.95)),
                unblinded=int(UNBLIND))
    pd.DataFrame([flow]).to_csv(TAB / f"{PREFIX}flow.tsv", sep="\t", index=False, float_format="%.6g")

    # H1
    s1 = slopes(parts, "tskin")
    s1.to_csv(TAB / f"{PREFIX}h1_slopes.tsv", sep="\t", index=False, float_format="%.6g")
    m1 = meta(s1.b, s1.se)
    rows.append(dict(test="H1", term="tskin", **m1))
    me = marginal(parts)
    me.to_csv(TAB / f"{PREFIX}h1_marginal.tsv", sep="\t", index=False, float_format="%.6g")
    # H1b
    s1b = slopes(parts, "tskin", COV)
    s1b.to_csv(TAB / f"{PREFIX}h1b_slopes.tsv", sep="\t", index=False, float_format="%.6g")
    m1b = meta(s1b.b, s1b.se)
    rows.append(dict(test="H1b", term="tskin | environment", **m1b))
    pvals["H1b"] = m1b["p"]
    # H2
    c = contextual(d, users)
    pd.DataFrame([c]).to_csv(TAB / f"{PREFIX}h2_contextual.tsv", sep="\t", index=False, float_format="%.6g")
    pvals["H2"] = c["p"]
    # H3
    cv = cross_validated(parts)
    cv.to_csv(TAB / f"{PREFIX}h3_cv.tsv", sep="\t", index=False, float_format="%.6g")
    n_better = int((cv.delta < 0).sum())
    p_sign = float(stats.binomtest(n_better, len(cv), 0.5).pvalue)
    p_flip = float(signflip_p(cv.delta.values)) if len(cv) <= 22 else float(stats.wilcoxon(cv.delta).pvalue)
    pd.DataFrame([dict(k=len(cv), n_better=n_better, mean_delta=float(cv.delta.mean()), p_sign=p_sign, p_signflip=p_flip)]
                 ).to_csv(TAB / f"{PREFIX}h3_summary.tsv", sep="\t", index=False, float_format="%.6g")
    pvals["H3"] = max(p_sign, p_flip)                                  # both criteria must hold
    # H4
    f4 = first_exposure(d)
    f4.to_csv(TAB / f"{PREFIX}h4_slopes.tsv", sep="\t", index=False, float_format="%.6g")
    m4 = meta(f4.b, f4.se)
    rows.append(dict(test="H4", term="first 7 days vs days 8-28 (bpm)", **m4))
    pvals["H4"] = m4["p"]
    # H5
    h5p = []
    for target, lab in (("noise10", "sound level per 10 dB"), ("light2", "illuminance per doubling")):
        pp = eligible(d, [target])
        if len(pp) >= 10:
            s5 = slopes(pp, target, ["tskin"] + COV)
            s5.to_csv(TAB / f"{PREFIX}h5_{target}.tsv", sep="\t", index=False, float_format="%.6g")
            m5 = meta(s5.b, s5.se)
            # two one-sided tests against +-EQ_BOUND
            t_lo = (m5["est"] + EQ_BOUND) / m5["se"]
            t_hi = (m5["est"] - EQ_BOUND) / m5["se"]
            p_tost = float(max(stats.t.sf(t_lo, m5["k"] - 1), stats.t.cdf(t_hi, m5["k"] - 1)))
            rows.append(dict(test="H5", term=lab, **m5, p_tost=p_tost))
            h5p.append(p_tost)
    if h5p:
        pvals["H5"] = max(h5p)
    adj = holm(pvals)
    res = pd.DataFrame(rows)
    res.to_csv(TAB / f"{PREFIX}tests.tsv", sep="\t", index=False, float_format="%.6g")
    pd.DataFrame([dict(test=k, p=pvals[k], p_holm=adj[k]) for k in pvals]).to_csv(
        TAB / f"{PREFIX}secondary.tsv", sep="\t", index=False, float_format="%.6g")

    # sensitivity analyses
    sens = []
    sb = marginal(parts)
    sens.append(dict(analysis="a: binary cooler vs not", **meta(sb.b, sb.se)))
    sg = slopes(parts, "grad")
    sens.append(dict(analysis="b: skin - near-body gradient", **meta(sg.b, sg.se)))
    d0 = prepared(exclusions=False)
    s0 = slopes(eligible(d0), "tskin")
    sens.append(dict(analysis="c: indoor surveys without further exclusions", **meta(s0.b, s0.se)))
    for loc, g in d.groupby("location"):
        pl = eligible(g)
        if len(pl) >= 5:
            sl = slopes(pl, "tskin")
            sens.append(dict(analysis=f"d: location {loc}", **meta(sl.b, sl.se)))
    loo = [meta(s1.b[s1.userid != u], s1.se[s1.userid != u])["est"] for u in s1.userid]
    sens.append(dict(analysis="e: leave one participant out (range of pooled slope)", est=np.nan, lo=min(loo), hi=max(loo),
                     k=len(loo)))
    f14 = first_exposure(d, (0, 14), (14, 42))
    if len(f14) >= 3:
        sens.append(dict(analysis="f: heart rate, first 14 days vs days 15-42", **meta(f14.b, f14.se)))
    rh = resting_hr()
    if len(rh) >= 3:
        sens.append(dict(analysis="f: resting heart rate, first 7 days vs days 8-28", est=float(rh["diff"].mean()),
                         k=len(rh), n_pos=int((rh["diff"] > 0).sum()),
                         p=float(signflip_p(rh["diff"].values)) if len(rh) <= 22 else np.nan))
        rh.to_csv(TAB / f"{PREFIX}resting_hr.tsv", sep="\t", index=False, float_format="%.6g")
    pd.DataFrame(sens).to_csv(TAB / f"{PREFIX}sensitivity.tsv", sep="\t", index=False, float_format="%.6g")

    # descriptive
    sh = slopes({u: g.dropna(subset=["heartRate"]) for u, g in parts.items()}, "heartRate")
    pd.DataFrame([dict(term="heart rate (per bpm), descriptive", **meta(sh.b, sh.se))]).to_csv(
        TAB / f"{PREFIX}descriptive_hr.tsv", sep="\t", index=False, float_format="%.6g")
    by_activity(d).to_csv(TAB / f"{PREFIX}activity.tsv", sep="\t", index=False, float_format="%.6g")
    # binned curves for figures: share preferring cooler by within-person skin temperature
    x = pd.concat(parts.values()).copy()
    x["tw"] = x.tskin - x.groupby("userid").tskin.transform("mean")
    x["bin"] = pd.cut(x.tw, np.arange(-4.5, 4.51, 1.0))
    cur = x.groupby(["userid", "bin"], observed=True).agg(cooler=("cooler", "mean"), warmer=("y", lambda s: (s == -1).mean()),
                                                           n=("y", "size")).reset_index()
    cur["mid"] = cur.bin.apply(lambda b: b.mid).astype(float)
    cur.drop(columns="bin").to_csv(TAB / f"{PREFIX}curve.tsv", sep="\t", index=False, float_format="%.6g")
    pm = x.groupby("userid").agg(tskin=("tskin", "mean"), y=("y", "mean"), cooler=("cooler", "mean"), n=("y", "size"))
    pm.to_csv(TAB / f"{PREFIX}person_means.tsv", sep="\t", float_format="%.6g")
