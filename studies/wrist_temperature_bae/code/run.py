"""Run the analyses of the SYNAPSE results paper, draw its figures and write its numbers.

Paper (studies/wrist_temperature_bae/manuscript): "Wrist skin temperature as a within-person indicator of thermal preference:
pre-specified tests in three field cohorts and implications for occupant-centric control".

Steps
  registered   study 1: the frozen, registered blind pipeline of the laboratory experiment (registered_pipeline/, hash)
  thermophys   predicted mean vote for the recorded room conditions
  lab          study 1: vote table, participant contrasts, within-occupant analysis, crossover estimates
  replication  study 2: field test 1 (REPLICATION_PLAN.md) in the public dataset of Tartarini et al. (2022);
               needs .cache/results_final/external/dorn/df_cozie_env.csv; unblinded only with SYNAPSE_REPLICATION_UNBLIND=1
  explore      study 2, exploratory: exclusion flow, sensor ladder, decomposition, one-stage model, same estimators as study 3
  validation   study 3: the pre-specified validation (VALIDATION_PLAN.md) in datasets B (Liu et al. 2019) and E (ENTH);
               needs .cache/results_final/external/{liu,enth}/*.csv; unblinded only with SYNAPSE_VALIDATION_UNBLIND=1
  report       numbers.tex, generated tables, figures, graphical abstract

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
         "explore": lambda: (replication_extra.run(), field_explore.run(), lab_extra.run(), decomp_null.run()), "validation": validation.run}


def _check_frozen() -> None:
    frozen = common.CACHE / "prespec" / "hashes_frozen.txt"
    if frozen.exists():
        want = frozen.read_text().split()[0]
        have = hashlib.sha256((Path(__file__).parent / "syn" / "validation.py").read_bytes()).hexdigest()
        if want != have:
            raise SystemExit("syn/validation.py differs from the pipeline frozen before unblinding")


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
    if not a.no_report:
        if not (replication.UNBLIND and validation.UNBLIND):
            raise SystemExit("the report needs the unblinded tables: set SYNAPSE_REPLICATION_UNBLIND=1 and "
                             "SYNAPSE_VALIDATION_UNBLIND=1")
        from syn import ga, paper
        paper.run()
        ga.run()


if __name__ == "__main__":
    main()
