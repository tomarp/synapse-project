# Wrist skin temperature and thermal preference (*Building and Environment*)

*Wrist skin temperature as a within-person indicator of thermal preference: pre-specified tests in three field cohorts
and implications for occupant-centric control.* Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. In preparation.

**Question.** Does a person's wrist skin temperature indicate their own thermal preference, beyond the air
temperature around them?

**Evidence, in order of strength.**

| Part | Plan | Data |
|---|---|---|
| Laboratory, registered | `code/registered_pipeline/` (plan `7b7c552`, pipeline `2174976`; files checked against `code/registered_pipeline.sha256`) | SYNAPSE dataset |
| Field test 1, pre-specified | `code/REPLICATION_PLAN.md` (`c6e728c`, frozen in blind mode `3c3d263`) | Tartarini et al. (2022), Singapore |
| Field tests 2 and 3, pre-specified | `code/VALIDATION_PLAN.md` | Liu et al. (2019), Bay Area; ENTH (Quintana et al. 2021), Singapore campus |
| Exploratory and post hoc | labelled as such in the code and the article | all of the above |

**Run.**

```bash
python run_analysis.py                    # blind mode: field outcomes permuted within participants, no report
SYNAPSE_REPLICATION_UNBLIND=1 SYNAPSE_VALIDATION_UNBLIND=1 python run_analysis.py --no-report   # unblinded: all analysis tables
```

Without `--no-report` the unblinded run also writes the article's numbers, tables and figures; this needs two files of the
authors' audit trail that are not published (see [`code/README.md`](code/README.md)).

The registered pipeline is run unchanged (byte for byte as committed); `run_analysis.py` only tells it where the
dataset and the output folder are. How to download the public field datasets (checksums are verified by the code),
setup and the list of modules: [`code/README.md`](code/README.md). Outputs go to `manuscript/` (kept locally).
