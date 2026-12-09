"""Wrist-device validation: heart rate derived independently from the raw PPG versus the device's own heart rate."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import butter, find_peaks, sosfiltfilt

from .common import GEN, SESSIONS, physio, session_window, sessions, timeline, vendor

SENTINEL = 2096920          # raw ADC value marking saturated/invalid PPG samples (see the PPG sidecars)
CHANNEL = "ppg_green_ch0"
BAND_HZ = (0.7, 3.5)        # 42-210 bpm
MIN_BEATS = 20              # minimum valid beats in a 1-min window


def ppg_beats(p: pd.DataFrame, channel: str = CHANNEL) -> tuple[np.ndarray, np.ndarray]:
    """Beat times (Unix s) and inter-beat intervals from one green PPG channel.

    Sentinel samples are interpolated, the signal is band-pass filtered (3rd-order Butterworth, zero phase) and
    pulse peaks are detected with a 0.33-s refractory distance and a prominence of 0.3 SD.
    """
    fs = p.attrs["fs"]
    x = p[channel].to_numpy(float).copy()
    x[np.abs(x) >= SENTINEL] = np.nan
    x = pd.Series(x).interpolate(limit_direction="both").to_numpy()
    y = sosfiltfilt(butter(3, BAND_HZ, "bandpass", fs=fs, output="sos"), x)
    peaks, _ = find_peaks(y, distance=int(0.33 * fs), prominence=0.3 * np.nanstd(y))
    t = p["time_unix"].to_numpy()[peaks]
    return t[1:], np.diff(t)


def heart_rate_agreement() -> pd.DataFrame:
    """Per 1-min window inside each session: device heart rate and the median-IBI heart rate from the raw PPG."""
    rows = []
    for sub, ses in SESSIONS:
        p = physio(sub, ses, "ppg")
        if p is None:
            continue
        t0, t1 = session_window(sub, ses)
        tb, ibi = ppg_beats(p)
        ok = (ibi > 0.33) & (ibi < 1.5)
        hr = vendor(sub, ses, "heartrate")
        n_minutes = int(((hr.time_unix >= t0) & (hr.time_unix + 60 <= t1)).sum())
        hr = hr.dropna(subset=["heart_rate_bpm"])
        hr = hr[(hr.time_unix >= t0) & (hr.time_unix + 60 <= t1)]
        for r in hr.itertuples():
            m = (tb >= r.time_unix) & (tb < r.time_unix + 60) & ok
            rows.append({"participant_id": sub, "session_id": ses, "time_unix": r.time_unix, "n_session_minutes": n_minutes,
                         "hr_device": r.heart_rate_bpm, "n_beats": int(m.sum()),
                         "hr_ppg": 60 / np.median(ibi[m]) if m.sum() >= MIN_BEATS else np.nan})
    d = pd.DataFrame(rows)
    GEN.mkdir(parents=True, exist_ok=True)
    d.to_csv(GEN / "ppg_heart_rate_agreement.csv", index=False)
    return d


def wrist_coverage() -> pd.DataFrame:
    """Fraction of each session (baseline onset to end of T3) covered by valid PPG samples."""
    rows = []
    for sub, ses in SESSIONS:
        t0, t1 = session_window(sub, ses)
        p = physio(sub, ses, "ppg")
        if p is None:
            rows.append({"participant_id": sub, "session_id": ses, "ppg_coverage": 0.0})
            continue
        w = p[(p.time_unix >= t0) & (p.time_unix <= t1)]
        valid = (w[CHANNEL].abs() < SENTINEL).sum()
        rows.append({"participant_id": sub, "session_id": ses, "ppg_coverage": min(1.0, valid / ((t1 - t0) * p.attrs["fs"]))})
    return pd.DataFrame(rows)


PHASES = ("baseline", "T1", "round1", "T2", "round2", "T3")


def _signflip_p(x: np.ndarray) -> float:
    """Exact two-sided sign-flip test of a zero mean over all 2^n sign assignments."""
    x = np.asarray(x, float)
    signs = 1 - 2 * ((np.arange(2 ** len(x))[:, None] >> np.arange(len(x))) & 1)
    return float(np.mean(np.abs(signs @ x) >= abs(x.sum()) - 1e-12))


def _signflip_ci(x: np.ndarray, level: float = 0.95, grid: int = 801) -> tuple[float, float]:
    """Interval for the mean by inverting the exact sign-flip test (all shifts that the test does not reject)."""
    x = np.asarray(x, float)
    span = x.max() - x.min() + 1e-9
    lo, hi = x.min() - 0.1 * span, x.max() + 0.1 * span
    ds = np.unique(np.r_[np.linspace(lo, hi, grid), x, 0.0])
    ds = ds[(ds >= lo) & (ds <= hi)]
    ok = ds[[_signflip_p(x - d) >= 1 - level for d in ds]]
    return float(ok.min()), float(ok.max())


def baseline_settling() -> dict:
    """Slope of wrist skin temperature over the 5-min baseline: 1-min means on the session clock (windows from the
    session start, phase at the window midpoint from the timeline), linear slope per session, averaged per participant;
    mean over participants with the interval of the exact sign-flip test (the same estimand as the companion article)."""
    tl, ss = timeline(), sessions()
    rows = []
    for _, x in ss.iterrows():
        p, ses = x.participant_id, x.session_id
        d = physio(p, ses, "skintemp")
        if d is None:
            continue
        w = tl[(tl.participant_id == p) & (tl.session_id == ses)]
        a0, a1 = pd.Timestamp(x.session_start).timestamp(), pd.Timestamp(x.session_end).timestamp()
        mids, vals, work = [], [], False
        for a in np.arange(a0, a1 - 30, 60.0):
            mid = a + 30
            ph = w[(w.onset_unix <= mid) & (w.offset_unix > mid) & w.phase.isin(PHASES)]
            phase = ph.phase.iloc[0] if len(ph) else "other"
            v = d[(d.time_unix >= a) & (d.time_unix < a + 60)].skin_temperature
            if not len(v):
                continue
            if phase == "baseline":
                mids.append(mid)
                vals.append(float(v.mean()))
            elif phase in ("round1", "round2"):
                work = True
        if len(mids) < 3 or not work:
            continue
        t = (np.asarray(mids) - min(mids)) / 60
        rows.append(dict(participant_id=p, session_id=ses, slope=float(np.polyfit(t, vals, 1)[0])))
    r = pd.DataFrame(rows)
    per = r.groupby("participant_id").slope.mean().to_numpy()
    lo, hi = _signflip_ci(per)
    return dict(mean=float(per.mean()), lo=lo, hi=hi, n=len(per), n_pos=int((per > 0).sum()),
                sessions=len(r), sessions_pos=int((r.slope > 0).sum()))
