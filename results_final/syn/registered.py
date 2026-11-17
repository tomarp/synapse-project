"""The registered, blind analysis of the average effects of lighting and soundscape (Paper 1, RQ1).

The registered pipeline (``registered_pipeline/``: the analysis plan committed as 7b7c552 and the pipeline frozen as
2174976 before unblinding, copied byte for byte from that commit and checked against ``registered_pipeline.sha256``
before every run) is run unchanged, on the true labels, as a separate process: its Bayesian models (PyMC, cached
posteriors) write
``results.tsv`` (all registered, sensitivity and secondary estimands), ``convergence.tsv``, ``deviations.tsv``,
``participant_effects_A1.tsv`` and ``room_by_condition.tsv`` to ``<cache>/registered/generated``. They are copied to the
shared tables as ``registered_*.tsv``; nothing in them is recomputed here, so the registered numbers are exactly those of
the frozen pipeline.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

from .common import BIDS, CACHE, HERE, TAB

REGISTERED = HERE / "registered_pipeline"
MANIFEST = HERE / "registered_pipeline.sha256"
OUT = CACHE / "registered"
FILES = ("results", "convergence", "deviations", "participant_effects_A1", "participant_effects_A2", "room_by_condition")


def _draws(model: str, results: pd.DataFrame, analysis: str) -> dict:
    """Posterior draws of a registered response-time model, from the pipeline's cache: the cached fit whose bL median
    matches the reported one (a model refitted with more draws leaves its shorter first fit in the cache)."""
    ref = results[(results.outcome == "A1") & (results.analysis == analysis) & (results.term == "bL")]["median"].iloc[0]
    for f in sorted((OUT / "cache").glob(f"{model}-*.npz")):
        z = np.load(f)
        if abs(100 * (np.exp(np.median(z["bL"])) - 1) - ref) < 0.01:
            return {k: z[k] for k in ("bL", "bS", "sdL", "sdS")}
    raise RuntimeError(f"no cached fit of {model} matches the reported estimate")


def summaries() -> pd.DataFrame:
    """How strongly the registered response-time posteriors argue against effects of a given size (no new model): for
    the primary model and for sensitivity analysis S6 (random intercept of the co-tested group)."""
    res = pd.read_csv(TAB / "registered_results.tsv", sep="\t")
    rows = []
    for analysis, model in (("primary", "A1-primary"), ("S6", "A1-S6")):
        z = _draws(model, res, analysis)
        rows += [dict(analysis=analysis, quantity="P(cool light faster by >= 2 %)", value=float((z["bL"] < np.log(0.98)).mean())),
                 dict(analysis=analysis, quantity="P(cool light faster)", value=float((z["bL"] < 0).mean())),
                 dict(analysis=analysis, quantity="P(|soundscape| < 4 %)", value=float((np.abs(z["bS"]) < np.log(1.04)).mean())),
                 dict(analysis=analysis, quantity="P(|soundscape| < 2 %)", value=float((np.abs(z["bS"]) < np.log(1.02)).mean())),
                 dict(analysis=analysis, quantity="P(|lighting| < 2 %)", value=float((np.abs(z["bL"]) < np.log(1.02)).mean()))]
    return pd.DataFrame(rows)


def verify() -> None:
    """The registered pipeline must be the frozen one: every file matches the manifest and no file was added."""
    want = dict(reversed(line.split(maxsplit=1)) for line in MANIFEST.read_text().splitlines())
    have = {f"./{p.relative_to(REGISTERED).as_posix()}": p for p in REGISTERED.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}
    if set(have) != set(want):
        raise RuntimeError(f"registered pipeline: files differ from the manifest: {sorted(set(have) ^ set(want))}")
    bad = [k for k, p in have.items() if hashlib.sha256(p.read_bytes()).hexdigest() != want[k]]
    if bad:
        raise RuntimeError(f"registered pipeline modified since the frozen commit: {bad}")


def run() -> None:
    verify()
    env = {**os.environ, "SYNAPSE_UNBLIND": "1", "SYNAPSE_RP_OUT": str(OUT), "SYNAPSE_BIDS_ROOT": str(BIDS)}
    subprocess.run([sys.executable, "-I", "-B", "run.py", "--no-figures"], cwd=REGISTERED, env=env, check=True)
    TAB.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copy(OUT / "generated" / f"{f}.tsv", TAB / f"registered_{f}.tsv")
    summaries().to_csv(TAB / "registered_summaries.tsv", sep="\t", index=False, float_format="%.4f")
