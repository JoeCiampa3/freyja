"""Host side of the hand-fitting document (memo 155).

    python cad/bodyplan_sandbox/run_fusion.py build --out DIR --bones DIR   new document from plan.json; --bones is cad/workbench/mesh of a clone that has them
    python cad/bodyplan_sandbox/run_fusion.py skin OBJ --out DIR            swap the body skin for a MakeHuman export (decimetres), e.g. data/makehuman/freyja-body-v4.obj
    python cad/bodyplan_sandbox/run_fusion.py discard --out DIR             close a build that was never saved

Needs Fusion running with its MCP server. Both work only in the document this tool made. --out must lie outside the repo.
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from cad import transport                                                # noqa: E402

transport.ADDIN = HERE
transport.TIMEOUT_S = 600
PLAN = HERE / "plan.json"
SKIN = ROOT / "cad/workbench/mesh/freyja-body-v3-workbench.obj"
BONES = [("Ribs", "ribcage/freyja-ribcage-ribs.obj", True), ("Rib cartilage", "ribcage/freyja-ribcage-cartilage.obj", True), ("Breastbone", "ribcage/freyja-ribcage-sternum.obj", True),
         ("Vertebrae T1 to L1", "ribcage/freyja-ribcage-spine.obj", True), ("Vertebrae L2 to L5", "skeleton/freyja-skeleton-lumbar.obj", True), ("Discs", "skeleton/freyja-skeleton-discs.obj", True),
         ("Pelvis", "skeleton/freyja-skeleton-pelvis.obj", True), ("Femurs", "skeleton/freyja-skeleton-femurs.obj", True), ("Human shoulder blades and collarbones", "ribcage/freyja-ribcage-girdle.obj", False)]
VIEWS = {"front": ([4000, 900, 0], [0, 900, 0], None), "body": ([1500, 1250, 900], [0, 1050, 0], 900.0), "side": ([0, 1100, 3000], [0, 1100, 0], 1000.0)}


def bounds(path):
    v = [[float(x) for x in ln.split()[1:4]] for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.startswith("v ")]
    return [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)], len(v)


def to_workbench(src, dst):
    """A MakeHuman export (decimetres, x to her left, y up, z forward) as the repo's own converter does it: mm, x forward, y up, z right, the sole at y = 0."""
    lines = Path(src).read_text(encoding="utf-8").splitlines()
    v = [[float(x) * 100.0 for x in ln.split()[1:4]] for ln in lines if ln.startswith("v ")]
    if len(v) != 13380:
        raise SystemExit(f"{len(v)} vertices, not the body's 13380: export again with helper geometry off")
    tall = max(p[1] for p in v) - min(p[1] for p in v)
    if not 1500 < tall < 1900:
        raise SystemExit(f"{tall:.0f} mm tall: export again in decimetres")
    sole = min(p[1] for p in v)
    out = ["v {:.3f} {:.3f} {:.3f}".format(p[2], p[1] - sole, -p[0]) for p in v]
    out += ["f " + " ".join(t.split("/")[0] for t in ln.split()[1:]) for ln in lines if ln.startswith("f ")]
    Path(dst).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    return tall


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["build", "skin", "discard"])
    ap.add_argument("obj", nargs="?")
    ap.add_argument("--out", required=True)
    ap.add_argument("--bones", default=str(ROOT / "cad/workbench/mesh"))
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if ROOT in out.parents or out == ROOT:
        raise SystemExit("--out must lie outside the repo")
    out.mkdir(parents=True, exist_ok=True)
    s = transport.Session().open()
    call = lambda verb, **k: transport.call(verb, k, session=s, module="fusion_sandbox")                                # noqa: E731
    if a.what == "discard":
        print(call("discard"))
        return
    rgb = json.loads(PLAN.read_text(encoding="utf-8"))["rgb"]
    if a.what == "skin":
        tall = to_workbench(a.obj, out / "skin.obj")
        print(f"{tall:.1f} mm tall", call("swap_skin", path=(out / "skin.obj").as_posix(), rgb=rgb["skin"]))
        return
    t0, bad = time.time(), []
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    print(call("new_document"))
    items = [dict(top="Body skin", name="Body skin", path=SKIN.as_posix(), rgb=rgb["skin"], opacity=0.15, on=True)]
    for name, f, on in BONES:
        p = Path(a.bones) / f
        if p.is_file():
            items.append(dict(top="Bones", name=name, path=p.resolve().as_posix(), rgb=rgb["bone"], opacity=1.0, on=on))
        else:
            bad.append(f"no mesh {f}")
    for it in items:                                                      # each mesh is checked against its own file
        r = call("meshes", items=[it])[0]
        lo, hi, n = bounds(it["path"])
        off = max(abs(x - y) for x, y in zip(r["lo"] + r["hi"], lo + hi))
        print(f"{r['name']}: {r['meshes']} mesh, bounds within {off:.2f} mm")
        if off > 0.2:
            bad.append(f"{r['name']} off by {off:.2f} mm")
    print(call("rooms", plan=PLAN.as_posix()))
    names = [p["name"] for p in plan["parts"]]
    rows = []
    for i in range(0, len(names), 8):
        rows += call("parts", plan=PLAN.as_posix(), names=names[i:i + 8])
    (out / "parts.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    want = {p["name"]: p for p in plan["parts"]}
    for r in rows:
        so = want[r["name"]]["solids"]
        if r["bodies"] != 1 or r["actual"] != r["name"]:
            bad.append(str(r))
        if len(so) == 1:
            q = so[0]
            vol = q["size"][0] * q["size"][1] * q["size"][2] if q["type"] == "box" else 3.141592653589793 * q["diameter"] ** 2 / 4 * q["length"]
            if abs(r["volume_mm3"] / vol - 1) > 1e-6:
                bad.append(f"{r['name']}: volume {r['volume_mm3']:.0f}, wanted {vol:.0f}")
    c = call("check")
    (out / "check.json").write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")
    bad += [f"unhealthy: {n}" for n in c["unhealthy"]]
    loose = [o for o in c["occurrences"] if "+" in o[0] and o[0].split(":")[0] in {p["group"] + t for p in plan["parts"] for t in (" parts", "")}]
    bad += [f"pinned: {o[0]}" for o in loose if o[2]]
    n = sum(p["count"] for p in plan["parts"])
    if len(loose) != n:
        bad.append(f"{len(loose)} movable parts, wanted {n}")
    at = sorted(tuple(o[1]) for o in loose)
    off = max(abs(x - y) for p, q in zip(at, sorted(tuple(a) for p in plan["parts"] for a in p["at"])) for x, y in zip(p, q))
    print(len(loose), "movable parts, on their shelves within", round(off, 2), "mm")
    if off > 0.2:
        bad.append(f"a part is {off:.2f} mm off its shelf")
    for k, (eye, at, ext) in VIEWS.items():
        print(k, call("picture", path=(out / f"{k}.png").as_posix(), eye=eye, target=at, extent=ext))
    print("tops", c["tops"], "occurrences", len(c["occurrences"]), "timeline", c["timeline"])
    print("PROBLEMS:", bad or "none")
    if not a.no_save and not bad:
        print(call("save", description="Body skin, fitted bones, rooms and Harmonia's parts (memo 148), parked beside the body"))
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
