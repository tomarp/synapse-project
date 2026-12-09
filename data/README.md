# Data

The participant data are **not** in this repository.

| Folder (local) | Content | Where to get it |
|---|---|---|
| `dataset/SYNAPSE_dataset/` | The curated dataset (BIDS 1.10): tasks, EEG, wrist physiology, facial temperature, room conditions and questionnaires of all 20 sessions | Zenodo, https://doi.org/10.5281/zenodo.23458777 (CC BY 4.0): download `SYNAPSE_dataset.zip` and unzip it here |
| `raw/` | The raw recordings (thermal video, operator log, health-screening answers, identifiable background questionnaire) | Not public. Parts are available from the authors under a data-use agreement, within the terms of the participants' consent |

With the dataset unzipped in `data/dataset/SYNAPSE_dataset/`, every study runs without further settings. To keep the
dataset elsewhere, set `SYNAPSE_BIDS_ROOT=/path/to/SYNAPSE_dataset`.
