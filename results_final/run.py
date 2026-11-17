"""Run the analyses of the SYNAPSE results paper, draw its figures and write its numbers.

Paper (output/deliverables/04_results_paper): "Does wrist skin temperature track thermal comfort within a person? A
registered laboratory experiment and a pre-specified field replication".

Steps
  registered   the frozen, registered blind pipeline of the laboratory experiment (registered_pipeline/, verified by hash)
  thermophys   predicted mean vote for the recorded room conditions
  lab          vote table, participant contrasts, within-occupant discovery analysis, crossover estimates
  replication  the pre-specified replication (REPLICATION_PLAN.md) in the public field dataset of Tartarini et al. (2022);
               needs .cache/results_final/external/dorn/df_cozie_env.csv (sha256 checked) and runs unblinded only with
               SYNAPSE_REPLICATION_UNBLIND=1
  report       numbers.tex, generated tables, figures, graphical abstract (Inkscape)

Usage (from this folder):
  SYNAPSE_REPLICATION_UNBLIND=1 ../../../.venv-results/bin/python -I -B run.py [--only STEP ...] [--no-report]
"""
from __future__ import annotations

import argparse
import logging
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
logging.getLogger("pymc").setLevel(logging.ERROR)

from syn import common, lab, registered, replication, replication_extra, thermophys  # noqa: E402

STEPS = {"registered": registered.run, "thermophys": thermophys.run, "lab": lab.run, "replication": replication.run}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None, choices=list(STEPS))
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args()
    print(f"dataset {common.BIDS}\ntables  {common.TAB}\npaper   {common.PAPER}\nreplication unblinded: {replication.UNBLIND}")
    for name, step in STEPS.items():
        if a.only is None or name in a.only:
            print(f"- {name}", flush=True)
            step()
    if not a.no_report:
        if not replication.UNBLIND:
            raise SystemExit("the report needs the unblinded replication tables: set SYNAPSE_REPLICATION_UNBLIND=1")
        from syn import ga, paper
        replication_extra.run()                                        # exploratory additions after review
        paper.run()
        ga.run()


if __name__ == "__main__":
    main()
