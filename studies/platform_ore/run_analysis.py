"""Build the platform article (see README.md): figures and numbers from platform release v2.3.0, then the ORE Word
file and the arXiv package.

Usage:  python run_analysis.py [--figures-only]
"""
import os
import subprocess
import sys
from pathlib import Path

RELEASE = "v2.3.0"                                    # the version the article describes
STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
PLATFORM = ROOT / "platform"
CHECKOUT = ROOT / ".cache" / f"platform-{RELEASE}"


def release_checkout() -> Path:
    """A git worktree of the platform at the release tag (created once, then reused)."""
    if not (CHECKOUT / "app" / "info.js").is_file():
        CHECKOUT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "-C", str(PLATFORM), "worktree", "add", "--detach", str(CHECKOUT), RELEASE], check=True)
    return CHECKOUT


def main() -> None:
    env = {**os.environ, "SYNAPSE_PLATFORM_ROOT": str(release_checkout())}
    steps = ["make_figures.py"] if "--figures-only" in sys.argv else ["make_figures.py", "build_submission.py", "build_arxiv.py"]
    for script in steps:
        subprocess.run([sys.executable, "-B", script], cwd=STUDY / "code", env=env, check=True)


if __name__ == "__main__":
    main()
