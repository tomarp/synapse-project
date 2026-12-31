<div align="center">

<img src="docs/images/SYNAPSE_logo.svg" alt="SYNAPSE logo" width="180">

# SYNAPSE project

*Synergistic Neurophysiological Assessment of Perception in Sensory Environments*

[![Dataset DOI](https://img.shields.io/badge/dataset-10.5281%2Fzenodo.23458777-1682d4)](https://doi.org/10.5281/zenodo.23458777)
[![Protocol](https://img.shields.io/badge/protocol-protocols.io-4a90d9)](https://doi.org/10.17504/protocols.io.m7vznm25rvx1/v1)
[![Website](https://img.shields.io/badge/website-synapse.ptomar.com-6d5cf6)](https://synapse.ptomar.com)
[![arXiv](https://img.shields.io/badge/arXiv-2612.03842-b31b1b)](https://arxiv.org/abs/2612.03842)
[![License: MIT](https://img.shields.io/badge/code-MIT-22c55e)](LICENSE)

</div>

SYNAPSE is a within-subject laboratory study of the neurophysiological, cognitive and perceptual responses of people at
work to combined lighting and soundscape exposure. Ten adults each completed two sessions (20 sessions in total) in a
simulated office at the Technical University of Denmark (24–26 June 2025): one under warm (2014 K) and one under cool
(6250 K) LED lighting, each with two urban soundscapes over headphones (cafeteria babble and road traffic). Every session
followed the same protocol: a pre-session questionnaire, a 5-minute eyes-open baseline, an indoor-environment
questionnaire, a first round of four cognitive tasks, a questionnaire, a second round of four tasks and a final
questionnaire. The study recorded the task responses, four-channel EEG (Muse S), wrist photoplethysmography,
acceleration and skin temperature (ActiGraph LEAP), facial thermography (FLIR AX8), room conditions (ATMOCUBE) and the
questionnaires.

This repository holds the project's code, documentation and analysis plans. **The data are not in it:** the curated
dataset is published on Zenodo (https://doi.org/10.5281/zenodo.23458777, BIDS 1.10, CC BY 4.0), and the raw recordings,
which contain identifiable material, stay with the authors.

## How the repository is organized

```text
synapse-project/
├── code/
│   └── prepare_dataset/   raw recordings → published BIDS dataset: curation, decisions, integrity tests
├── studies/               one folder per article: README, run_analysis.py, code/ (manuscript/ stays local)
│   ├── data_descriptor_sdata/    Scientific Data: the dataset and its technical validation
│   ├── platform_ore/             Open Research Europe / arXiv: the experiment platform
│   └── wrist_temperature_bae/    Building and Environment: wrist skin temperature and thermal preference
├── docs/                  protocol source (protocols.io) and logo
└── data/                  participant data: not published here (only data/README.md)
```

Every study starts from the published dataset and has one entry point:

```
Zenodo dataset (data/dataset/)  ──(studies/<article>/run_analysis.py)──►  numbers, tables and figures of the article
```

The experiment platform is its own repository, [tomarp/synapse-platform](https://github.com/tomarp/synapse-platform);
the authors keep it next to this one as `platform/`. Manuscripts, the raw recordings and private files stay on the
authors' machines ([`.gitignore`](.gitignore) lists them).

## Outputs

| Output | Description | Link |
|---|---|---|
| Dataset | Tasks, EEG, wrist physiology, facial temperature, room conditions and questionnaires of all 20 sessions, in BIDS | https://doi.org/10.5281/zenodo.23458777 |
| Protocol | Step-by-step experimental procedure | https://doi.org/10.17504/protocols.io.m7vznm25rvx1/v1 |
| Experiment platform | Browser software that presents the tasks, questionnaires and soundscapes; the SYNAPSE session ships as a ready-to-run protocol | [synapse.ptomar.com](https://synapse.ptomar.com) · [source code](https://github.com/tomarp/synapse-platform) · https://doi.org/10.5281/zenodo.23768059 |

## Publications

| Article | Status | Code |
|---|---|---|
| Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. *Multimodal dataset of cognitive performance, physiology and indoor environment under lighting and soundscapes.* Data Descriptor. | Submitted, *Scientific Data* | [`studies/data_descriptor_sdata/`](studies/data_descriptor_sdata/) |
| Tomar, P. (2026). *SYNAPSE: a browser-based platform for designing and running cognitive experiments in indoor-environment research.* arXiv:2612.03842. https://doi.org/10.48550/arXiv.2612.03842 | Preprint | [`studies/platform_ore/`](studies/platform_ore/) |
| Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. *Wrist skin temperature as a within-person indicator of thermal preference: pre-specified tests in three field cohorts and implications for occupant-centric control.* | In preparation | [`studies/wrist_temperature_bae/`](studies/wrist_temperature_bae/) |

The results article's analysis plans were committed to this repository before the outcomes were examined: the
laboratory plan (`7b7c552`) and frozen pipeline (`2174976`), and the plan for the first field cohort (`00cb2ab`, frozen in
blind mode in `ce71527`). The registered pipeline is kept unchanged in
[`studies/wrist_temperature_bae/code/registered_pipeline/`](studies/wrist_temperature_bae/code/registered_pipeline/) and checked against
[`registered_pipeline.sha256`](studies/wrist_temperature_bae/code/registered_pipeline.sha256).

## Reproducing the results

Download `SYNAPSE_dataset.zip` from the dataset record and unzip it into `data/dataset/` (see
[`data/README.md`](data/README.md)). Then, for example, the Data Descriptor's technical validation:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r studies/data_descriptor_sdata/code/requirements.txt
.venv/bin/python studies/data_descriptor_sdata/run_analysis.py
```

Each study's README gives its requirements, its options and what else it needs: the platform article uses the platform
repository, and the wrist-temperature study uses three public field datasets. [`code/prepare_dataset/`](code/prepare_dataset/)
documents how the dataset was built from the raw recordings.

## How to cite

Please cite the dataset and, once published, the Data Descriptor:

> Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. (2026). *SYNAPSE: cognitive performance, EEG, wrist physiology,
> facial thermography and indoor environment under warm and cool LED lighting and urban soundscapes* (Version 1.0.0)
> [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23458777

Machine-readable citation metadata: [`CITATION.cff`](CITATION.cff). The experiment platform has its own citation
(https://doi.org/10.5281/zenodo.23768059) and article (https://doi.org/10.48550/arXiv.2612.03842).

## Team

| | Role | |
|---|---|---|
| Puneet Tomar<sup>1,2</sup> | Data collection and curation, experiment platform | [ORCID](https://orcid.org/0000-0002-5168-5471) |
| Tanmay Dave<sup>2</sup> | Participant recruitment and field laboratory | [ORCID](https://orcid.org/0009-0004-1255-9140) |
| Pawel Wargocki<sup>2</sup> | Supervision | [ORCID](https://orcid.org/0000-0003-3865-3560) |
| Anna Laura Pisello<sup>1</sup> | Supervision | [ORCID](https://orcid.org/0000-0002-4527-6444) |

<sup>1</sup> Environmental Applied Physics Lab at CIRIAF, Department of Engineering, University of Perugia, Italy ·
<sup>2</sup> Department of Environmental and Resource Engineering, Technical University of Denmark, Denmark

All participants gave signed informed consent, including to the sharing of pseudonymised data; under the procedures of
the Technical University of Denmark no Ethics Review Board approval was required.

Questions and issues: please open a [GitHub issue](https://github.com/tomarp/synapse-project/issues).

## Licence

Code: MIT ([`LICENSE`](LICENSE)). Project logo: CC BY 4.0. The dataset is licensed separately under CC BY 4.0.

## Funding

This work was funded by the European Union's Horizon Europe research and innovation programme under the Marie
Skłodowska-Curie Doctoral Network MuSIC (grant agreement No. 101073357).
