"""Exploratory analyses added after the third review round: what the ambient/skin-specific decomposition of P2 can and
cannot discriminate (not in any plan; the frozen ``validation.py`` is only imported, never changed).

1. ``per_degree``: slopes of the two components per degree Celsius (not per within-person SD). If preference depends on
   wrist skin temperature as such (physiology or the air at the hand), the two per-degree slopes are equal; if it depends
   only on the air temperature measured by the near-body sensor(s), the skin-specific slope is zero. The ratio
   skin-specific / ambient therefore locates each dataset between the two cases.
2. ``simulate``: the per-SD comparison prescribed by P2 under two generating models with the observed predictors kept
   fixed and only the votes simulated: (S) preference depends on wrist skin temperature only; (N) preference depends on the
   ambient component only. Per-participant proportional-odds fits (two-stage, as the estimator of field test 1) are pooled
   by random-effects meta-analysis; the observed two-stage difference is computed the same way.
Tables: ``dx_per_degree.tsv``, ``dx_null.tsv``.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from .common import SEED, TAB
from .replication import COV, _ordinal, eligible, meta, prepared

N_SIM = 300


def _datasets() -> dict[str, tuple[pd.DataFrame, list[str]]]:
    from . import validation as v
    from .field_explore import as_validation
    d = as_validation(eligible(prepared())).dropna(subset=["nb"])
    out = {"D": (v.components(d, "D"), [c for c in COV if c != "tenv"])}
    for key in ("B", "E"):
        x = v.eligible(v.load(key))
        cov = [c for c in v.COVS[key] if x[c].isna().mean() <= v.MAX_MISS]
        out[key] = (v.components(x, "B"), cov)                          # ambient = near-body only, all votes
    return out


def per_degree() -> pd.DataFrame:
    from . import validation as v
    rows = []
    for ds, (c, cov) in _datasets().items():
        h = v.hier(c, ["amb", "spec"] + cov)
        a, s = h["mu"][:, 0], h["mu"][:, 1]
        ratio = s / a
        for name, x in (("ambient per degC", a), ("skin-specific per degC", s), ("ratio skin-specific / ambient", ratio),
                        ("difference ambient - skin-specific per degC", a - s)):
            rows.append(dict(dataset=ds, analysis=name, est=float(np.median(x)), lo=float(np.percentile(x, 2.5)),
                             hi=float(np.percentile(x, 97.5)), n=h["n"], k=h["k"], rhat=h["rhat"], div=h["div"]))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "dx_per_degree.tsv", sep="\t", index=False, float_format="%.5g")
    return out


def _two_stage(c: pd.DataFrame, y: np.ndarray, cov: list[str]) -> tuple[float, float, float]:
    c = c.assign(y=y)
    ba, sa, bs, ss = [], [], [], []
    for _, g in c.groupby("pid"):
        if g.y.nunique() < 2 or (g.y.value_counts() >= 5).sum() < 2:
            continue
        cols = [x for x in ["amb_z", "spec_z"] + cov if g[x].std() > 0]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = _ordinal(g, cols)
            ba.append(m.params["amb_z"]); sa.append(m.bse["amb_z"])
            bs.append(m.params["spec_z"]); ss.append(m.bse["spec_z"])
        except Exception:                                              # noqa: BLE001
            continue
    a, s = meta(ba, sa), meta(bs, ss)
    return a["est"], s["est"], a["est"] - s["est"]


def _driver(c: pd.DataFrame, model: str, rng) -> np.ndarray:
    """Person-centred driver of the votes under a generating model. S: wrist skin temperature; N: ambient component (the
    air temperature at the person as measured); A: a latent true air temperature that both the skin sensor and the
    near-body sensor measure with independent noise (no physiology), drawn from its conditional distribution given the two
    observed signals (variances from each person's moments: var(A) = cov(skin, near-body))."""
    out = np.empty(len(c))
    for _, g in c.groupby("pid"):
        idx = c.index.get_indexer(g.index)
        if model == "S":
            x = g.skin.to_numpy() - g.skin.mean()
        elif model == "N":
            x = g.amb.to_numpy() - g.amb.mean()
        else:
            sk, nb = g.skin.to_numpy() - g.skin.mean(), g.nb.to_numpy() - g.nb.mean()
            va = max(np.cov(sk, nb)[0, 1], 0.05 * sk.var())
            vs, vn = max(sk.var() - va, 1e-3), max(nb.var() - va, 1e-3)
            prec = 1 / va + 1 / vs + 1 / vn
            x = (sk / vs + nb / vn) / prec
            if model == "A":
                x = x + rng.normal(0, np.sqrt(1 / prec), len(g))
        out[idx] = x
    return out


def _simulate_votes(c: pd.DataFrame, x: np.ndarray, beta: float, tau: float, rng) -> np.ndarray:
    """Votes from a proportional-odds model on the driver x with person-specific slopes beta_i ~ N(beta, tau^2);
    thresholds match each person's observed category shares."""
    y = np.empty(len(c), int)
    for _, g in c.groupby("pid"):
        idx = c.index.get_indexer(g.index)
        b = beta + tau * rng.normal()
        lat = b * x[idx] / x[idx].std() + rng.logistic(size=len(g))          # b is per SD of the driver
        shares = g.y.value_counts(normalize=True).reindex([-1, 0, 1], fill_value=0).cumsum().to_numpy()[:2]
        cut = np.quantile(lat, np.clip(shares, 1e-9, 1 - 1e-9))
        y[idx] = np.where(lat <= cut[0], -1, np.where(lat <= cut[1], 0, 1))
    return y


def _replicate(args):
    c, cov, model, beta, tau, seed = args
    rng = np.random.default_rng(seed)
    x = _driver(c, model, rng)
    return _two_stage(c, _simulate_votes(c, x, beta, tau, rng), cov)


MODELS = {"S": "S: wrist skin temperature only", "N": "N: measured air at the person only",
          "A": "A: true air, measured with noise by both sensors"}


def _calibrate(c: pd.DataFrame, model: str) -> tuple[float, float]:
    """Best-fitting version of a generating model: pooled per-SD slope (and between-person SD) of the observed votes on the
    model's driver (for A, its conditional mean given the two observed signals)."""
    rng = np.random.default_rng(SEED)
    x = _driver(c, model if model != "A" else "A0", rng)
    sl = []
    for _, g in c.assign(_x=x).groupby("pid"):
        if g.y.nunique() < 2 or g._x.std() == 0:
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = _ordinal(g.assign(_x=g._x / g._x.std()), ["_x"])
            sl.append((m.params["_x"], m.bse["_x"]))
        except Exception:                                              # noqa: BLE001
            continue
    mm = meta([x_[0] for x_ in sl], [x_[1] for x_ in sl])
    return mm["est"], mm["tau"]


def simulate() -> pd.DataFrame:
    """Each generating model uses its own best-fitting slope and between-person SD (``_calibrate``)."""
    from concurrent.futures import ProcessPoolExecutor
    rows, draws = [], {}
    for ds, (c, cov) in _datasets().items():
        c = c.dropna(subset=cov).reset_index(drop=True)                 # statsmodels does not drop missing rows itself
        obs = _two_stage(c, c.y.to_numpy(), cov)
        draws[f"{ds}_observed"] = np.array([obs[2]])
        rows.append(dict(dataset=ds, model="observed", amb=obs[0], spec=obs[1], diff=obs[2], diff_lo=np.nan, diff_hi=np.nan))
        for key, label in MODELS.items():
            beta, tau = _calibrate(c, key)
            jobs = [(c, cov, key, beta, tau, SEED + 1000 * ord(key) + r) for r in range(N_SIM)]
            with ProcessPoolExecutor(max_workers=8) as ex:
                sims = np.array(list(ex.map(_replicate, jobs, chunksize=4)))
            draws[f"{ds}_{key}"] = sims[:, 2]
            rows.append(dict(dataset=ds, model=label, beta=beta, tau=tau, amb=np.median(sims[:, 0]),
                             spec=np.median(sims[:, 1]), diff=np.median(sims[:, 2]), diff_lo=np.percentile(sims[:, 2], 2.5),
                             diff_hi=np.percentile(sims[:, 2], 97.5), n_sim=len(sims)))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "dx_null.tsv", sep="\t", index=False, float_format="%.5g")
    np.savez(TAB / "dx_null_draws.npz", **draws)
    return out


def moments() -> pd.DataFrame:
    """Per-person moments behind model A: within-person SDs of the skin and near-body readings and each reading's dilution
    factor for the shared air temperature (var(A) / var(reading), with var(A) = cov(skin, near-body), floored as in
    _driver); medians over persons."""
    rows = []
    for ds, (c, _) in _datasets().items():
        per = []
        for _, g in c.groupby("pid"):
            sk, nb = g.skin.to_numpy() - g.skin.mean(), g.nb.to_numpy() - g.nb.mean()
            va = max(np.cov(sk, nb)[0, 1], 0.05 * sk.var())
            per.append((sk.std(ddof=1), nb.std(ddof=1), va / nb.var(), va / sk.var()))
        a = np.array(per)
        rows.append(dict(dataset=ds, k=len(a), sd_skin=np.median(a[:, 0]), sd_nb=np.median(a[:, 1]),
                         lam_nb=np.median(a[:, 2]), lam_skin=np.median(a[:, 3])))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "dx_moments.tsv", sep="\t", index=False, float_format="%.5g")
    return out


def run() -> None:
    per_degree()
    moments()
    simulate()


if __name__ == "__main__":
    run()
