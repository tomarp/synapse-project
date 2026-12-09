"""Run the results article's analysis (see README.md): registered laboratory pipeline, pre-specified field tests and
the report. Field outcomes stay blind unless SYNAPSE_REPLICATION_UNBLIND=1 and SYNAPSE_VALIDATION_UNBLIND=1 are set.

Usage:  python run_analysis.py [--only STEP ...]
"""
import runpy
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent / "code"
sys.path.insert(0, str(CODE))
sys.argv[0] = str(CODE / "run.py")
runpy.run_path(str(CODE / "run.py"), run_name="__main__")
