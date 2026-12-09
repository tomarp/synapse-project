"""Run the Data Descriptor's technical validation: every figure, table and number (see README.md).

Usage:  python run_analysis.py [--only fig1 fig3 tables ...] [--recompute-eeg]
"""
import runpy
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent / "code"
sys.path.insert(0, str(CODE))
sys.argv[0] = str(CODE / "run.py")
runpy.run_path(str(CODE / "run.py"), run_name="__main__")
