"""Frontal EEG band power per 2-s epoch.

Channels AF7 and AF8 (TP9/TP10 lay under the headphone cups). After a 1-Hz high-pass filter an epoch is usable when no
sample is at the device rail, its peak-to-peak amplitude is below 200 uV and it contains no recording gap (the criterion
of the Data Descriptor's technical validation). Log10 band power (uV^2) from a Hann-windowed periodogram.
"""
from __future__ import annotations

import warnings

import mne
import mne_bids
import numpy as np
import pandas as pd

from .common import BIDS, CACHE, SUBS, tsv

EPOCH_S, RAIL_UV, PTP_UV = 2.0, 999.0, 200.0
CHANNELS = ["AF7", "AF8"]
BANDS = {"theta": (4, 8), "alpha": (8, 13)}


def _read(sub: str, ses: str) -> mne.io.BaseRaw:
    path = mne_bids.BIDSPath(root=BIDS, subject=sub[4:], session=ses[4:], task="cogbattery", datatype="eeg")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return mne_bids.read_raw_bids(path, verbose="ERROR")


def epoch_features() -> pd.DataFrame:
    f = CACHE / "eeg_epochs.parquet"
    if f.exists():
        return pd.read_parquet(f)
    rows = []
    for sub in SUBS:
        for ses in ("ses-A", "ses-B"):
            raw = _read(sub, ses).load_data().pick(CHANNELS)
            fs = raw.info["sfreq"]
            x_raw = raw.get_data() * 1e6
            x = raw.copy().filter(l_freq=1.0, h_freq=None, verbose="ERROR").get_data() * 1e6
            gap = np.zeros(raw.n_times, bool)
            for a in raw.annotations:
                if a["description"].lower().startswith(("bad", "edge", "boundary")):
                    i0 = int(a["onset"] * fs)
                    gap[max(0, i0 - int(fs)): i0 + int(fs)] = True
            n = int(EPOCH_S * fs)
            k = x.shape[1] // n
            e = x[:, : k * n].reshape(len(CHANNELS), k, n)
            er = x_raw[:, : k * n].reshape(len(CHANNELS), k, n)
            eg = gap[: k * n].reshape(k, n).any(axis=1)
            ok = (~(np.abs(er) >= RAIL_UV).any(axis=2)) & (np.ptp(e, axis=2) < PTP_UV) & (~eg)[None, :]
            w = np.hanning(n)
            spec = np.abs(np.fft.rfft((e - e.mean(axis=2, keepdims=True)) * w, axis=2)) ** 2 * 2 / (fs * (w ** 2).sum())
            fr = np.fft.rfftfreq(n, 1 / fs)
            ev = tsv(f"{sub}/{ses}/eeg/{sub}_{ses}_task-cogbattery_events.tsv")
            base = ev[ev.trial_type == "baseline"].iloc[0]
            t0_unix = pd.Timestamp(base.onset_time).timestamp() - base.onset          # recording start (session clock)
            tc = (np.arange(k) + 0.5) * EPOCH_S
            d = pd.DataFrame({"participant_id": sub, "session_id": ses, "time_unix": t0_unix + tc})
            for ci, ch in enumerate(CHANNELS):
                d[f"ok_{ch}"] = ok[ci]
                for b, (lo, hi) in BANDS.items():
                    sel = (fr >= lo) & (fr < hi)
                    d[f"{b}_{ch}"] = np.log10(spec[ci][:, sel].sum(axis=1) * (fr[1] - fr[0]))
            rows.append(d)
    out = pd.concat(rows, ignore_index=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    out.to_parquet(f)
    return out
