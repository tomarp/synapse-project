"""Step 10: the Zenodo upload guide.

data/dataset/SYNAPSE_dataset/ is THE curated dataset. To upload it, zip that folder (Zenodo accepts at most 100 files
per record; the dataset has more) and upload the zip together with its README.md. This step writes
data/dataset/zenodo_upload_guide.md: how to zip, and the text for every Zenodo field.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from synapse_curation import __version__, paths, zenodo  # noqa: E402

B = paths.BIDS
GUIDE = B.parent / "zenodo_upload_guide.md"


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1000:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} TB"


def main() -> None:
    files = [f for f in B.rglob("*") if f.is_file()]
    size = human(sum(f.stat().st_size for f in files))
    t = pd.DataFrame([
        {"file": f"{B.name}.zip", "size": f"~{size} unzipped", "content": f"the folder {B.name}/ zipped: the complete dataset, {len(files)} files"},
        {"file": "README.md", "size": human((B / "README.md").stat().st_size), "content": f"{B.name}/README.md, so the description is readable on the Zenodo page"},
    ])
    write_guide(t, len(files))
    print(f"upload guide: {GUIDE}  ({len(files)} files in {B.name}/)")


def to_html(md: str) -> str:
    """Minimal Markdown -> HTML for the description (paragraphs, bullet lists, bold, italics, code, links)."""
    import html
    import re

    def inline(t: str) -> str:
        t = html.escape(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        return re.sub(r"(https://[^\s<]+?)([.,;)]*(?:\s|$))", r'<a href="\1">\1</a>\2', t)
    out = []
    for block in md.split("\n\n"):
        lines = block.strip().splitlines()
        if all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return ("<!doctype html><meta charset=\"utf-8\"><title>SYNAPSE dataset - Zenodo description</title>\n"
            "<body style=\"font-family:sans-serif;max-width:46em;margin:2em auto;line-height:1.45\">\n" + "\n".join(out) + "\n</body>\n")


def write_guide(t: pd.DataFrame, n_files: int) -> None:
    doi = zenodo.doi()
    files_table = "\n".join(f"| `{r.file}` | {r.size} | {r.content} |" for r in t.itertuples())
    creators = "\n".join(
        f"| {i + 1} | {c['family']}, {c['given']} | {c['orcid']} | {'; '.join(c['affiliations'])} | Researcher |"
        for i, c in enumerate(zenodo.CREATORS))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from s09_docs import stats
    st = stats()
    size = sum(f.stat().st_size for f in B.rglob("*") if f.is_file()) / 1e6
    guide = f"""# Zenodo upload guide — SYNAPSE dataset (version {__version__})

The curated dataset is the folder **`data/dataset/SYNAPSE_dataset/`** ({n_files} files). Zenodo accepts at most 100
files per record, so you upload it as **one zip of that folder**, plus its `README.md` so the description is readable on
the Zenodo page. Allow about 30 minutes.

## Zip the dataset

In the Terminal:

```bash
cd data/dataset
zip -r -X SYNAPSE_dataset.zip SYNAPSE_dataset -x "*.DS_Store"
md5 SYNAPSE_dataset.zip          # note the checksum; Zenodo shows the same value after upload
```

(Finder's *Compress* also works but adds hidden macOS files to the zip; the command above does not.) Delete the zip
after the upload: the folder is the dataset.

## Step 0 — before you start

1. Log in to https://zenodo.org and open **My dashboard → Uploads**.
2. Open the draft that has the reserved DOI **{doi}**.
   *If no such draft exists, stop: a new draft gets a new DOI. Enter the new DOI in
   `code/prepare_dataset/config/decisions.yaml` (D27) and rerun the curation, because the README and
   CITATION.cff contain the DOI and are regenerated with one command.*

## Step 1 — files

3. In the draft, section **Files**, drag in these two files (from `data/dataset/`):

| File | Size | Content |
|---|---|---|
{files_table}

4. Wait until both files show a green tick. Compare the MD5 that Zenodo shows for the zip with the value from `md5`.

## Step 2 — basic information (copy the text exactly)

| Zenodo field | Value |
|---|---|
| Digital Object Identifier | already set: `{doi}` (do not change) |
| Resource type | **Dataset** |
| Title | {zenodo.TITLE} |
| Publication date | the day you press Publish (YYYY-MM-DD) |
| Version | {__version__} |
| Language | English |
| Publisher | Zenodo |

**Creators** — add in this order with **Add creator → Person**, type the ORCID and let Zenodo fill the name;
then set the affiliations and role:

| # | Name | ORCID | Affiliation(s) | Role |
|---|---|---|---|---|
{creators}

(The four ORCID iDs pass the ORCID check-digit test.)

**Description** — open `zenodo_description.html` (next to this guide) in a web browser, select all (⌘A), copy and paste it
into the Zenodo description box; bold text, italics and lists are kept. The same text is shown between the two lines below.

---

**SYNAPSE** (*SYnergistic Neurophysiological Assessment of Perception in Sensory Environments*) is a multimodal dataset on how lighting colour and background sound affect the cognitive performance, physiology and perceived indoor environment of people doing office work.

**Study.** Ten adults ({st['sex']}, 1 not reported; age {st['age']}) each completed two sessions on the same day in a simulated office at the Technical University of Denmark (24–26 June 2025): one under **warm** (2014 K) and one under **cool** (6250 K) tunable-white LED lighting. In each session they performed two rounds of computerised tasks (n-back, Stroop, visual counting or shape comparison, flanker), each round with a different soundscape over headphones (**cafeteria babble** or **road traffic**), and answered questionnaires before the tasks and after each round.

**Data recorded in each session:**

- **Cognitive performance:** {st['n_trials']:,} trials with stimulus, response, accuracy and reaction time;
- **EEG:** 4 channels (Muse S), 256 Hz, {st['eeg_hours']} h in total;
- **Wrist physiology** (ActiGraph LEAP): photoplethysmography, acceleration and skin temperature, with device-derived heart rate and heart-rate variability ({st['wear_sessions']} of 20 sessions);
- **Facial thermography** (FLIR AX8): relative head temperature every ~10 s, derived from the thermal video;
- **Indoor environment** (ATMOCUBE): air temperature, humidity, CO₂, particulate matter, VOC, NOx, sound level and illuminance at 1-min intervals;
- **Questionnaires:** alertness, energy, sleep and comfort before the session; perceived thermal, air-quality, lighting and acoustic conditions; task experience and affect after each round; a background questionnaire.

All recordings share one session timeline (baseline, task rounds, task blocks), so occupant responses can be aligned with each other and with the room data. The dataset supports research on **multi-domain indoor environmental quality** and cognitive performance, and on **building informatics**, such as data-driven comfort and performance models and occupant-centric building operation.

**Files.** The dataset follows BIDS 1.10 and is distributed as one archive, `SYNAPSE_dataset.zip` ({size:.0f} MB unpacked), which unpacks into the folder `SYNAPSE_dataset/`. `README.md`, also available separately, gives the study design, a schema of all tables, data availability per session, missing data and data quality, and usage notes. Every table has a JSON file describing its columns, and `DATA_DICTIONARY.tsv` lists all columns in one place.

**Not included.** Raw thermal video (it shows faces), the free-text operator log, health-screening answers and the identifiable background questionnaire are available from the authors under a data-use agreement, within the terms of the participants' consent. The task images are distributed with the SYNAPSE experiment platform (https://doi.org/10.5281/zenodo.23768059). The soundscape audio cannot be redistributed and is described in `stimuli/soundscapes.json`.

**Data quality.** Every stream comes with quality-control tables. EEG quality differs strongly between channels (forehead channels AF7/AF8 largely usable; temporal channels TP9/TP10, under the headphone ear cups, often contaminated); facial temperatures are relative values; wrist data are missing for one participant. The README lists the availability of every stream per session and all known issues.

**Related resources.** Experimental protocol: https://doi.org/10.17504/protocols.io.m7vznm25rvx1/v1. The dataset is described in a Data Descriptor submitted to *Scientific Data*.

---

**Licenses** — **Creative Commons Attribution 4.0 International (CC BY 4.0)**.

## Step 3 — recommended information

| Zenodo field | Value |
|---|---|
| Keywords and subjects | {"; ".join(zenodo.KEYWORDS)} (one per entry) |
| Dates | **Collected**: `2025-06-24/2025-06-26` — description: "Data collection" |
| Locations | {zenodo.LOCATION['place']} (lat {zenodo.LOCATION['lat']}, lon {zenodo.LOCATION['lon']}) |
| Contributors | none |

## Step 4 — funding

Add award → search **{zenodo.GRANT['number']}** → select *{zenodo.GRANT['acronym']}* ({zenodo.GRANT['funder']}).

## Step 5 — related works

| Relation | Identifier | Scheme | Resource type | Note |
|---|---|---|---|---|
| References | 10.1016/j.buildenv.2026.115068 | DOI | Publication / Journal article | Dave et al. 2026 (same field-labs and babble stimulus) |
| Is described by | *Data Descriptor DOI — add when available* | DOI | Publication / Journal article | Scientific Data |
| Is documented by | 10.17504/protocols.io.m7vznm25rvx1/v1 | DOI | Publication / Protocol | SYNAPSE protocol on protocols.io |
| Is supplemented by | 10.5281/zenodo.23768059 | DOI | Software | SYNAPSE experiment platform (current version of the task software; version 1 collected the data) |
| Is supplemented by | https://github.com/tomarp/synapse-project | URL | Software | Study code: curation, technical validation, protocol (GitHub) |

## Step 6 — access with embargo

6. Section **Visibility**: **Full record → Public**; **Files only → Restricted**.
7. Tick **Apply an embargo** and set the **embargo date**: the date on which the files become open automatically
   (for example the expected publication date of the Data Descriptor; it can be shortened later).
8. Embargo reason (shown publicly): *"Files will be openly available on publication of the associated Data
   Descriptor. Reviewers can access the files through a private link."*

## Step 7 — publish and give reviewers access

9. Press **Preview**, check the page, then **Publish**. After publishing, files cannot be replaced (only a new version);
   metadata can still be edited.
10. For the journal: on the published record, open **Share → Get a link → Can view**, copy the link and paste it
    into the Scientific Data submission ("data available to reviewers via private link").

## Step 8 — after publishing

11. Download the zip from Zenodo and check that its MD5 is the one you noted.
12. Tell me the publication date and the embargo date, so the Data Descriptor and the protocol cite them correctly.

"""
    GUIDE.write_text(guide)
    description = guide.split("\n---\n", 2)[1].strip()
    (GUIDE.parent / "zenodo_description.html").write_text(to_html(description))


if __name__ == "__main__":
    main()
