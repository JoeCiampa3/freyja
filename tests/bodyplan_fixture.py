"""A synthetic repo-shaped root for the body plan tests (body plans brief 1, T1 and T2). Not a test module.

Three made-up segments with tiny ledgers and section tables, one joint record, a policy, allowances, three split sets and three fit-outs:

- seg.alpha (midline): usable 10 l (t5), sheet 5 kg, length 200 mm, widest 2 x 100 mm left-right, 2 x 60 mm front-back
- seg.beta (midline): usable 2 l, sheet 2 kg, length 100 mm, 2 x 50 by 2 x 40
- seg.gamma (bilateral, ledger gamma_R): usable 1 l, sheet 1 kg, length 150 mm, 2 x 30 by 2 x 30; no fit-out, so it is outside the scope
- jnt.knuckle between alpha and gamma, hinges knuckle_fe and knuckle_aa

`make(root)` writes the whole fixture and returns the root; tests then overwrite single files with `write_yaml`.
"""
from __future__ import annotations

from pathlib import Path

import yaml

POLICY = {"schema": "bodyplan-policy/1", "fill_clear": 0.75, "fill_tight": 0.85, "shell": "t5", "clearance_mm": 5.0, "max_plans": 1000}

RECORDS = {
    "seg.alpha": {"schema": "thread-record/2", "id": "seg.alpha", "kind": "segment", "status": "active", "body": "alpha", "purpose": "fixture"},
    "seg.beta": {"schema": "thread-record/2", "id": "seg.beta", "kind": "segment", "status": "active", "body": "beta", "purpose": "fixture"},
    "seg.gamma": {"schema": "thread-record/2", "id": "seg.gamma", "kind": "segment", "status": "active", "body": "gamma", "purpose": "fixture",
                  "sides": ["left", "right"]},
    "jnt.knuckle": {"schema": "thread-record/2", "id": "jnt.knuckle", "kind": "joint", "status": "active", "purpose": "fixture",
                    "hinges": ["knuckle_fe", "knuckle_aa"], "sides": ["left", "right"]},
}

# name: (ledger stem, usable l, sheet kg, length mm, hw_left = hw_right, hw_ant = hw_post)
LEDGERS = {"alpha": ("alpha", 10.0, 5.0, 200.0, 100.0, 60.0), "beta": ("beta", 2.0, 2.0, 100.0, 50.0, 40.0),
           "gamma": ("gamma_R", 1.0, 1.0, 150.0, 30.0, 30.0)}

ALLOWANCES = {"schema": "allowances/1", "segments": {
    "seg.alpha": [{"id": "frame", "name": "Alpha frame", "volume_l": 1.0, "mass_kg": 1.0, "confidence": "estimate", "source": "fixture"}],
    "seg.beta": [{"id": "skin", "name": "Beta skin", "volume_l": 0.0, "mass_kg": 0.5, "confidence": "estimate", "source": "fixture"}],
}}

SPLITS = {
    "sys.box": {"schema": "split-set/1", "subject": "sys.box", "summary": "Where the box sits.", "splits": [
        {"id": "sp.box.alpha", "status": "proposed", "summary": "Box in alpha.", "source": "fixture", "answers": None,
         "hosts": {"seg.alpha": [{"id": "box", "name": "Box", "volume_l": 4.0, "mass_kg": 2.0, "confidence": "known", "source": "fixture"}]}},
        {"id": "sp.box.beta", "status": "proposed", "summary": "Box in beta.", "source": "fixture",
         "hosts": {"seg.beta": [{"id": "box", "name": "Box", "volume_l": 1.0, "mass_kg": 2.0, "confidence": "known", "source": "fixture"}]}},
    ]},
    "sys.rod": {"schema": "split-set/1", "subject": "sys.rod", "summary": "A rod that takes room.", "splits": [
        {"id": "sp.rod.alpha", "status": "proposed", "summary": "Rod in alpha.", "source": "fixture",
         "hosts": {"seg.alpha": [{"id": "rod", "name": "Rod", "primitive": {"type": "cylinder", "diameter": 40, "length": 90}, "mass_kg": 0.5,
                                  "confidence": "known", "source": "fixture"}]}},
    ]},
    "jnt.knuckle": {"schema": "split-set/1", "subject": "jnt.knuckle", "summary": "The knuckle.", "splits": [
        {"id": "sp.knuckle.alpha-drives", "status": "proposed", "summary": "Driven from alpha.", "source": "fixture",
         "drives": {"knuckle_fe": "proximal", "knuckle_aa": "passive"},
         "hosts": {"seg.alpha": [{"id": "unit", "name": "Knuckle unit", "volume_l": 0.5, "mass_kg": 0.4, "count": 2, "confidence": "estimate",
                                  "source": "fixture"}],
                   "seg.gamma": []}},
    ]},
}

FITOUTS = {
    "fo.alpha.a": {"schema": "fitout/1", "id": "fo.alpha.a", "segment": "seg.alpha", "status": "proposed", "summary": "Alpha A.", "source": "fixture",
                   "supports": {"sys.box": ["sp.box.alpha"], "sys.rod": ["sp.rod.alpha"], "jnt.knuckle": ["sp.knuckle.alpha-drives"]},
                   "tenants": []},
    "fo.alpha.b": {"schema": "fitout/1", "id": "fo.alpha.b", "segment": "seg.alpha", "status": "proposed", "summary": "Alpha B, no box.", "source": "fixture",
                   "supports": {"sys.box": [], "sys.rod": ["sp.rod.alpha"], "jnt.knuckle": ["sp.knuckle.alpha-drives"]},
                   "tenants": [{"id": "plate", "name": "Plate", "primitive": {"type": "box", "half": [20, 20, 5]}, "mass_kg": 0.2, "confidence": "known",
                                "source": "fixture"}]},
    "fo.beta.a": {"schema": "fitout/1", "id": "fo.beta.a", "segment": "seg.beta", "status": "proposed", "summary": "Beta A.", "source": "fixture",
                  "supports": {"sys.box": ["sp.box.beta"]}, "tenants": []},
}


def write_yaml(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8", newline="\n")
    return path


def write_ledger(root: Path, name: str, stem: str, usable: float, sheet: float, length: float, hw_lr: float, hw_ap: float):
    env = root / "data" / "envelope"
    write_yaml(env / f"{stem}.yaml", {"segment": name, "inner_volume_l": {"t3": usable * 1.1, "t5": usable}, "sheet_mass_kg": sheet,
                                       "length_mm": length, "sections_csv": f"{stem}_sections.csv"})
    rows = ["# GENERATED fixture", "s_mm,area_mm2,hw_ant_mm,hw_post_mm,hw_left_mm,hw_right_mm"]
    for i, s in enumerate((0.0, length / 2, length)):
        k = 1.0 if i == 1 else 0.8          # the middle station is the widest
        rows.append(f"{s},1.0,{hw_ap * k},{hw_ap * k},{hw_lr * k},{hw_lr * k}")
    (env / f"{stem}_sections.csv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def write_limb_ledger(root: Path, name: str, stem: str, usable: float, sheet: float, length: float, hw_ml: float, hw_ap: float):
    """A limb-style ledger: its section table has hw_med / hw_lat columns where a trunk table has hw_left / hw_right."""
    env = root / "data" / "envelope"
    write_yaml(env / f"{stem}.yaml", {"segment": name, "inner_volume_l": {"t3": usable * 1.1, "t5": usable}, "sheet_mass_kg": sheet,
                                       "length_mm": length, "sections_csv": f"{stem}_sections.csv"})
    rows = ["# GENERATED fixture", "s_mm,area_mm2,hw_ant_mm,hw_post_mm,hw_med_mm,hw_lat_mm"]
    for s in (0.0, length / 2, length):
        rows.append(f"{s},1.0,{hw_ap},{hw_ap},{hw_ml},{hw_ml}")
    (env / f"{stem}_sections.csv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


# Memo 110 (Harmonia on every segment): a limb below gamma. seg.delta is bilateral with a limb-style ledger (usable 0.5 l, sheet 0.5 kg,
# length 120 mm, 2 x 20 by 2 x 20); jnt.pin joins gamma and delta, and its two splits put one 0.3 l, 0.2 kg motor on either side of it.
# add_limbs() brings gamma into scope with fo.gamma.a, so the fixture's three plans become six.
LIMB_RECORDS = {
    "seg.delta": {"schema": "thread-record/2", "id": "seg.delta", "kind": "segment", "status": "active", "body": "delta", "purpose": "fixture",
                  "sides": ["left", "right"]},
    "jnt.pin": {"schema": "thread-record/2", "id": "jnt.pin", "kind": "joint", "status": "active", "purpose": "fixture", "hinges": ["pin_fe"],
                "sides": ["left", "right"]},
}
PIN_MOTOR = {"id": "motor", "name": "Pin motor", "volume_l": 0.3, "mass_kg": 0.2, "confidence": "known", "source": "fixture"}
LIMB_SPLITS = {"jnt.pin": {"schema": "split-set/1", "subject": "jnt.pin", "summary": "The pin.", "splits": [
    {"id": "sp.pin.gamma", "status": "proposed", "summary": "Pin driven from gamma.", "source": "fixture",
     "hosts": {"seg.gamma": [PIN_MOTOR], "seg.delta": []}},
    {"id": "sp.pin.delta", "status": "proposed", "summary": "Pin driven from delta.", "source": "fixture",
     "hosts": {"seg.gamma": [], "seg.delta": [PIN_MOTOR]}},
]}}
LIMB_FITOUTS = {
    "fo.gamma.a": {"schema": "fitout/1", "id": "fo.gamma.a", "segment": "seg.gamma", "status": "proposed", "summary": "Gamma A.", "source": "fixture",
                   "supports": {"jnt.knuckle": ["sp.knuckle.alpha-drives"], "jnt.pin": ["sp.pin.gamma", "sp.pin.delta"]}, "tenants": []},
    "fo.delta.a": {"schema": "fitout/1", "id": "fo.delta.a", "segment": "seg.delta", "status": "proposed", "summary": "Delta A.", "source": "fixture",
                   "supports": {"jnt.pin": ["sp.pin.gamma", "sp.pin.delta"]}, "tenants": []},
}


def add_limbs(root) -> Path:
    root = Path(root)
    for rid, rec in LIMB_RECORDS.items():
        write_yaml(root / "thread" / "records" / f"{rid}.yaml", rec)
    write_limb_ledger(root, "delta", "delta_R", 0.5, 0.5, 120.0, 20.0, 20.0)
    bp = root / "bodyplan"
    for subject, data in LIMB_SPLITS.items():
        write_yaml(bp / "splits" / f"{subject}.yaml", data)
    for fid, data in LIMB_FITOUTS.items():
        write_yaml(bp / "fitouts" / f"{fid}.yaml", data)
    return root


def make(root) -> Path:
    root = Path(root)
    for rid, rec in RECORDS.items():
        write_yaml(root / "thread" / "records" / f"{rid}.yaml", rec)
    for name, spec in LEDGERS.items():
        write_ledger(root, name, *spec)
    bp = root / "bodyplan"
    write_yaml(bp / "policy.yaml", POLICY)
    write_yaml(bp / "allowances.yaml", ALLOWANCES)
    for subject, data in SPLITS.items():
        write_yaml(bp / "splits" / f"{subject}.yaml", data)
    for fid, data in FITOUTS.items():
        write_yaml(bp / "fitouts" / f"{fid}.yaml", data)
    return root
