"""
Spine pivot CAD brief 1, T2: the L4/5 bench layout document's plan (`tools/cad/spine_bench.py`), the bench-frame meshes, `fy cad bench --dry-run`, and,
marked `fusion` (deselected by default; `--fusion` runs it), a scratch build in a new unsaved Fusion document that is closed unsaved afterwards.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from cad import cli, transport  # noqa: E402
from cad import spine_bench as sb  # noqa: E402

LAYOUT = json.loads((REPO / sb.LAYOUT).read_text(encoding="utf-8"))
PLAN = sb.plan(REPO)
PARAMS = {p["name"]: p for p in PLAN["parameters"]}
NAME_RULE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def test_the_plan_names_the_document_and_carries_one_sketch_per_feature_group():
    assert PLAN["document"] == "Freyja L45 Bench"
    assert [s["group"] for s in PLAN["sketches"]] == ["pivot", "plates", "tendons", "stops", "facets", "tabs", "fixture"]
    assert all(s["points"] or s["circles"] for s in PLAN["sketches"])


def test_every_parameter_is_prefixed_unique_owned_and_sourced():
    names = [p["name"] for p in PLAN["parameters"]]
    assert len(names) == len(set(names)) and all(n.startswith("l45_") and NAME_RULE.match(n) for n in names)
    for p in PLAN["parameters"]:
        assert p["comment"].startswith("fy: ") and re.search(r"\[.+\]$", p["comment"]), p["name"]
        assert p["unit"] in ("mm", "deg", "unitless")
        num = float(p["expression"].split()[0])
        assert num == pytest.approx(p["value"], rel=1e-9, abs=1e-12), p["name"]


def test_scalars_and_points_equal_the_layout():
    for name, path, _ in sb.SCALARS:
        v, _, src = sb._get(LAYOUT, path)
        assert PARAMS["l45_" + name]["value"] == pytest.approx(v), name
        assert f"[{src}]" in PARAMS["l45_" + name]["comment"]
    assert PARAMS["l45_r_p"]["value"] == 12.0 and PARAMS["l45_lev_back"]["value"] == pytest.approx(48.8)
    assert PARAMS["l45_cup_pretilt"]["expression"] == "5.3949 deg"
    for _g, name, path, _ in sb.POINTS:
        v, _, _ = sb._get(LAYOUT, path)
        assert [PARAMS[f"l45_{name}_{a}"]["value"] for a in "xyz"] == pytest.approx(v), name
    assert len(sb.POINTS) >= 50


def test_sketch_dimensions_and_lines_name_what_exists():
    for s in PLAN["sketches"]:
        names = {"o"} | {q["name"] for q in s["points"]}
        for q in s["points"]:
            assert {q["x"], q["y"], q["z"]} <= set(PARAMS), q["name"]
            assert list(q["xyz"]) == pytest.approx([PARAMS[q[a]]["value"] for a in "xyz"])
        for ln in s["lines"]:
            assert ln["from"] in names and ln["to"] in names, (s["name"], ln)
        for c in s["circles"]:
            assert set(re.findall(r"l45_\w+", c["d"])) <= set(PARAMS) and c["d_mm"] > 0
    piv = next(s for s in PLAN["sketches"] if s["group"] == "pivot")
    assert [c["d_mm"] for c in piv["circles"]] == pytest.approx([24.0, 27.0, 14.0])


def test_tendon_lines_run_top_to_bottom_through_both_mouths():
    t = next(s for s in PLAN["sketches"] if s["group"] == "tendons")
    assert len(t["points"]) == 24 and len(t["lines"]) == 18
    for n in ("bl", "br", "fl", "fr", "sl", "sr"):
        ys = [PARAMS[f"l45_{n}_{k}_y"]["value"] for k in ("top", "a", "b", "bot")]
        assert ys == sorted(ys, reverse=True), n


def _tmp_root(tmp_path, V):
    """A root with the layout and a two-object lumbar OBJ whose L4 and L5 vertices are V."""
    (tmp_path / "data" / "spine_bench").mkdir(parents=True)
    shutil.copy(REPO / sb.LAYOUT, tmp_path / sb.LAYOUT)
    mesh = tmp_path / sb.LUMBAR_MESH
    mesh.parent.mkdir(parents=True)
    lines = []
    for k, obj in enumerate(sb.VERTEBRAE.values()):
        lines += [f"o {obj}"] + [f"v {x} {y} {z}" for x, y, z in V + k] + [f"f {3 * k + 1} {3 * k + 2} {3 * k + 3}"]
    mesh.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp_path


def test_meshes_are_written_with_the_layout_transform(tmp_path):
    R, P = sb.bench_transform(LAYOUT)
    V = np.array([P, P + [10.0, 0, 0], P + [0, 5.0, -2.0]])
    root = _tmp_root(tmp_path, V)
    written = sb.write_meshes(root)
    assert [p for p, _ in written] == [f"{sb.MESH_DIR}/L4.obj", f"{sb.MESH_DIR}/L5.obj"]
    got = sb.read_obj_objects(root / written[0][0])
    (W, F), = got.values()
    assert W[0] == pytest.approx([0, 0, 0], abs=1e-4)
    assert W[1] == pytest.approx(R @ [10.0, 0, 0], abs=1e-4) and F.tolist() == [[0, 1, 2]]
    (W5, _), = sb.read_obj_objects(root / written[1][0]).values()
    assert W5[0] == pytest.approx(R @ [1.0, 1.0, 1.0], abs=1e-4)          # the second object's vertices were V + 1


def test_the_real_meshes_put_the_disc_between_l4_and_l5():
    if not (REPO / sb.LUMBAR_MESH).is_file():
        pytest.skip("the fitted lumbar mesh is gitignored and absent (analysis/torso_skeleton_fit.py)")
    objs = sb.read_obj_objects(REPO / sb.LUMBAR_MESH)
    R, P = sb.bench_transform(LAYOUT)
    l4 = (objs[sb.VERTEBRAE["L4"]][0] - P) @ R.T
    l5 = (objs[sb.VERTEBRAE["L5"]][0] - P) @ R.T
    near = lambda W: W[np.hypot(W[:, 0], W[:, 2]) < 8.0]       # the bodies' end plates near the bench y axis
    assert near(l4)[:, 1].min() > 0 > near(l5)[:, 1].max()
    gap = near(l4)[:, 1].min() - near(l5)[:, 1].max()
    assert gap == pytest.approx(LAYOUT["frame"]["disc_thickness"]["value"], abs=2.0)


def test_cli_bench_dry_run_talks_to_no_fusion(tmp_path, monkeypatch):
    R, P = sb.bench_transform(LAYOUT)
    root = _tmp_root(tmp_path, np.array([P, P + 1.0, P + 2.0]))

    def no_fusion(*a, **k):
        raise AssertionError("dry run reached Fusion")
    monkeypatch.setattr(transport, "call", no_fusion)
    out = []
    assert cli.main(["bench", "--dry-run", "--root", str(root)], say=out.append) == 0
    assert out[0].startswith(f"bench: {len(PLAN['parameters'])} parameters, 7 sketches")
    assert (root / sb.MESH_DIR / "L4.obj").is_file()


def test_the_builder_module_imports_only_adsk_and_the_standard_library():
    src = (REPO / "cad" / "fusion_addin" / "spine_bench_builder.py").read_text(encoding="utf-8")
    mods = set(re.findall(r"^\s*(?:import|from)\s+([\w.]+)", src, re.M))
    assert mods <= {"adsk.core", "adsk.fusion"}, mods
    assert "save" not in re.sub(r'"""[\s\S]*?"""', "", src).replace("saved", ""), "the builder never saves"


@pytest.mark.fusion
def test_scratch_build_in_fusion_drives_points_by_parameters_and_closes_unsaved():
    """Live: a new unsaved document, the whole plan built into it, one point moved by its parameter, then the document closed unsaved."""
    try:
        s = transport.Session().open()
        before = {r["name"] for r in s.tool("fusion_mcp_read", {"queryType": "document", "operation": "open"})["results"]}
    except transport.FusionError as e:
        pytest.skip(f"Fusion is not available: {e}")
    try:
        out = cli.bench_build(REPO, scratch=True, session=s)
        assert out["saved"] is False and out["problems"] == [] and out["unhealthy_items"] == []
        assert out["parameters"] == len(PLAN["parameters"]) and out["sketches"] == 7 and out["worst_point_error_mm"] < 1e-3
        assert out["points"] == len(sb.POINTS)
        assert [m["name"] for m in out["meshes"]] == ["L4 (bench frame)", "L5 (bench frame)"] and all(m["triangles"] > 1000 for m in out["meshes"])
        call = lambda verb, **a: transport.call(verb, a, session=s, module="spine_bench_builder")
        start = call("point", name="bl_top")["xyz"]
        assert start == pytest.approx([PARAMS[f"l45_bl_top_{a}"]["value"] for a in "xyz"], abs=1e-3)
        for axis, k in (("x", 0), ("z", 2)):          # an in-plane and the out-of-plane coordinate are both driven
            v = PARAMS[f"l45_bl_top_{axis}"]["value"]
            call("set_expression", name=f"l45_bl_top_{axis}", expression=f"{v + 1.0:.4f} mm")
            moved = call("point", name="bl_top")["xyz"]
            assert moved[k] - start[k] == pytest.approx(1.0, abs=1e-3), axis
            call("set_expression", name=f"l45_bl_top_{axis}", expression=PARAMS[f"l45_bl_top_{axis}"]["expression"])
        assert call("point", name="bl_top")["xyz"] == pytest.approx(start, abs=1e-6)
    finally:
        closed = transport.call("close_scratch", {}, session=s, module="spine_bench_builder")
    assert closed["closed"]
    after = {r["name"] for r in s.tool("fusion_mcp_read", {"queryType": "document", "operation": "open"})["results"]}
    assert after == before
