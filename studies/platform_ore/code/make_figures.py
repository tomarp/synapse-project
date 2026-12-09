"""Figures and numbers of the software paper on the SYNAPSE experiment platform.

Reads the platform repository (tomarp/synapse-platform), its built-in protocol and media, and the SYNAPSE dataset's
description of the original soundscapes; writes figures/ and source/generated/ of the software paper. The generator check, the
storage measurement and the screenshots are scripts in the platform repository (paper/); run them first with
SYNAPSE_PAPER_OUT=<paper>/source/generated (measure_storage.py) and SYNAPSE_PAPER_OUT=<paper>/source (take_screenshots.py,
which writes source/screens/).
Paths default to the project layout and can be overridden with SYNAPSE_PLATFORM_ROOT, SYNAPSE_BIDS_ROOT and
SYNAPSE_SWP_OUT.

Usage (from this folder):  python make_figures.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy import signal
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent                                               # studies/platform_ore
ROOT = STUDY.parents[1]                                           # project folder: data/, studies/, platform/
PLATFORM = Path(os.environ.get("SYNAPSE_PLATFORM_ROOT", ROOT / "platform")).resolve()
BIDS = Path(os.environ.get("SYNAPSE_BIDS_ROOT", ROOT / "data" / "dataset" / "SYNAPSE_dataset")).resolve()
PAPER = Path(os.environ.get("SYNAPSE_SWP_OUT", STUDY / "manuscript")).resolve()
FIG, GEN = PAPER / "figures", PAPER / "source" / "generated"
sys.path.insert(0, str(ROOT / "code" / "prepare_dataset" / "src"))
sys.path.insert(0, str(ROOT / "studies" / "data_descriptor_sdata" / "code"))
from ddval.common import C, DOUBLE, NUM, panel, style  # noqa: E402
from synapse_curation.stimuli import characterise  # noqa: E402

NUM.__init__()


def save(fig, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", pad_inches=0.02, dpi=300)
    plt.close(fig)


def box(ax, x, y, w, h, title, lines, fc="white"):
    """A component: bold title and left-aligned lines, sized by the caller."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", fc=fc, ec="#333333", lw=0.6))
    ax.text(x + 0.012, y + h - 0.035, title, ha="left", va="top", fontsize=6.3, fontweight="bold")
    ax.text(x + 0.012, y + h - 0.115, "\n".join(lines), ha="left", va="top", fontsize=5.3, linespacing=1.35)


def arrow(ax, a, b, text="", side="above"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, lw=0.7, color="#333333", shrinkA=0, shrinkB=0))
    if text:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if abs(a[1] - b[1]) < 1e-6:
            ax.text(mx, my + (0.022 if side == "above" else -0.022), text, fontsize=5, color="#555555", ha="center",
                    va="bottom" if side == "above" else "top")
        else:
            ax.text(mx + 0.008, my, text, fontsize=5, color="#555555", ha="left", va="center")


# ------------------------------------------------------------------------------------------- Fig. 1 architecture
def fig_architecture() -> None:
    fig, ax = plt.subplots(figsize=(DOUBLE, 72 / 25.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    W, H, top, bot = 0.208, 0.40, 0.555, 0.04
    xs = [0.0, 0.264, 0.528, 0.792]
    blue, yellow, violet, green, orange, grey = "#E6F0FA", "#FFF6DC", "#F1EAF6", "#E6F4EC", "#FCEBDF", "#F2F2F2"
    box(ax, xs[0], top, W, H, "Designer", ["templates, step library", "questionnaire editor", "conditions, audio slots",
                                          "validation, duration estimate", "preview a step, test run"], violet)
    box(ax, xs[1], top, W, H, "Protocol (JSON)", ["format synapse-protocol/1", "settings, session fields", "(conditions), audio slots,",
                                                 "ordered steps; questionnaires", "as separate JSON files"], yellow)
    box(ax, xs[2], top, W, H, "Start page", ["participant and session IDs", "condition values", "random 31-bit seed drawn",
                                            "random-order groups", "  \u2192 step order (stored)"], blue)
    box(ax, xs[3], top, W, H, "Runner", ["per-step generator:", "  mulberry32(seed + 7919(i+1))", "theme and audio by condition",
                                        "skip, back, jump, leave/resume", "  \u2192 step_end outcome, attempt"], blue)
    box(ax, xs[3], bot, W, H, "Step modules", ["message, baseline,", "questionnaire, n-back, Stroop,", "flanker, visual",
                                              "onset: performance.now() two", "frames after display (images", "decoded first)"], blue)
    box(ax, xs[2], bot, W, H, "Browser storage", ["localStorage: sessions, saved", "after every trial, answer and", "event; protocols",
                                                 "IndexedDB: uploaded audio"], green)
    box(ax, xs[1], bot, W, H, "Export and Data page", ["one ZIP per session:", "_trials.csv, _questionnaires.csv,",
                                                      "_events.csv, _session.json", "per-task summary; all sessions", "as combined tables"], orange)
    box(ax, xs[0], bot, W, H, "Modes", ["live session: stored", "demo: stored, flagged as demo", "try-out, step preview,",
                                       "test run: not stored"], grey)
    y_top, y_bot = top + H / 2, bot + H / 2
    arrow(ax, (xs[0] + W, y_top), (xs[1], y_top), "save")
    arrow(ax, (xs[1] + W, y_top), (xs[2], y_top), "load")
    arrow(ax, (xs[2] + W, y_top), (xs[3], y_top), "start")
    arrow(ax, (xs[3] + W / 2, top), (xs[3] + W / 2, bot + H), "run step")
    arrow(ax, (xs[3], y_bot), (xs[2] + W, y_bot), "record")
    arrow(ax, (xs[2], y_bot), (xs[1] + W, y_bot), "export")
    save(fig, "fig1_architecture")


# ------------------------------------------------------------------------------------------- Fig. 2 screenshots
def fig_screens() -> None:
    """Screenshots made by take_screenshots.py from the release: designer, start page, running task, Data page."""
    d = PAPER / "source" / "screens"
    shots = [mpimg.imread(d / f"{n}.png") for n in ("designer", "start", "task", "data")]
    ar = shots[0].shape[0] / shots[0].shape[1]
    fig = plt.figure(figsize=(DOUBLE, DOUBLE * ar * 1.06))
    gs = fig.add_gridspec(2, 2, hspace=0.09, wspace=0.03, left=0, right=1, bottom=0, top=0.97)
    for k, img in enumerate(shots):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        ax.imshow(img)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.4)
            sp.set_color("#999999")
        panel(ax, "abcd"[k], x=0.0, y=1.01)
    save(fig, "fig2_screens")


# ------------------------------------------------------------------------------------------- Fig. 3 protocol
TYPE_COL = {"message": "#D9D9D9", "questionnaire": "#EDE3F3", "baseline": "#BDBDBD", "nback": C["sky"],
            "stroop": C["sky"], "flanker": C["sky"], "visual": C["sky"]}


def fig_protocol() -> None:
    p = json.loads((PLATFORM / "protocols" / "synapse_full_session.json").read_text())
    steps = p["steps"]
    fig, ax = plt.subplots(figsize=(DOUBLE, 52 / 25.4))
    ax.set_xlim(-0.5, len(steps) - 0.5)
    ax.set_ylim(-1.72, 0.62)
    ax.axis("off")
    for i, s in enumerate(steps):
        ax.add_patch(FancyBboxPatch((i - 0.45, -0.35), 0.9, 0.7, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc=TYPE_COL[s["type"]], ec="black", lw=0.5))
        ax.text(i, 0.12, s["id"].replace("_", "\n"), ha="center", va="center", fontsize=4.9, fontweight="bold")
        detail = {"nback": lambda s: f"{len(s['levels'])}×{s['trials_per_level']}", "stroop": lambda s: f"{s['trials']}",
                  "flanker": lambda s: f"{s['trials']}", "visual": lambda s: "all items",
                  "baseline": lambda s: f"{s['duration_s'] // 60} min", "questionnaire": lambda s: "form",
                  "message": lambda s: ""}[s["type"]](s)
        ax.text(i, -0.22, detail, ha="center", va="center", fontsize=4.6)
        if s.get("audio"):
            ax.plot([i - 0.45, i + 0.45], [-0.5, -0.5], color=C["people"] if s["audio"] == "round1" else C["traffic"], lw=2.2,
                    solid_capstyle="butt")
        if s.get("time_limit_s"):
            ax.text(i, 0.47, f"≤{s['time_limit_s'] // 60} min", ha="center", fontsize=4.5, color=C["grey"])
    first = {slot: next(i for i, st in enumerate(steps) if st.get("audio") == slot) for slot in ("round1", "round2")}
    ax.text(first["round1"] - 0.45, -0.72, "audio slot round1", color=C["people"], fontsize=5.5)
    ax.text(first["round2"] - 0.45, -0.72, "audio slot round2", color=C["traffic"], fontsize=5.5)
    slots = p["audio_slots"]
    txt = ("Session fields: " + ", ".join(f"{f['id']} ∈ {{{', '.join(f['options'])}}}" for f in p["session_fields"])
           + "\nround1 ← " + ", ".join(f"{k}: {v}" for k, v in slots["round1"]["map"].items())
           + "\nround2 ← " + ", ".join(f"{k}: {v}" for k, v in slots["round2"]["map"].items())
           + f"\ntheme ← {p['settings']['theme_field']}: " + ", ".join(f"{k} → {v}" for k, v in p["settings"]["theme_map"].items())
           + f";  on time limit: {p['settings']['on_timeout']}")
    ax.text(-0.45, -0.98, txt, fontsize=5.3, va="top", family="monospace", linespacing=1.45)
    save(fig, "fig4_protocol")
    NUM.set("ProtocolSteps", len(steps))


# ------------------------------------------------------------------------------------------- Fig. 4 noise check
PAIRS = [("People_Defi.wav", "cafeteria_babble_spectrum_noise.wav", "Cafeteria babble", C["people"]),
         ("Road_Traffic_Noise.wav", "road_traffic_spectrum_noise.wav", "Road traffic", C["traffic"])]


RAW_SOUNDSCAPES = Path(os.environ.get("SYNAPSE_RAW_SOUNDSCAPES", ROOT / "data" / "raw" / "stimuli" / "soundscapes"))


def _bands(x: np.ndarray, fs: int) -> tuple[np.ndarray, np.ndarray]:
    from synapse_curation.stimuli import third_octave
    b = third_octave(x, fs)
    keys = [k for k in b if 50 <= float(k) <= 16000]
    return np.array([float(k) for k in keys]), np.array([b[k] for k in keys])


def _coherence_bands(x: np.ndarray, fs: int, centres: np.ndarray) -> np.ndarray:
    """Magnitude-squared coherence of the two channels (Welch, 8192-point segments), averaged per 1/3-octave band."""
    f, c = signal.coherence(x[:, 0], x[:, 1], fs=fs, nperseg=8192)
    return np.array([c[(f >= fc / 2 ** (1 / 6)) & (f < fc * 2 ** (1 / 6))].mean() for fc in centres])


def fig_noise() -> None:
    """Per-channel band levels and inter-channel coherence of the original recordings (not distributed; checked against the
    dataset's SHA-256) and of the substitutes shipped with the platform."""
    orig = {f["file"].split("/")[-1]: f for f in json.loads((BIDS / "stimuli" / "soundscapes.json").read_text())["files"]}
    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE, 100 / 25.4), gridspec_kw={"wspace": 0.28, "hspace": 0.45,
                                                                               "height_ratios": [1.6, 1]})
    coh_low_sub = []
    for k, (o_name, s_name, label, col) in enumerate(PAIRS):
        o_path, s_path = RAW_SOUNDSCAPES / o_name, PLATFORM / "media" / "audio" / s_name
        if hashlib.sha256(o_path.read_bytes()).hexdigest() != orig[o_name]["sha256"]:
            raise SystemExit(f"{o_path} differs from the recording characterised in the dataset")
        xo, fo = sf.read(o_path)
        xs, fs_ = sf.read(s_path)
        so = characterise(s_path)
        ax = axes[0, k]
        diffs = []
        for ch, ls in ((0, "-"), (1, "--")):
            f, lo = _bands(xo[:, ch], fo)
            _, lsub = _bands(xs[:, ch], fs_)
            diffs.append(lsub - lo)
            side = "left" if ch == 0 else "right"
            ax.plot(f, lo, color="black", lw=0.9, ls=ls, label=f"original, {side}")
            ax.plot(f, lsub, color=col, lw=0.9, ls=ls, label=f"substitute, {side}")
        d = np.abs(np.concatenate(diffs))
        _, mono_o = _bands(xo.mean(axis=1), fo)
        _, mono_s = _bands(xs.mean(axis=1), fs_)
        m = lambda v: f"{v:.2f}".replace("-", "\u2212")              # noqa: E731  (true minus sign)
        ax.set_xscale("log")
        ax.set_xticks([63, 250, 1000, 4000, 16000], ["63", "250", "1k", "4k", "16k"])
        ax.set_ylabel("Band level (dBFS)")
        ax.set_title(label, fontsize=6.5)
        ax.text(0.03 if k else 0.33, 0.04,
                f"per channel: max |Δ| = {d.max():.1f} dB\nL$_A$: {m(orig[o_name]['level_dBFS_A_weighted'])} vs "
                f"{m(so['level_dBFS_A_weighted'])} dBFS\nILD: {m(orig[o_name]['interaural_level_difference_dB'])} vs "
                f"{m(so['interaural_level_difference_dB'])} dB", transform=ax.transAxes, fontsize=5.3, va="bottom", ha="left")
        if k == 0:
            ax.legend(loc="upper right", fontsize=4.8, ncol=1, handlelength=2.2)
        panel(ax, "ab"[k], x=-0.17)
        cax = axes[1, k]
        co, cs = _coherence_bands(xo, fo, f), _coherence_bands(xs, fs_, f)
        cax.plot(f, co, color="black", lw=0.9, marker="o", ms=1.8, label="original")
        cax.plot(f, cs, color=col, lw=0.9, marker="s", ms=1.8, label="substitute")
        cax.set_xscale("log")
        cax.set_xticks([63, 250, 1000, 4000, 16000], ["63", "250", "1k", "4k", "16k"])
        cax.set_ylim(-0.03, 1.03)
        cax.set_xlabel("1/3-octave band centre frequency (Hz)")
        cax.set_ylabel("Coherence L–R")
        if k == 0:
            cax.legend(loc="upper right", fontsize=5)
        panel(cax, "cd"[k], x=-0.17)
        key = "Babble" if k == 0 else "Traffic"
        low = f <= 250
        NUM.set(f"Noise{key}MaxDiff", d.max(), "{:.1f}")
        NUM.set(f"Noise{key}MeanDiff", d.mean(), "{:.1f}")
        NUM.set(f"Noise{key}MonoDiff", np.abs(mono_s - mono_o).max(), "{:.1f}")
        NUM.set(f"Noise{key}CohLow", co[low].mean(), "{:.2f}")
        NUM.set(f"Noise{key}LADiff", abs(orig[o_name]["level_dBFS_A_weighted"] - so["level_dBFS_A_weighted"]), "{:.2f}")
        coh_low_sub.append(cs[low].max())
    NUM.set("NoiseSubstCohMax", max(coh_low_sub), "{:.2f}")
    save(fig, "fig5_noise")


# ------------------------------------------------------------------------------------------- Fig. 5 generators
def fig_generators() -> None:
    """Realised n-back target counts over 10,000 seeds (from generator_properties.js, which runs the platform code)."""
    g = json.loads((GEN / "generator_properties.json").read_text())
    fig, ax = plt.subplots(figsize=(89 / 25.4, 50 / 25.4))
    cols = {"1": C["sky"], "2": C["cool"], "3": C["traffic"]}
    for k, (n, d) in enumerate(g["nback"].items()):
        v = np.array(d["targets"])
        vals, counts = np.unique(v, return_counts=True)
        ax.bar(vals + (k - 1) * 0.27, 100 * counts / len(v), width=0.27, color=cols[n], label=f"{n}-back")
        NUM.set(f"NbackTargets{['One', 'Two', 'Three'][k]}Min", int(v.min()))
        NUM.set(f"NbackTargets{['One', 'Two', 'Three'][k]}Max", int(v.max()))
    ax.axvline(18, color="black", lw=0.6, ls="--")
    ax.text(18.45, ax.get_ylim()[1] * 0.97, "planned:\n0.3 × 60", fontsize=5.5, va="top", ha="center")
    ax.set_xticks(range(15, 19))
    ax.set_xlabel("Targets in a 60-trial n-back list")
    ax.set_ylabel(f"Lists (%), {g['seeds']:,} seeds")
    ax.legend(fontsize=5.5, loc="upper left")
    save(fig, "fig3_generators")
    NUM.set("GenSeeds", f"{g['seeds']:,}".replace(",", "{,}"))
    NUM.set("GenNbackViolations", sum(d["nontarget_repeats"] + d["target_mismatches"] + d["early_targets"] for d in g["nback"].values()))
    NUM.set("GenStroopTrials", f"{g['stroop_word']['trials']:,}".replace(",", "{,}"))
    NUM.set("GenStroopCongruent", g["stroop_word"]["congruent"] + g["stroop_emoji"]["congruent"])
    NUM.set("GenEmojiInk", 100 * g["stroop_emoji"]["emoji_matches_ink_fraction"], "{:.1f}")
    NUM.set("GenFlankerUnbalanced", sum(d["unbalanced_lists"] for d in g["flanker"].values()))
    NUM.set("GenFlankerWrong", sum(d["wrong_correct_response"] for d in g["flanker"].values()))
    NUM.set("GenReproPairs", g["reproducibility"]["pairs"])
    NUM.set("GenReproIdentical", g["reproducibility"]["identical_same_seed"])
    NUM.set("GenReproDistinct", g["reproducibility"]["distinct_adjacent_seed"])


# ------------------------------------------------------------------------------------------- repository metrics
def metrics() -> None:
    files = subprocess.run(["git", "ls-files"], cwd=PLATFORM, capture_output=True, text=True, check=True).stdout.split()
    loc = {}
    for f in files:
        ext = Path(f).suffix
        if ext in (".js", ".py", ".css", ".html"):
            with open(PLATFORM / f, encoding="utf-8") as fh:
                loc[ext] = loc.get(ext, 0) + sum(1 for line in fh if line.strip())
    app_js = sum(sum(1 for line in open(PLATFORM / f, encoding="utf-8") if line.strip()) for f in files if f.startswith("app/") and f.endswith(".js"))
    NUM.set("LocAppJS", f"{app_js:,}".replace(",", "{,}"))
    NUM.set("LocCSS", f"{loc.get('.css', 0):,}".replace(",", "{,}"))
    NUM.set("NAppModules", sum(1 for f in files if f.startswith("app/") and f.endswith(".js")))
    NUM.set("NMediaFiles", sum(1 for f in files if f.startswith("media/")))
    unit = (PLATFORM / "tests" / "unit_test.js").read_text()
    NUM.set("NUnitTests", len(re.findall(r"^Deno\.test\(", unit, flags=re.M)))
    e2e = (PLATFORM / "tests" / "e2e_test.py").read_text()
    NUM.set("NEndToEnd", len(re.findall(r"^        # \d+ -- ", e2e, flags=re.M)))
    NUM.set("NEngines", len(re.search(r"ENGINES = \(([^)]*)\)", e2e).group(1).split(",")))
    proto = (PLATFORM / "app" / "protocol.js").read_text()
    st = proto[proto.index("export const STEP_TYPES"):]
    variants = re.findall(r"variant: sel\('[^']*', '\w+', \{([^}]*)\}\)", st)            # task step types with variants
    NUM.set("NTaskTypes", len(variants))
    NUM.set("NTaskVariants", sum(len(re.findall(r"(\w+): '", v)) for v in variants))
    NUM.set("NTemplates", 1 + len(re.findall(r"^\s+key: '", (PLATFORM / "app" / "templates.js").read_text(), flags=re.M)))  # + SYNAPSE
    words = "zero one two three four five six seven eight nine ten eleven twelve".split()
    for k in ("NTaskVariants", "NTaskTypes", "NTemplates", "NUnitTests", "NEndToEnd", "NEngines"):   # prose forms
        w = words[int(NUM.values[k])]
        NUM.set(k + "Word", w)
        NUM.set(k + "WordCap", w.capitalize())
    stim = (PLATFORM / "app" / "stimuli.js").read_text()
    n_shape = int(re.search(r"export const VISUAL_SHAPE = Array\.from\(\{ length: (\d+) \}", stim).group(1))
    shape_validity = re.search(r"const SHAPE_VALIDITY = \{([^}]*)\}", stim).group(1)
    NUM.set("VerifiableShape", n_shape - shape_validity.count("'indeterminate'"))   # nominal or duplicate_consistent
    storage = json.loads((GEN / "storage.json").read_text())
    NUM.set("StorageKChars", round(storage["session_chars"] / 1000))
    NUM.set("StorageTrials", storage["trials"])
    NUM.set("StorageAnswers", storage["answers"])
    NUM.set("StorageSessionsFive", int(5_000_000 // storage["session_chars"]))
    NUM.set("NQuestionnaireItems", sum(len(sec["items"]) for f in files if f.startswith("questionnaires/") and f.endswith(".json")
                                       for sec in json.loads((PLATFORM / f).read_text())["sections"]))


def main() -> None:
    style()
    fig_architecture()
    fig_screens()
    fig_protocol()
    fig_noise()
    subprocess.run(["deno", "run", "--allow-read", "--allow-write", "--allow-env", str(PLATFORM / "paper" / "generator_properties.js")],
                   check=True, capture_output=True, env={**os.environ, "SYNAPSE_PAPER_OUT": str(GEN)})
    fig_generators()
    metrics()
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "numbers.tex").write_text("% Generated by software_paper/make_figures.py; do not edit by hand.\n"
                                     + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in sorted(NUM.values.items())))
    (GEN / "numbers.json").write_text(json.dumps(NUM.values, indent=1, ensure_ascii=False) + "\n")
    print(f"figures: {FIG}")


if __name__ == "__main__":
    main()
