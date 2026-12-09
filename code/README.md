# Shared code

Code used by every study.

| Folder | What it does |
|---|---|
| [`prepare_dataset/`](prepare_dataset/README.md) | Builds the published BIDS dataset from the raw recordings: cleaning, de-duplication, time alignment, the register of curation decisions (D01–D29), the dataset documentation, integrity tests and the Zenodo package. The raw recordings are not public, so the build runs at the authors' site; the integrity tests also run on the published dataset alone. |

The analyses of each article are in [`../studies/`](../studies/README.md).
