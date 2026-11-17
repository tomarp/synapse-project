# SYNAPSE results paper: analysis code

Reproduces every number, table and figure of *Does wrist skin temperature track thermal comfort within a person? A registered
laboratory experiment and a pre-specified field replication* (`output/deliverables/04_results_paper/`).

| Layer | Module | What it does |
|---|---|---|
| Registered laboratory analysis | `syn/registered.py`, `registered_pipeline/` | Runs the frozen blind pipeline (plan `7b7c552`, pipeline `2174976`; files verified against `registered_pipeline.sha256`) |
| Laboratory discovery | `syn/lab.py` | Vote table, participant contrasts (exact sign-flip), within-occupant double differences (exact permutation), crossover estimates on allocation units |
| Pre-specified replication | `syn/replication.py`, `REPLICATION_PLAN.md` | Field data of Tartarini et al. (2022): plan committed (`c6e728c`) before the outcome was opened; code frozen in blind mode (`3c3d263`); unblinded with `SYNAPSE_REPLICATION_UNBLIND=1` |
| Report | `syn/paper.py`, `syn/ga.py`, `syn/supp.py`, `syn/facts.py` | `generated/numbers.tex`, supplementary tables, figures (PDF + SVG), graphical abstract (SVG → Inkscape) |

Shared: `syn/common.py` (paths, statistics, figure style, number registry), `syn/data.py` and `syn/eeg.py` (dataset access),
`syn/thermophys.py` (PMV).

## Run

```
# replication data (text file only; sha256 fc9b128d…8534c is checked by the code)
mkdir -p ../../../.cache/results_final/external/dorn
curl -L https://raw.githubusercontent.com/FedericoTartarini/dorn-longitudinal-tc-study/main/data/df_cozie_env.csv \
     -o ../../../.cache/results_final/external/dorn/df_cozie_env.csv
SYNAPSE_REPLICATION_UNBLIND=1 ../../../.venv-results/bin/python -I -B run.py
cd ../../deliverables/04_results_paper && latexmk -pdf supplementary.tex && latexmk -pdf manuscript.tex
```

Without `SYNAPSE_REPLICATION_UNBLIND=1` the replication runs in blind mode (outcome permuted within participants; tables
prefixed `repblind_`) and no report is written. Requirements: `requirements.txt`, Inkscape for the graphical abstract.
The earlier two-paper implementation is archived in `.cache/results_final/archive/results_two_papers_2026-11-16.tar.gz`.
