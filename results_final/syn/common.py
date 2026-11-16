"""Shared paths, constants, statistics helpers, figure style and the registries of numbers quoted in the two papers.

Every number in either manuscript is computed by this package from the published dataset (and, for Paper 2, the public
data of Hedge et al., 2018) and written to the paper's ``generated/numbers.tex`` as a LaTeX macro (``\\n<Name>``);
nothing is typed by hand. Analysis tables shared by both papers are written to ``TAB`` (outside the repository); each
paper's report copies the tables it relies on into its own ``generated/`` folder.
"""
from __future__ import annotations

import itertools
import json
import os
import re
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]                      # <repo>/results_final
OUTPUT = HERE.parents[1]                                          # project layout: output/{code,dataset,deliverables}
BIDS = Path(os.environ.get("SYNAPSE_BIDS_ROOT", OUTPUT / "dataset" / "SYNAPSE_dataset")).resolve()
DELIV = Path(os.environ.get("SYNAPSE_DELIVERABLES", OUTPUT / "deliverables")).resolve()
P1 = DELIV / "04_results_P1_thermal_acoustic_physiology"         # Paper 1: skin temperature, thermal and acoustic appraisal
P2 = DELIV / "05_results_P2_arousal_habituation"                 # Paper 2: arousal, activation and habituation
CACHE = Path(os.environ.get("SYNAPSE_CACHE", OUTPUT.parent / ".cache" / "results_final")).resolve()
GEN = TAB = CACHE / "tables"                                      # analysis tables shared by both papers
FIG = P1 / "figures"                                              # reset per paper by ``use_paper``
SEED = 20261105

SUBS = [f"sub-P{i:02d}" for i in range(1, 11)]
# task variants analysed for performance, by round (each variant always ran in the same round)
ROUND_TASKS = {1: ["nbackletter", "stroopword", "flankerarrow"], 2: ["nbackdigit", "stroopemoji", "flankerdigit"]}
TASKS = ROUND_TASKS[1] + ROUND_TASKS[2]
# task blocks whose response strategy departed from the instruction (dataset README)
STRATEGY_BLOCKS = {("sub-P04", "ses-A", "stroopemoji"), ("sub-P06", "ses-A", "stroopemoji"),
                   ("sub-P06", "ses-B", "stroopemoji"), ("sub-P09", "ses-A", "stroopemoji"),
                   ("sub-P09", "ses-B", "stroopemoji"), ("sub-P04", "ses-A", "flankerdigit")}
EARLY = {("sub-P01", "ses-A"), ("sub-P02", "ses-A")}              # early platform configuration
SAME_SOUND_ORDER = {"sub-P02"}                                    # soundscape order not reversed between sessions

IEQ_ITEMS = ["thermal_sensation", "thermal_satisfaction", "air_quality_assessment", "air_quality_satisfaction",
             "light_assessment", "light_satisfaction", "acoustic_assessment", "acoustic_satisfaction"]
AFFECT_ITEMS = ["task_difficulty", "task_focus", "relaxation_alertness", "emotional_stability", "task_engagement",
                "cognitive_load", "emotional_valence", "emotional_arousal"]
LABEL = {
    "rt": "Response time", "hr": "Heart rate", "skin_temp": "Wrist skin temperature",
    "face_temp": "Facial temperature", "theta": "Frontal theta power", "alpha": "Frontal alpha power",
    "thermal_sensation": "Thermal sensation", "thermal_satisfaction": "Thermal satisfaction",
    "air_quality_assessment": "Air quality", "air_quality_satisfaction": "Air-quality satisfaction",
    "light_assessment": "Darkness of light", "light_satisfaction": "Light satisfaction",
    "acoustic_assessment": "Quietness", "acoustic_satisfaction": "Acoustic satisfaction",
    "task_difficulty": "Task difficulty", "task_focus": "Focus", "relaxation_alertness": "Alertness",
    "emotional_stability": "Emotional stability", "task_engagement": "Engagement", "cognitive_load": "Cognitive load",
    "emotional_valence": "Valence", "emotional_arousal": "Arousal"}
UNIT = {"rt": "%", "hr": "bpm", "skin_temp": "°C", "face_temp": "°C", "theta": "log$_{10}$ µV²",
        "alpha": "log$_{10}$ µV²"}

# Contrast families and variance sources (fixed order and colour; Okabe-Ito, validated with the dataviz palette checks:
# normal-vision floor passed; the deutan separation of activity and exposure history is 7.6, so both always carry a
# text label). Lighting (orange) and the soundscape (sky blue) also mark the two allocations: between sessions and
# within sessions. The session level, the source that sets the noise of between-session contrasts, is vermillion.
FAMILY = ["task demand", "activity", "exposure history", "lighting", "soundscape"]
FCOL = {"task demand": "#0072B2", "activity": "#009E73", "exposure history": "#CC79A7", "lighting": "#E69F00",
        "soundscape": "#56B4E9", "person": "#8C8C8C", "session": "#D55E00", "occasion": "#D55E00",
        "residual": "#E3E3E3"}
BETWEEN, WITHIN = FCOL["lighting"], FCOL["soundscape"]            # allocation of a condition: between / within sessions
INK, INK2 = "#1A1A1A", "#5A5A5A"
MM = 1 / 25.4
SINGLE, ONEHALF, DOUBLE = 90 * MM, 140 * MM, 190 * MM          # Elsevier column widths


def style() -> None:
    """Journal figure style: Arial, 7.5-pt text, quiet axes (left and bottom spines, outward ticks), no frames."""
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5, "legend.frameon": False, "legend.handlelength": 1.6, "axes.linewidth": 0.7,
        "xtick.major.width": 0.7, "ytick.major.width": 0.7, "xtick.minor.width": 0.5, "ytick.minor.width": 0.5,
        "xtick.major.size": 3, "ytick.major.size": 3, "xtick.minor.size": 1.6, "ytick.minor.size": 1.6,
        "xtick.direction": "out", "ytick.direction": "out", "lines.linewidth": 1.3, "lines.markersize": 4,
        "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "ps.fonttype": 42,
        "svg.fonttype": "none", "figure.dpi": 150, "axes.titleweight": "normal", "axes.titlelocation": "left",
        "axes.titlepad": 4, "axes.labelpad": 3, "axes.edgecolor": "#4D4D4D", "xtick.color": "#4D4D4D",
        "ytick.color": "#4D4D4D", "axes.labelcolor": INK, "text.color": INK, "figure.facecolor": "white",
        "savefig.facecolor": "white", "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold", "mathtext.default": "regular",
    })


def use_paper(paper: Path) -> None:
    """Direct figure output to one paper's ``figures/`` folder."""
    global FIG
    FIG = paper / "figures"


def save(fig: plt.Figure, name: str) -> None:
    """Vector output only: PDF (manuscript) and SVG (editable; text kept as text)."""
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(FIG / f"{name}.svg", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def panel(ax, letter: str, x: float = -0.12, y: float = 1.04) -> None:
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=9.5, fontweight="bold", va="bottom", ha="left")


def tsv(path: Path | str, **kw) -> pd.DataFrame:
    return pd.read_csv(BIDS / path if not Path(path).is_absolute() else path, sep="\t", na_values=["n/a"],
                       keep_default_na=False, **kw)


# --------------------------------------------------------------------------------------------- statistics
SIGNS = {n: np.array(list(itertools.product([1.0, -1.0], repeat=n))) for n in range(2, 13)}


def _signs(n: int) -> np.ndarray:
    if n not in SIGNS:
        SIGNS[n] = np.array(list(itertools.product([1.0, -1.0], repeat=n)))
    return SIGNS[n]


def signflip_p(x) -> float:
    """Exact two-sided sign-flip test of a zero mean over all 2^n sign assignments."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return np.nan
    stat = np.abs(_signs(len(x)) @ x)
    return float(np.mean(stat >= abs(x.sum()) - 1e-12))


def signflip_ci(x, level: float = 0.95, grid: int = 801) -> tuple[float, float]:
    """Confidence interval for the mean by inverting the exact sign-flip test: all shifts d for which the test of
    x - d does not reject at 1 - level (consistent with ``signflip_p`` by construction). With tied values the p-value
    is discontinuous where a shift turns observations into exact zeros, so the test is also evaluated at zero and at
    every observed value; the interval is the range of the accepted shifts."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    span = x.max() - x.min() + 1e-9
    lo, hi = x.min() - 0.1 * span, x.max() + 0.1 * span
    ds = np.unique(np.r_[np.linspace(lo, hi, grid), x, 0.0])
    ds = ds[(ds >= lo) & (ds <= hi)]
    ok = ds[[signflip_p(x - d) >= 1 - level for d in ds]]
    return (float(ok.min()), float(ok.max())) if len(ok) else (np.nan, np.nan)


def boot_ci(x, fun=np.mean, n: int = 4000, seed: int = SEED) -> tuple[float, float]:
    """Percentile bootstrap over participants."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    rng = np.random.default_rng(seed)
    b = np.array([fun(x[rng.integers(0, len(x), len(x))]) for _ in range(n)])
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def t_ci(x) -> tuple[float, float]:
    from scipy import stats
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean() - h), float(x.mean() + h)


def perm_corr(x, y, n: int = 20000, seed: int = SEED) -> tuple[float, float]:
    """Pearson r with a two-sided permutation p-value."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    r = float(np.corrcoef(x, y)[0, 1])
    rng = np.random.default_rng(seed)
    null = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(n)])
    return r, float((np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (n + 1))


# ------------------------------------------------------------------------------------------- numbers registry
class Numbers:
    """Values quoted in the manuscript; written as JSON (for checking) and LaTeX macros (for the text)."""

    DIGITS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]

    def __init__(self, paper: Path) -> None:
        self.paper = paper
        self.values: dict[str, str] = {}

    def set(self, key: str, value, fmt: str = "{}") -> None:
        key = re.sub(r"\d", lambda m: self.DIGITS[int(m.group())], key)
        if not re.fullmatch(r"[A-Za-z]+", key):
            raise ValueError(f"macro names must be letters only: {key}")
        if isinstance(value, str):
            self.values[key] = value
        else:
            s = fmt.format(value)
            if s.startswith("-") and float(s) == 0:                       # no '-0.0'
                s = s[1:]
            self.values[key] = s.replace("-", "$-$", 1) if s.startswith("-") else s

    def p(self, key: str, p: float) -> None:
        """p-values with their relation, for use after an italic p: '= 0.012' or '< 0.001'."""
        self.set(key, "$<$~0.001" if p < 0.001 else f"=~{p:.3f}")

    def write(self) -> None:
        """Write all values of this run (no carry-over from earlier runs, so stale macros cannot survive)."""
        gen = self.paper / "generated"
        gen.mkdir(parents=True, exist_ok=True)
        (gen / "numbers.json").write_text(json.dumps(dict(sorted(self.values.items())), indent=1, ensure_ascii=False) + "\n")
        (gen / "numbers.tex").write_text(
            "% Generated by output/code/results_final; do not edit by hand.\n"
            + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in sorted(self.values.items())))


NUM1, NUM2 = Numbers(P1), Numbers(P2)
