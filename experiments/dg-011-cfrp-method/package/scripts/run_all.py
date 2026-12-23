"""Run every script of the package in order. Entry point: python run_all.py"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for name in ("score_laminates", "score_forged", "score_fatigue", "score_coverage", "score_hole_size", "basis_table", "claims_numbers", "figure"):
    if not (HERE / f"{name}.py").exists():
        continue
    print(f"== {name}")
    runpy.run_path(str(HERE / f"{name}.py"), run_name="__main__")
