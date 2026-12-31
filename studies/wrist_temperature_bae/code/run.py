"""Run the analyses of the SYNAPSE results paper, draw its figures and write its numbers.

Paper (studies/wrist_temperature_bae/manuscript): "Wrist skin temperature as a within-person indicator of thermal preference:
pre-specified tests in three field cohorts and implications for occupant-centric control".

Steps
  registered   study 1: the frozen, registered blind pipeline of the laboratory experiment (registered_pipeline/, hash)
  thermophys   predicted mean vote for the recorded room conditions
  lab          study 1: vote table, participant contrasts, within-occupant analysis, crossover estimates
  replication  study 2: field test 1 (REPLICATION_PLAN.md) in the public dataset of Tartarini et al. (2022);
               needs .cache/results_final/external/dorn/df_cozie_env.csv; unblinded only with SYNAPSE_REPLICATION_UNBLIND=1
  explore      exploratory analyses written after unblinding: laboratory sensor-settling check; study 2 exclusion flow, sensor
               ladder, decomposition, one-stage model, same estimators as study 3 (the study 2 part runs only unblinded)
  validation   study 3: the pre-specified validation (VALIDATION_PLAN.md) in datasets B (Liu et al. 2019) and E (ENTH);
               needs .cache/results_final/external/{liu,enth}/*.csv; unblinded only with SYNAPSE_VALIDATION_UNBLIND=1
  report       numbers.tex, generated tables, figures, graphical abstract; only unblinded, and only with the authors' audit
               folder .cache/results_final/prespec/ (first unblinded run and list of blind-mode changes)

Without the two variables every step up to validation runs in blind mode (field outcomes permuted within participants).

Usage (from this folder):
  SYNAPSE_REPLICATION_UNBLIND=1 SYNAPSE_VALIDATION_UNBLIND=1 ../../../.venv-results/bin/python -I -B run.py [--only STEP ...]
"""
from __future__ import annotations

import argparse
import hashlib
import logging
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
logging.getLogger("pymc").setLevel(logging.ERROR)

from syn import common, decomp_null, field_explore, lab, lab_extra, registered, replication, replication_extra, thermophys, validation  # noqa: E402

STEPS = {"registered": registered.run, "thermophys": thermophys.run, "lab": lab.run, "replication": replication.run,
         "explore": lambda: explore(), "validation": validation.run}
FROZEN = Path(__file__).resolve().parent / "validation_frozen.sha256"
AUDIT = common.CACHE / "prespec"
UNBLINDED = replication.UNBLIND and validation.UNBLIND


def explore() -> None:
    """Exploratory analyses. Those of the field data were written after unblinding and read the unblinded tables, so they
    have no blind version; running them on permuted outcomes would overwrite the real tables."""
    lab_extra.run()
    if UNBLINDED:
        replication_extra.run()
        field_explore.run()
        decomp_null.run()
    else:
        print("  blind mode: exploratory field analyses skipped")


def _check_frozen() -> None:
    want, name = FROZEN.read_text().split()
    if hashlib.sha256((FROZEN.parent / name).read_bytes()).hexdigest() != want:
        raise SystemExit(f"{name} differs from the pipeline frozen before unblinding")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None, choices=list(STEPS))
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args()
    _check_frozen()
    print(f"dataset {common.BIDS}\ntables  {common.TAB}\npaper   {common.PAPER}\n"
          f"field test 1 unblinded: {replication.UNBLIND}; validation unblinded: {validation.UNBLIND}")
    for name, step in STEPS.items():
        if a.only is None or name in a.only:
            print(f"- {name}", flush=True)
            step()
    if a.no_report:
        return
    if not UNBLINDED:
        print("blind mode: no report (it needs SYNAPSE_REPLICATION_UNBLIND=1 and SYNAPSE_VALIDATION_UNBLIND=1)")
        return
    missing = [f for f in ("val_tests.tsv", "DEVIATIONS_BLIND.md") if not (AUDIT / f).exists()]
    if missing:
        raise SystemExit(f"tables written to {common.TAB}; the report also needs {', '.join(missing)} from the authors' "
                         f"audit folder {AUDIT} (use --no-report to stop after the tables)")
    from syn import ga, paper
    paper.run()
    ga.run()


if __name__ == "__main__":
    main()
