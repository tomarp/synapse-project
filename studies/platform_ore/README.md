# The SYNAPSE experiment platform (*Open Research Europe*, arXiv)

*SYNAPSE: a browser-based platform for designing and running cognitive experiments in indoor-environment research.*
Tomar, P. (2026). arXiv:2612.03842, https://doi.org/10.48550/arXiv.2612.03842. Prepared as a Software Tool Article for
*Open Research Europe*.

**Question.** How the platform that ran the SYNAPSE sessions works, how its trial generators and timing were verified,
and what its limits are.

**Input.** The platform release the article describes (v2.3.0, https://doi.org/10.5281/zenodo.24733875; source
https://github.com/tomarp/synapse-platform) and the published dataset (for the soundscape comparison).

**Run.**

```bash
python run_analysis.py        # figures and numbers, then the ORE Word file and the arXiv package
```

`run_analysis.py` checks out the release tag `v2.3.0` of the platform (a git worktree of `../../platform/` in
`.cache/`), so the article's numbers (lines of code, tests, media files, generator checks) always describe the version
it reports, not later changes to the website. Scripts in `code/`:

| Script | Writes |
|---|---|
| `make_figures.py` | `manuscript/figures/` and `manuscript/source/generated/` (numbers as LaTeX macros) |
| `build_submission.py`, `build_docx.py` | `manuscript/manuscript_ORE.docx` in the official ORE template |
| `build_arxiv.py` | `manuscript/arxiv/` (flattened LaTeX, figures, source zip, preview PDF, metadata) |

The storage measurement, the generator check and the screenshots are scripts of the platform repository (`paper/`).
