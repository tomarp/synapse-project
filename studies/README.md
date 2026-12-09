# Studies

One folder per article. Every study has the same layout:

| Item | Content | On GitHub |
|---|---|---|
| `README.md` | the question, inputs, how to run it | yes |
| `run_analysis.py` | runs the whole study, from the published dataset to its numbers, tables and figures | yes |
| `code/` | the analyses and build scripts of this study only | yes |
| `manuscript/` | LaTeX sources, generated numbers (`generated/`), figures and submission packages | no (kept locally) |

| Study | Question | Status |
|---|---|---|
| [`data_descriptor_sdata`](data_descriptor_sdata/README.md) | What the SYNAPSE dataset contains and how good it is: technical validation of every stream | Submitted, *Scientific Data* |
| [`platform_ore`](platform_ore/README.md) | The browser experiment platform that ran the study: design, verification and limitations | Preprint, arXiv:2612.03842; prepared for *Open Research Europe* |
| [`wrist_temperature_bae`](wrist_temperature_bae/README.md) | Is wrist skin temperature a within-person indicator of thermal preference? Registered laboratory analysis and pre-specified tests in three field cohorts | In preparation, *Building and Environment* |

All studies read the published dataset (https://doi.org/10.5281/zenodo.23458777); see [`../data/README.md`](../data/README.md)
for where to put it.
