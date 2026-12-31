# SYNAPSE results paper: analysis code

Computes every number, table and figure of *Wrist skin temperature as a within-person indicator of thermal preference:
pre-specified tests in three field cohorts and implications for occupant-centric control* (manuscript kept locally in `../manuscript/`).

| Component | Module | What it does |
|---|---|---|
| Laboratory (L), registered | `syn/registered.py`, `registered_pipeline/` | Runs the frozen blind pipeline (plan `7b7c552`, pipeline `2174976`; files verified against `registered_pipeline.sha256`) |
| Laboratory (L), within occupants (exploratory) | `syn/lab.py` | Vote table, participant contrasts (exact sign-flip), within-occupant double differences (exact permutation), crossover estimates |
| Singapore cohort (S), plan 1 (pre-specified) | `syn/replication.py`, `REPLICATION_PLAN.md` | Tartarini et al. (2022): plan committed (`00cb2ab`) before the outcome was opened; code frozen in blind mode (`ce71527`) |
| Singapore cohort (S), exploratory | `syn/replication_extra.py`, `syn/field_explore.py` | Near-body control, exclusion flow, sensor ladder, ambient/skin-specific decomposition, one-stage model, plan-2 estimators applied to S |
| Bay Area (B) and campus (E) cohorts, plan 2 (pre-specified) | `syn/validation.py`, `VALIDATION_PLAN.md` | Liu et al. (2019) and ENTH (Quintana et al. 2021): plan committed (`a25a40e`) before any row was opened; frozen in blind mode (`8152ea4`); `run.py` checks the file against the frozen hash (`validation_frozen.sha256`) |
| Display data | `syn/cohorts.py`, `syn/decomp_null.py`, `syn/lab_extra.py` | Descriptive per-participant slopes and share curves; post hoc simulations of what the decomposition can detect; laboratory sensor-settling check |
| Room and clothing conditions | `syn/thermophys.py` | Predicted mean vote at rest and during work for the recorded room conditions; plausibility simulation of the headset (JOS-3) |
| Report | `syn/paper.py`, `syn/paper_val.py`, `syn/figs.py`, `syn/ga.py`, `syn/supp.py`, `syn/facts.py`, `syn/instruments.py` | `generated/numbers.tex`, tables, typeset plans, instrument/uncertainty table, figures (PDF + SVG; text >= 6.5 pt), graphical abstract (question; measured, tested, found columns with Tabler line icons and verdict badges; OCC footer; SVG -> Inkscape; 1400 x 560, SVG → Inkscape; every line fit-checked, text >= 22 px) |

The audit trail of plan 2 (plan, data checksums, frozen code, blind outputs, blind-mode changes, unblinded outputs) is a
local git repository of the authors (`.cache/results_final/prespec/` in the project folder; commits `a25a40e`, `8152ea4`,
`7bb2782`). It is not published here, so for plan 2 the order of plan, freeze and unblinding cannot be checked from this
repository alone. The plan says that its SHA-256 would be timestamped with OpenTimestamps; this was not done.

On 2026-12-31 the attribution lines of four commit messages were edited, which changed the hashes of the commits from
2026-11-16 on. Files, dates and titles are unchanged. The commits of plan 1 were `c6e728c` (plan, now `00cb2ab`) and `3c3d263`
(freeze in blind mode, now `ce71527`); the commits of the registered laboratory plan are not affected.

What can be reproduced from this repository: all analysis tables, from the published SYNAPSE dataset and the public field
datasets. The report step (`numbers.tex`, tables, figures) also reads two files of the audit trail, and stops with a
message without them.

**Undeclared deviation from the registered laboratory plan.** Two priors in the frozen pipeline
(`registered_pipeline/rp/models.py`) differ from section 4 of the plan and are missing from its list of deviations:

| Term | Plan | Frozen code |
|---|---|---|
| work effect `task` in the physiology models D1, D3, D4 | Normal(0, 5 bpm / 0.5 °C) | Normal(0, SD of the outcome) |
| `snd` (soundscape on) in the perception models B and in S8 | Normal(0, 1) | Normal(0, 1.5) |

The registered code is kept as it was committed. A refit of the physiology models with the planned prior changes the work
effect from 2.37 to 2.35 bpm (heart rate), from 0.252 to 0.248 °C (wrist skin) and from −0.40 to −0.39 °C (face relative to
background).

## Run

```
X=../../../.cache/results_final/external
mkdir -p $X/dorn $X/liu $X/enth            # text files only; every sha256 is checked by the code
curl -L https://raw.githubusercontent.com/FedericoTartarini/dorn-longitudinal-tc-study/main/data/df_cozie_env.csv -o $X/dorn/df_cozie_env.csv
curl -L "https://zenodo.org/api/records/4599655/files/raw_data_Liu.csv/content" -o $X/liu/raw_data_Liu.csv
curl -L "https://zenodo.org/api/records/5502441/files/enth_tabular_merged.csv/content" -o $X/enth/enth_tabular_merged.csv
SYNAPSE_REPLICATION_UNBLIND=1 SYNAPSE_VALIDATION_UNBLIND=1 ../../../.venv-results/bin/python -I -B run.py
cd ../manuscript && latexmk -pdf supplementary.tex && latexmk -pdf manuscript.tex
```

Without the two environment variables the field analyses run in blind mode (outcome permuted within participants; tables
prefixed `repblind_` / `valblind_`), the exploratory field analyses are skipped and no report is written. To compute the
tables without the report, add `--no-report`. Requirements: `requirements.txt`, Inkscape for the graphical
abstract. The earlier two-paper implementation is archived in `.cache/results_final/archive/results_two_papers_2026-11-16.tar.gz`.
