"""Round 1 against round 2 per level, through round 1's own spinelib.levels() (so the new levels.json is read by the unchanged reader).

Usage: python compare_r1.py [NEW_LEVELS_JSON]   (default: ../data/levels.json). Prints a markdown table; reads nothing else.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
R1 = HERE.parents[2] / "dg-005-spine-column" / "package"
sys.path.insert(0, str(R1 / "scripts"))
import spinelib as sl  # noqa: E402

KEYS = [("depth", "disc depth"), ("width", "disc width"), ("t_mean", "disc thickness"), ("canal_centre_ap", "canal centre ap"),
        ("canal_inscribed", "canal inscribed d"), ("lamina_back_ap", "lamina back ap"), ("spinous_tip_ap", "spinous tip ap"),
        ("spinous_gap", "spinous gap"), ("facet_ap", "facet ap"), ("facet_ml", "facet ml")]


def rows(path):
    real = sl.load_json
    sl.load_json = lambda p: real(path) if Path(p).name == "levels.json" else real(p)
    try:
        return {lv["level"]: lv for lv in sl.levels("T7/8")}
    finally:
        sl.load_json = real


def fmt(x):
    return "n/m" if x is None else f"{x:.1f}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    new_path = Path(argv[0]) if argv else HERE.parent / "data" / "levels.json"
    old, new = rows(R1 / "data" / "levels.json"), rows(new_path)
    print("| level | " + " | ".join(lab + " (r1 / r2)" for _, lab in KEYS) + " |")
    print("|" + "---|" * (len(KEYS) + 1))
    for name in sl.ORDER:
        cells = [f"{fmt(old[name][k])} / {fmt(new[name][k])}" for k, _ in KEYS]
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
