"""The living sensor list (memo 148): data/sensors/ is what analysis/sensor_list.py builds, and the body plans carry its rows."""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import sensor_list  # noqa: E402


def test_the_committed_list_is_what_the_sets_and_the_catalogue_say():
    for name, text in sensor_list.build().items():
        assert (ROOT / "data/sensors" / name).read_text(encoding="utf-8") == text, f"data/sensors/{name} is stale: run python analysis/sensor_list.py"


def test_the_list_still_adds_up_to_memo_139():
    """Moved, not changed: 5 mm3 and 0.01 g of the experiment's own rows."""
    rows = lambda p: yaml.safe_load((ROOT / p).read_text(encoding="utf-8"))["segments"]
    a, b = rows("data/sensors/sensor-allowances.yaml"), rows("experiments/dg-010-sensor-set/package/sensor-allowances.yaml")
    assert a.keys() == b.keys() and len(a) == 9
    for seg in a:
        (x,), (y,) = a[seg], b[seg]
        assert x["volume_l"] == y["volume_l"] and x["mass_kg"] == y["mass_kg"] and x["name"] == y["name"], seg


def test_the_mounted_fit_outs_carry_the_rows():
    rows = yaml.safe_load((ROOT / "data/sensors/sensor-allowances.yaml").read_text(encoding="utf-8"))["segments"]
    seen = set()
    for f in sorted((ROOT / "bodyplan/fitouts").glob("*.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        for t in d["tenants"]:
            if t["id"] == "sensors":
                assert t == rows[d["segment"]][0], f.name
                seen.add(d["segment"])
    assert seen == set(rows)
