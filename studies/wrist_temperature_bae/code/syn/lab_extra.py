"""Exploratory check added after review (study 1): is the registered rest-to-work rise of wrist skin temperature an
equilibration artefact of the sensor after donning? The work mean is compared with the last 2 min of the 5-min rest
(instead of the whole rest), and the slope of wrist temperature during rest is reported. Participant is the unit; exact
sign-flip test and interval over participants (session means averaged)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import data
from .common import TAB, signflip_ci, signflip_p


def run() -> pd.DataFrame:
    m = data.minutes().copy()
    m["key"] = m.participant_id + "/" + m.session_id
    rows = []
    for key, g in m.dropna(subset=["skin_temp"]).groupby("key"):
        rest = g[g.phase == "baseline"].sort_values("t_mid")
        work = g[g.phase.isin(["round1", "round2"])]
        if len(rest) < 3 or work.empty:
            continue
        t_end = rest.t_mid.max()
        tail = rest[rest.t_mid > t_end - 120]                      # the last two 1-min windows
        slope = np.polyfit((rest.t_mid - rest.t_mid.min()) / 60, rest.skin_temp, 1)[0]
        rows.append(dict(participant_id=g.participant_id.iloc[0], whole=work.skin_temp.mean() - rest.skin_temp.mean(),
                         tail=work.skin_temp.mean() - tail.skin_temp.mean(), rest_slope=slope))
    d = pd.DataFrame(rows).groupby("participant_id").mean()
    out = []
    for c in ("whole", "tail", "rest_slope"):
        lo, hi = signflip_ci(d[c].values)
        out.append(dict(measure=c, est=d[c].mean(), lo=lo, hi=hi, p=signflip_p(d[c].values), n=len(d),
                        n_pos=int((d[c] > 0).sum())))
    r = pd.DataFrame(out)
    r.to_csv(TAB / "labx_rest_tail.tsv", sep="\t", index=False, float_format="%.5g")
    return r


if __name__ == "__main__":
    print(run())
