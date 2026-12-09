# Data Descriptor: the SYNAPSE dataset (*Scientific Data*)

*Multimodal dataset of cognitive performance, physiology and indoor environment under lighting and soundscapes.*
Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. Submitted to *Scientific Data*.

**Question.** What does the dataset contain, and how good is each stream? The technical validation covers the
session design, an example session, data quality and coverage, behaviour, EEG, wrist physiology and the room
environment.

**Input.** The published dataset only (https://doi.org/10.5281/zenodo.23458777).

**Run.**

```bash
python run_analysis.py            # every figure, table and number
python run_analysis.py --only fig1 tables
```

Outputs go to `manuscript/figures/` and `manuscript/generated/` (`numbers.tex`: every number quoted in the text is a
LaTeX macro). Setup, options and environment variables: [`code/README.md`](code/README.md).
`code/build_submission.py` assembles the submission package (flattened LaTeX, figures, PDF and a zip of this
repository's code for the reviewers).
