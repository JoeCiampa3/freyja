"""Move the body mesh and the fitted bones from the CAD workbench frame into the bench frame, and choose the parts that belong in a body.

usage: python body_mesh.py OUT_DIR [SKELETON_DIR]

Standard library only, so it runs on the Fusion computer. The transform is the layout's own (bench = rotation . (workbench - pivot)), so
nothing is placed by eye. The bones are BodyParts3D meshes (CC BY-SA) and this repo is public: they are read from SKELETON_DIR when it is
there and never written inside the repo.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKIN = ROOT / "cad/workbench/mesh/freyja-body-v3-workbench.obj"
BONES = {"L3 bone": ("freyja-skeleton-lumbar.obj", "third_lumbar_vertebra"), "L4 bone": ("freyja-skeleton-lumbar.obj", "fourth_lumbar_vertebra"),
         "L5 bone": ("freyja-skeleton-lumbar.obj", "fifth_lumbar_vertebra"), "sacrum": ("freyja-skeleton-pelvis.obj", "sacrum_(NIH_3D_female)")}
LEFT_OUT_GROUPS = {"fixture", "phase A"}
# M5 and M6 screws hold the fixture; terminals and adjusters end a cable that runs on in the real column
LEFT_OUT_PREFIX = ("M5 tower", "M5 riser", "M5 arm", "M5 lever", "M5 upright", "M5 pedestal", "M6 foot", "terminal ", "adjuster ")


def kept(part):
    return part["group"] not in LEFT_OUT_GROUPS and not part["name"].startswith(LEFT_OUT_PREFIX)


def frame():
    f = json.loads((ROOT / "data/spine_bench/l45_layout.json").read_text(encoding="utf-8"))["frame"]
    return f["rotation"]["value"], f["pivot_workbench"]["value"]


def read_obj(path):
    """(vertices in the bench frame, {object: triangles as vertex indices})."""
    r, o = frame()
    v, objects, name = [], {}, "mesh"
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            q = [float(x) - c for x, c in zip(line.split()[1:4], o)]
            v.append([sum(a * b for a, b in zip(row, q)) for row in r])
        elif line.startswith("o "):
            name = line[2:].strip()
        elif line.startswith("f "):
            i = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            objects.setdefault(name, []).extend([i[0], i[k], i[k + 1]] for k in range(1, len(i) - 1))
    return v, objects


def write_obj(path, v, tri):
    used = sorted({i for t in tri for i in t})
    at = {i: n for n, i in enumerate(used, 1)}
    lines = ["v {:.3f} {:.3f} {:.3f}".format(*v[i]) for i in used] + ["f {} {} {}".format(*(at[i] for i in t)) for t in tri]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main(out, skeleton=None):
    """Writes one OBJ per mesh, in mm; returns {name: path}."""
    out = Path(out).resolve()
    if ROOT in out.parents:
        raise SystemExit("write the meshes outside the repo: the bones must not be committed")
    out.mkdir(parents=True, exist_ok=True)
    v, objects = read_obj(SKIN)
    made = {"body skin": out / "body_skin.obj"}
    write_obj(made["body skin"], v, [t for f in objects.values() for t in f])
    for name, (file, obj) in BONES.items():
        src = Path(skeleton) / file if skeleton else None
        if src is None or not src.is_file():
            print("no bone mesh here, left out:", name)
            continue
        v, objects = read_obj(src)
        made[name] = out / (name.replace(" ", "_") + ".obj")
        write_obj(made[name], v, objects[obj])
    return {k: p.as_posix() for k, p in made.items()}


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:3]), indent=1))
