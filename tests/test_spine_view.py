"""Spine-model brief 1, T5: the Spine pane (tools/ui/spineview.py, tools/ui/static/spine.js, #/spine). The server's three routes on the repo
and on a fixture without the generated files or the gitignored bones; then the page in headless Edge on the repo: G3 in the browser (round
3's JS port on the model's inputs gives the file's machine angles), the human's angles and refusal, G1 through the page's own maths, the
page's skin (one weight set for both variants, G4) and region numbers against the Python pose table, and the G9 controls. The bones are gitignored: the tests that need them
skip where they are absent."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

from roadmap import server as rmserver  # noqa: E402
from skeleton import spine_machine as smc  # noqa: E402
from skeleton import spine_model as sm  # noqa: E402
from ui import server as ui_server  # noqa: E402
from ui import spineview  # noqa: E402

MESHES = (REPO / sm.DISCS).exists()
needs_meshes = pytest.mark.skipif(not MESHES, reason="the fitted skeleton meshes (gitignored) are absent")
G3_DEG = 0.05
DIFF = json.loads((REPO / "data/skeleton/spine_diff.json").read_text(encoding="utf-8"))


def _app(root):
    return ui_server.App(root, port=8765, token="t", opener=lambda p: None)


def _get(app, path):
    return app.handle("GET", path, {"Host": "127.0.0.1:8765"})


# -- the server

def test_the_model_route_serves_the_three_generated_files_and_the_body_mesh():
    r = _get(_app(REPO), "/api/ui/spine/model")
    assert r.status == 200
    d = json.loads(r.body)
    assert d["model"]["schema"] == "spine-model/1" and d["skin"]["schema"] == "spine-skin/1" and d["diff"]["schema"] == "spine-diff/4"
    assert len(d["body"]["vertices"]) == 3 * d["skin"]["vertices"] == 3 * 13380
    assert len(d["body"]["triangles"]) % 3 == 0 and max(d["body"]["triangles"]) == 13380 - 1
    assert set(d["stale"]) == {"model", "skin", "diff"}
    for k, s in d["stale"].items():
        assert s["moved"] == [], (k, s)


def test_the_model_route_says_which_command_to_run_when_the_model_is_missing(tmp_path):
    r = _get(_app(tmp_path), "/api/ui/spine/model")
    assert r.status == 404 and "fy skeleton spine-model" in json.loads(r.body)["error"]


def test_the_bones_route_names_the_absent_gitignored_folders_and_is_not_an_error(tmp_path):
    r = _get(_app(tmp_path), "/api/ui/spine/bones")
    assert r.status == 200
    d = json.loads(r.body)
    assert d["bones"] == [] and d["missing"] == ["cad/workbench/mesh/ribcage/", "cad/workbench/mesh/skeleton/"]


@needs_meshes
def test_the_bones_route_puts_each_bone_on_its_spine_bone_and_draws_no_disc():
    d = json.loads(_get(_app(REPO), "/api/ui/spine/bones").body)
    rides = {b["rides"] for b in d["bones"]}
    assert rides == set(sm.VERTEBRAE) | {sm.BASE, "legs"}, "memo 130d: the femurs ride the fixed legs"
    assert not [b for b in d["bones"] if "disc" in b["name"]]
    by = {b["name"]: b["rides"] for b in d["bones"]}
    assert by["eighth_thoracic_vertebra"] == "T8" and by["third_lumbar_vertebra"] == "L3"
    for b in d["bones"]:
        assert len(b["vertices"]) % 3 == 0 and len(b["triangles"]) % 3 == 0 and max(b["triangles"]) < len(b["vertices"]) // 3


def test_the_ribs_ride_their_thoracic_vertebra_and_the_girdle_t1():
    assert spineview.rides("ribs", "left_ninth_rib") == "T9"
    assert spineview.rides("cartilage", "right_seventh_costal_cartilage") == "T7"
    assert spineview.rides("spine", "seventh_cervical_vertebra") == "T1"
    assert spineview.rides("spine", "first_lumbar_vertebra") == "L1"
    assert spineview.rides("girdle", "left_clavicle") == "T1"
    assert spineview.rides("pelvis", "sacrum_(NIH_3D_female)") == "pelvis"
    assert spineview.rides("femurs", "right_femur") == "legs", "memo 130d: the pelvis turns about the hips, the thighs stay"
    assert spineview.rides("spine", "fifth_cervical_vertebra") is None


def test_the_solver_route_is_round_3s_js_verbatim_inside_a_wrapper():
    r = _get(_app(REPO), "/api/ui/spine/solver.js")
    assert r.status == 200 and r.headers["Content-Type"].startswith("text/javascript")
    text = r.body.decode("utf-8")
    assert smc.solver_js(REPO) in text
    assert text.startswith("// round 3's solver") and "window.FreyjaSpringSolver = (function () {" in text
    assert text.rstrip().endswith("})();")


# -- the page

T5_PAGE = ('<!doctype html><html><head></head><body><pre id="out">pending</pre><div id="main" style="height:900px;width:1400px"></div>'
           '<script src="/static/spine.js"></script><script src="/t5.js"></script></body></html>')
T5_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = {};
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  const kit = { h, add,
    api: async (url, opts) => { const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; } return { ok: r.ok, status: r.status, body }; },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t) };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 60000)) { const v = f(); if (v) return v; await sleep(50); } throw new Error("timed out: " + what); }
  try {
    const t0 = performance.now();
    await window.FreyjaSpine.render(main, { name: "spine" }, () => true, kit);
    const V = await until(() => window.FreyjaSpineView && window.FreyjaSpineView.ready && window.FreyjaSpineView, "ready");
    R.loadMs = performance.now() - t0;
    const MATH = window.FreyjaSpine.MATH, S = window.FreyjaSpringSolver;
    const doc = await (await fetch("/api/ui/spine/model")).json(), M = doc.model, DF = doc.diff;
    // G3 and the human, every pose of the table through the page's own maths
    R.poses = DF.poses.map((p) => {
      const mach = MATH.machineAngles(M, S, p.total_deg, p.loads), hum = MATH.humanAngles(M, p.total_deg);
      return { name: p.name, machine: mach.angles || null, machineRefused: mach.refused || null, info: mach.info || null, human: hum.angles || null, refused: hum.refused || null };
    });
    // G1: at zero both variants leave every bone where it is
    const z = { fe: 0, lb: 0, ar: 0 }, za = {}; for (const L of M.levels) za[L.name] = { fe: 0, lb: 0, ar: 0 };
    const X0 = [MATH.humanPose(M, za), MATH.machinePose(M, za)];
    R.g1 = Math.max(...X0.flatMap((X) => Object.values(X).map((A) => Math.max(...A.map((v, i) => Math.abs(v - [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1][i]))))));
    // the page's skin and regions against the pose table, through the pane's own update
    R.view = {};
    for (const name of ["forward 40", "side 15 right", "twist 20 left", "hang lean 60", "upright"]) {
      const p = DF.poses.find((x) => x.name === name);
      V.set(p.total_deg, p.loads, p.name);
      R.view[name] = { stats: V.last.stats, drawn: V.last.drawn };
    }
    // the refusal and the reach, as the readout says them
    V.set({ fe: 0, lb: 0, ar: 30.9 }, null, null);
    R.refusal = { text: main.querySelector(".spine-readout").textContent, drawn: V.last.drawn };
    V.set({ fe: 60, lb: 0, ar: 0 }, null, null);
    R.reach = main.querySelector(".spine-readout").textContent;
    // G9: the controls
    R.sliders = [...main.querySelectorAll("input[type=range][data-axis]")].map((i) => [i.dataset.axis, +i.min, +i.max]);
    R.options = [...main.querySelectorAll("select.spine-pose option")].map((o) => o.textContent);
    R.variant = [...main.querySelectorAll("[aria-label=Variant] button")].map((b) => b.textContent);
    R.cams = [...main.querySelectorAll("[aria-label=Camera] button")].map((b) => b.textContent);
    R.toggles = [...main.querySelectorAll("input[data-toggle]")].map((c) => [c.dataset.toggle, c.checked]);
    const sel = main.querySelector("select.spine-pose");
    sel.value = String(DF.poses.findIndex((p) => p.name === "forward 20")); sel.dispatchEvent(new Event("change"));
    R.picked = [V.state.fe, V.state.poseName, main.querySelector("input[data-axis=fe]").value];
    const sl = main.querySelector("input[data-axis=lb]"); sl.value = "12.5"; sl.dispatchEvent(new Event("input"));
    R.slid = [V.state.lb, V.state.poseName, sel.value, V.last.total.lb];
    main.querySelector("input[data-toggle=heat]").click();
    R.heat = [V.state.heat, V.last.drawn.skinM];
    for (const b of main.querySelectorAll("[aria-label=Variant] button")) { b.click(); R["show_" + b.dataset.v] = [V.state.show, V.last.drawn.skinH, V.last.drawn.skinM]; }
    main.querySelector("input[data-toggle=bones]").click(); R.bonesOff = V.state.bones;
    // the spring sets (memo 130, decision 2): the page's solver per set over the table, and the picker
    R.sets = {};
    for (const k of M.machine.solver.order) R.sets[k] = DF.poses.map((p) => { const m = MATH.machineAngles(M, S, p.total_deg, p.loads, k); return { machine: m.angles || null, info: m.info || null }; });
    R.springs = [...main.querySelectorAll("[aria-label=Springs] button")].map((b) => [b.dataset.v, b.textContent, b.title]);
    R.springsAtStart = V.state.springs;
    main.querySelector("[aria-label=Springs] button[data-v=couple]").click();
    const hl = DF.poses.find((x) => x.name === "hang lean 60"); V.set(hl.total_deg, hl.loads, hl.name);
    R.couple = { springs: V.state.springs, stats: V.last.stats, text: main.querySelector(".spine-readout").textContent,
      pressed: [...main.querySelectorAll("[aria-label=Springs] button")].map((b) => b.getAttribute("aria-pressed")) };
    // reset (memo 130, Joe's ii): the pose and the camera back to the start; the display choices kept
    const sel2 = main.querySelector("select.spine-pose");
    V.set({ fe: 20, lb: 5, ar: 10 }, null, null); main.querySelector("[aria-label=Camera] button[data-v=side]").click();
    V.canvas.dispatchEvent(new WheelEvent("wheel", { deltaY: 100, bubbles: true, cancelable: true }));
    R.zoomed = V.camera().dist;
    main.querySelector("button[data-action=reset]").click();
    R.reset = [V.state.fe, V.state.lb, V.state.ar, V.state.loads, V.state.poseName, sel2.value, V.state.cam, V.state.springs, V.state.heat, V.state.show];
    R.resetCam = V.camera();
    R.resetLabel = main.querySelector("button[data-action=reset]").textContent;
    V.set({ fe: 20, lb: 5, ar: 10 }, null, null); main.querySelector("[aria-label=Camera] button[data-v=front]").click();
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "0", bubbles: true, cancelable: true }));
    R.resetKey = [V.state.fe, V.state.lb, V.state.ar, V.state.cam];
    V.set({ fe: 20, lb: 0, ar: 0 }, null, null); sel2.focus();
    sel2.dispatchEvent(new KeyboardEvent("keydown", { key: "0", bubbles: true, cancelable: true }));
    R.typing = V.state.fe; sel2.blur();
    // key 9 and its button (memo 130d): as 0, the camera at her right side
    V.set({ fe: 20, lb: 5, ar: 10 }, null, null); main.querySelector("[aria-label=Camera] button[data-v=front]").click();
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "9", bubbles: true, cancelable: true }));
    R.sideKey = [V.state.fe, V.state.lb, V.state.ar, V.state.cam, V.camera().az, V.state.springs, V.state.heat];
    V.set({ fe: 20, lb: 0, ar: 0 }, null, null);
    main.querySelector("button[data-action=reset-side]").click();
    R.sideBtn = [V.state.fe, V.state.cam, main.querySelector("button[data-action=reset-side]").textContent];
    R.keysHelp = main.querySelector(".spine-keys") ? main.querySelector(".spine-keys").textContent : null;
    // the hips (memo 130d): the page against the file's hips section, through the pane's own controls
    R.hipsButtons = [...main.querySelectorAll("[aria-label=Hips] button")].map((b) => [b.dataset.v, b.textContent]);
    R.hipsAtStart = V.state.hips;
    R.hips = [];
    for (const hs of ["rhythm", "chest"]) {
      main.querySelector("[aria-label=Hips] button[data-v=" + hs + "]").click();
      for (const k of ["stock", "couple"]) {
        main.querySelector("[aria-label=Springs] button[data-v=" + k + "]").click();
        for (const name of ["forward 40", "hang lean 60", "extension 15"]) {
          sel2.value = String(DF.poses.findIndex((p) => p.name === name)); sel2.dispatchEvent(new Event("change"));
          R.hips.push({ setting: hs, springs: k, name, fe: V.state.fe, hips: V.last.hips, stats: V.last.stats, text: main.querySelector(".spine-readout").textContent });
        }
      }
    }
    V.set({ fe: 12, lb: 8, ar: 0 }, null, null);
    R.hipsSide = [V.last.hips.hip_deg, main.querySelector(".spine-readout").textContent];
    main.querySelector("[aria-label=Hips] button[data-v=off]").click();
    R.banners = [...main.querySelectorAll(".banner")].map((b) => b.textContent);
    R.canvas = !!(V.canvas && V.canvas.width > 0);
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


def _serve(app, extra, path):
    import threading
    from test_ui_harness import page_out
    handle = app.handle

    def handle_with_pages(method, path_, headers, body=None):
        if path_ in extra:
            b, mime = extra[path_]
            return rmserver.Response(200, {**rmserver.SECURITY_HEADERS, "Content-Type": mime, "Cache-Control": "no-store"}, b)
        return handle(method, path_, headers) if body is None else handle(method, path_, headers, body)
    app.handle = handle_with_pages
    srv = ui_server.make_server(app, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        return page_out(f"http://127.0.0.1:{app.port}{path}", virtual=False, size=(1600, 1000))
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.fixture(scope="module")
def t5():
    app = ui_server.App(REPO, port=0, token="t", opener=lambda p: None)
    r = _serve(app, {"/t5.html": (T5_PAGE.encode(), "text/html; charset=utf-8"), "/t5.js": (T5_JS.encode(), "text/javascript; charset=utf-8")},
               "/t5.html")
    assert r["ok"], r.get("error")
    return r


def test_g3_in_the_page_round_3s_js_port_gives_the_files_machine_angles_within_0_05_deg(t5):
    worst = 0.0
    for got, want in zip(t5["poses"], DIFF["poses"]):
        assert got["name"] == want["name"]
        assert got["machineRefused"] is None, got["name"]
        for L in sm.LEVELS:
            for a in sm.AXES:
                worst = max(worst, abs(got["machine"][L][a] - want["machine"]["angles_deg"][L][a]))
        for a in ("fe", "lb"):
            assert got["info"][a]["reachable"] == want["machine"]["reachable"][a], (got["name"], a)
    assert worst <= G3_DEG, worst


def test_g2_in_the_page_the_human_takes_total_times_share_and_refuses_twist_30_9(t5):
    for got, want in zip(t5["poses"], DIFF["poses"]):
        if want["human"]["refused"]:
            assert got["human"] is None and "refused, not clipped" in got["refused"], got["name"]
            continue
        for L in sm.LEVELS:
            for a in sm.AXES:
                assert got["human"][L][a] == pytest.approx(want["human"]["angles_deg"][L][a], abs=1e-4), (got["name"], L, a)


def test_g1_through_the_pages_maths(t5):
    assert t5["g1"] <= 1e-12


def test_the_pages_skin_difference_is_the_pose_tables_within_0_01_mm(t5):
    for name, v in t5["view"].items():
        want = next(p for p in DIFF["poses"] if p["name"] == name)["difference"]["skin"]
        for r in ("back", "waist", "front"):
            assert v["stats"][r]["max_mm"] == pytest.approx(want[r]["max_mm"], abs=0.01), (name, r)
            assert v["stats"][r]["p95_mm"] == pytest.approx(want[r]["p95_mm"], abs=0.01), (name, r)
            assert v["stats"][r]["vertices"] == want[r]["vertices"]
        assert v["drawn"]["skinH"] and v["drawn"]["skinM"], name


def test_the_page_says_the_human_refusal_and_the_machines_reach(t5):
    assert "refused, not clipped" in t5["refusal"]["text"] and "The human is not drawn" in t5["refusal"]["text"]
    assert t5["refusal"]["drawn"]["skinH"] is False and t5["refusal"]["drawn"]["skinM"] is True
    assert "cannot reach the forward/back bend" in t5["reach"] and "57.1" in t5["reach"]


def test_g9_the_controls_are_there_and_drive_the_view(t5):
    assert [s[0] for s in t5["sliders"]] == ["fe", "lb", "ar"]
    assert t5["sliders"][2][1:] == [-30.9, 30.9]
    assert t5["options"] == ["none: the drive alone"] + [p["name"] for p in DIFF["poses"]]
    assert t5["variant"] == ["Human", "Machine", "Both"]
    assert t5["cams"] == ["Back", "Side", "Front", "¾"]
    assert t5["toggles"] == [["skin", True], ["bones", True], ["heat", False]]
    assert t5["picked"] == [20.0, "forward 20", "20"]
    assert t5["slid"] == [12.5, None, "", 12.5]
    assert t5["heat"] == [True, True]
    assert t5["show_human"] == ["human", True, True]       # with the heat map on, the machine's skin carries the colours over the human
    assert t5["show_machine"][0] == "machine" and t5["show_machine"][1] is False
    assert t5["show_both"][0] == "both"
    assert t5["bonesOff"] is False
    assert t5["canvas"]


def _set_row(p, k):
    return p if k == "off" else p["springs"][k]


def test_g3_in_the_page_for_every_spring_set_within_0_05_deg(t5):
    order = DIFF["spring_sets"]["order"]
    assert list(t5["sets"]) == order == list(smc.SETS)
    for k in order:
        worst = 0.0
        for got, want in zip(t5["sets"][k], DIFF["poses"]):
            w = _set_row(want, k)["machine"]
            for L in sm.LEVELS:
                for a in sm.AXES:
                    worst = max(worst, abs(got["machine"][L][a] - w["angles_deg"][L][a]))
            for a in ("fe", "lb"):
                assert got["info"][a]["reachable"] == w["reachable"][a], (k, want["name"], a)
        assert worst <= G3_DEG, (k, worst)


def test_the_spring_picker_switches_the_machine_and_the_numbers_follow(t5):
    assert [s[:2] for s in t5["springs"]] == [["off", "None"], ["stock", "Stock"], ["couple", "Balanced"], ["ring", "Ring"]]
    assert [s[2] for s in t5["springs"]] == [DIFF["spring_sets"]["labels"][k] for k in smc.SETS]
    assert t5["springsAtStart"] == "off"
    c = t5["couple"]
    assert c["springs"] == "couple" and c["pressed"] == ["false", "false", "true", "false"]
    want = next(p for p in DIFF["poses"] if p["name"] == "hang lean 60")["springs"]["couple"]["difference"]["skin"]
    for r in ("back", "waist", "front"):
        assert c["stats"][r]["max_mm"] == pytest.approx(want[r]["max_mm"], abs=0.01), r
    assert DIFF["spring_sets"]["labels"]["couple"] in c["text"]


def test_reset_puts_the_pose_and_the_camera_back_and_keeps_the_display_choices(t5):
    assert t5["zoomed"] > 2800
    assert t5["reset"] == [0, 0, 0, None, "upright", "", "back", "couple", True, "both"]
    assert t5["resetCam"] == {"az": pytest.approx(3.141592653589793), "el": 0.05, "dist": 2800}
    assert "0" in t5["resetLabel"]
    assert t5["resetKey"] == [0, 0, 0, "back"]
    assert t5["typing"] == 20, "the 0 key in a form field is not the reset"


def test_the_keys_list_names_the_spines_reset_key():
    text = (REPO / "tools/ui/static/index.html").read_text(encoding="utf-8")
    assert "<tr><td><kbd>0</kbd></td><td>Spine: upright again, camera behind</td></tr>" in text
    assert "<tr><td><kbd>9</kbd></td><td>Spine: upright again, camera at her right side</td></tr>" in text


def test_key_9_and_its_button_put_the_pose_upright_with_the_camera_at_her_right(t5):
    fe, lb, ar, cam, az, springs, heat = t5["sideKey"]
    assert [fe, lb, ar, cam] == [0, 0, 0, "side"]
    assert az == pytest.approx(math.pi / 2)
    assert t5["sideBtn"][:2] == [0, "side"] and "9" in t5["sideBtn"][2]
    assert "0" in t5["keysHelp"] and "9" in t5["keysHelp"]


# -- the hips (memo 130d)

HIP_DEG = 1e-3              # the file writes 4 places; the page solves the same closed forms in float64


def test_the_hips_picker_starts_off_and_offers_the_three_settings(t5):
    assert t5["hipsAtStart"] == "off"
    assert [v for v, _ in t5["hipsButtons"]] == ["off", "rhythm", "chest"]


def test_the_pages_hips_are_the_files_within_0_01_mm(t5):
    rows = {p["name"]: p for p in DIFF["hips"]["poses"]}
    assert len(t5["hips"]) == 12
    for g in t5["hips"]:
        r = rows[g["name"]]["settings"][g["setting"]]
        b = r["bodies"][g["springs"]]
        assert g["fe"] == pytest.approx(r["trunk_deg"], abs=HIP_DEG), g["name"]
        assert g["hips"]["hip_deg"] == pytest.approx(r["hip_deg"], abs=HIP_DEG)
        assert g["hips"]["machine_hip_deg"] == pytest.approx(b["hip_deg"], abs=HIP_DEG), (g["name"], g["setting"], g["springs"])
        assert g["hips"]["extra_hip_deg"] == pytest.approx(b["extra_hip_deg"], abs=HIP_DEG)
        for reg in ("back", "waist", "front"):
            assert g["stats"][reg]["max_mm"] == pytest.approx(b["skin"][reg]["max_mm"], abs=0.01), (g["name"], g["setting"], g["springs"], reg)
        assert g["hips"]["chest"]["offset_mm"] == pytest.approx(b["chest"]["offset_mm"], abs=0.01)
        assert "Hips (" in g["text"]


def test_the_hips_take_no_part_in_a_side_bend(t5):
    assert t5["hipsSide"][0] == 0
    assert "forward and back bends only" in t5["hipsSide"][1]


def test_g10_the_pane_does_not_load_the_sim_pane_or_the_body_page():
    text = (REPO / "tools/ui/static/spine.js").read_text(encoding="utf-8")
    assert "FreyjaSim" not in text and "FreyjaBodyPage" not in text
