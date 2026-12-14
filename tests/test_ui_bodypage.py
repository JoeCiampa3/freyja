"""
Thread viewer brief 1, T18: the body page (#/body in tools/ui/static/app.js; three.js r160 from its one home; the STL parser is
FreyjaLogic.parseStl; the section rings come from /api/body, tools/ui/body.py).

Gate G-C8: each CAD part's mesh, placed by its owner body's pose, has the world bounds that Python computes from tools/envelope/registry's STL
reader and the same pose, within 1e-6 m; the left copy is that mirrored in world y.

Also: the STL parser agrees with registry.read_stl on a binary and an ASCII file; the rings are each right-side ledger's sections placed by
the rule body.py states, against Python's own reading of the ledgers; the page draws a shape per bound body, its hinges, the rings, the parts
and the frames, colours by three modes with a legend, and links every part and frame to its sidecar or characterization view.

Run from the repo root:
    python -m pytest tests/test_ui_bodypage.py
"""
import base64
import csv
import json
import math
import re
import shutil

import numpy as np
import yaml
from rmhelp import REPO
from test_ui_graph import HOST, JS, app_for, app_page
from test_ui_harness import run_page

from envelope import registry
from thread import build

TOL = 1e-6
THREE = REPO / "tools" / "landmark-picker" / "vendor" / "three.min.js"


def body_doc():
    r = app_for(REPO).handle("GET", "/api/body", HOST)
    assert r.status == 200
    return json.loads(r.body)


def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def test_the_stl_parser_agrees_with_the_registrys_reader(tmp_path):
    binary = REPO / "cad" / "exports" / "part.arm.upper_member.stl"
    tris = np.array([[[0, 0, 0], [1.5, 0, 0], [0, 2.25, 0]], [[0, 0, 0], [0, 2.25, 0], [0, 0, -3.125]]])
    ascii_ = "solid t\n" + "".join("facet normal 0 0 0\n outer loop\n" + "".join(f"  vertex {a} {b} {c}\n" for a, b, c in t) + " endloop\nendfacet\n" for t in tris) + "endsolid t\n"
    (tmp_path / "a.stl").write_text(ascii_, encoding="ascii")
    files = {"binary": binary.read_bytes(), "ascii": ascii_.encode("ascii")}
    r = run_page(tmp_path, {k: base64.b64encode(v).decode() for k, v in files.items()}, JS + r"""
extra.out = {};
for (const [k, b64] of Object.entries(D)) {
  const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
  const p = L.parseStl(u.buffer);
  extra.out[k] = { triangles: p.triangles, binary: p.binary, positions: Array.from(p.positions) };
}
let threw = false; try { L.parseStl(new Uint8Array([1, 2, 3]).buffer); } catch (e) { threw = true; }
check("a file that is neither is refused", threw);
""")
    assert r["fails"] == [], r["fails"]
    for k, path in (("binary", binary), ("ascii", tmp_path / "a.stl")):
        v, faces = registry.read_stl(path)
        got = np.array(r["out"][k]["positions"]).reshape(-1, 3)
        assert r["out"][k]["triangles"] == len(faces) and r["out"][k]["binary"] == (k == "binary")
        assert np.array_equal(np.unique(np.round(got, 6), axis=0), v), k
        assert np.array_equal(np.round(got, 6), v[faces.reshape(-1)]), k  # the same triangles, corner by corner


ANGLES = (0, 45, 90, 135, 180, 225, 270, 315)  # tools/envelope/ledger.DIRECTIONS: from +x (anterior) towards +y (left)
NAMES = {"right": ("ant", "ant_med", "med", "post_med", "post", "post_lat", "lat", "ant_lat"),
         "trunk": ("ant", "ant_left", "left", "post_left", "post", "post_right", "right", "ant_right")}


def test_g_c13_every_ledger_is_drawn_and_its_rays_labelled():
    """Amendment 4, items 1 to 3. Each section is its eight ray ends from the Chebyshev centre, labelled skin or cut plane by
    tools/characterization/geometry.ray_label; a trunk ledger (the mesh hip line frame) is placed in its model body frame through
    tools/envelope/frames.model_to_segment_mm, never a copy, and marked provisional."""
    from characterization import geometry
    from envelope import frames
    d = body_doc()
    rings = {r["segment"]: r for r in d["rings"]}
    hjc = frames.hjc_x_in_pelvis_mm(REPO / "params" / "snapshot.csv")
    ledgers = {}
    for p in sorted((REPO / "data" / "envelope").glob("*.yaml")):
        led = yaml.safe_load(p.read_text(encoding="utf-8"))
        if isinstance(led, dict) and "sections_csv" in led:
            ledgers[led["segment"]] = (p, led)
    assert sorted(rings) == sorted(ledgers)  # every tracked ledger is drawn
    counts = {}
    for seg, (p, led) in ledgers.items():
        frame = str(led["frame"]).split(":", 1)[0]
        trunk = frame == "body"
        if trunk:
            off = frames.model_to_segment_mm(seg, hjc, led["length_mm"])
            z = lambda s: -s - off[2]
        else:
            off = (0.0, 0.0, 0.0)
            z = (lambda s: led["stations"]["top_z_mm"] - s) if frame == "arm segment" else (lambda s: -s)
        names = NAMES["trunk" if trunk else "right"]
        rows = list(csv.DictReader(ln for ln in (p.parent / led["sections_csv"]).read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")))
        got = rings[seg]
        assert got["provisional"] == trunk and (not trunk or got["offset_mm"] == list(off)), seg
        stations = [r for r in rows if math.isfinite(float(r["cheb_cx_mm"]))]
        assert [s["s_mm"] for s in got["stations"]] == [float(r["s_mm"]) for r in stations], seg
        cut = 0
        for st, r in zip(got["stations"], stations):
            cx, cy, s = float(r["cheb_cx_mm"]), float(r["cheb_cy_mm"]), float(r["s_mm"])
            for e, a, nm in zip(st["ends"], ANGLES, names):
                ray = float(r[f"r_{nm}_mm"])
                want = [(cx - off[0] + ray * math.cos(math.radians(a))) / 1000, (cy - off[1] + ray * math.sin(math.radians(a))) / 1000, z(s) / 1000]
                assert e["ray"] == nm and e["label"] == geometry.ray_label(r[f"r_{nm}_mm"]) and np.allclose(e["point_m"], want, rtol=0, atol=1e-12), (seg, s, nm)
                cut += e["label"] == "cut_plane"
        c = got["counts"]
        assert c == {"sections": len(stations), "sections_cut": sum(any(e["label"] == "cut_plane" for e in st["ends"]) for st in got["stations"]),
                     "rays": 8 * len(stations), "rays_cut": cut}, seg
        counts[seg] = (c["sections"], c["sections_cut"], c["rays_cut"])
        recs = [x for x in d["coverage"] if x.get("ledger") == p.relative_to(REPO).as_posix()]
        assert len(recs) == 1 and recs[0]["drawn"] == "ledger"
    segs = sorted(s["id"] for s in d["segments"])
    assert sorted(x["segment"] for x in d["coverage"]) == segs and all(x["drawn"] == "ledger" or x["reason"] for x in d["coverage"])
    print("G-C13 sections, with a cut-plane ray, cut-plane rays:", counts)


ISOLATED_MM = 5.0      # memo 122: half the 10 mm station spacing
SHORT_INSIDE_MM = 10.0  # memo 122: a skin end this far inside the chord of its ring neighbours ...
SHORT_RATIO = 0.6       # ... and shorter than this share of both their rays stopped inside the body


def py_drawn(stations):
    """Memo 122's drawing rule, written here from the ledger rows, not from body.js. Pass 1: a cut-plane end between two skin ends of the same
    ray at the neighbouring stations, within ISOLATED_MM of their mean, is drawn as skin (the ray_label rule's ~4 % mislabels, memo 63).
    Pass 2, on pass 1's labels: a skin end between two skin ends of its own section that lies more than SHORT_INSIDE_MM inside their chord and
    is shorter than SHORT_RATIO of both is 'short' (drawn on the chord, dotted)."""
    lab = [[e["label"] for e in s["ends"]] for s in stations]
    out = [row[:] for row in lab]
    for k in range(1, len(stations) - 1):
        for i in range(8):
            if lab[k][i] == "cut_plane" and lab[k - 1][i] == "skin" and lab[k + 1][i] == "skin":
                mean = (stations[k - 1]["ends"][i]["ray_mm"] + stations[k + 1]["ends"][i]["ray_mm"]) / 2
                if abs(stations[k]["ends"][i]["ray_mm"] - mean) <= ISOLATED_MM:
                    out[k][i] = "skin"
    final = [["skin" if x == "skin" else "cut" for x in row] for row in out]
    for k, s in enumerate(stations):
        for i in range(8):
            a, b = (i - 1) % 8, (i + 1) % 8
            if out[k][i] != "skin" or out[k][a] != "skin" or out[k][b] != "skin":
                continue
            ra, rb, r = s["ends"][a]["ray_mm"], s["ends"][b]["ray_mm"], s["ends"][i]["ray_mm"]
            chord = ra * rb * math.sin(math.pi / 2) / ((ra + rb) * math.sin(math.pi / 4))
            if chord - r > SHORT_INSIDE_MM and r < SHORT_RATIO * min(ra, rb):
                final[k][i] = "short"
    return final


def test_the_body_page_draws_mislabelled_and_short_rays_by_one_stated_rule(tmp_path):
    """Memo 122 (Joe's edit list: dark bands across the segments, a chunk of the face missing). Drawing only: the ledgers and /api/body are
    unchanged. body.js's drawnSections agrees with py_drawn on every ledger, the relabelled ends are the isolated ones near their neighbours,
    and the only short rays are the head's anterior rays below the nose."""
    d = body_doc()
    r = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/body"], JS + r"""
const d = window.RESP["GET /api/body"][1];
extra.drawn = d.rings.map((rg) => window.FreyjaBodyPage.drawnSections(rg.stations).map((s) => s.ends.map((e) => e.label)));
const head = d.rings.findIndex((rg) => rg.record === "seg.head_neck");
const hs = window.FreyjaBodyPage.drawnSections(d.rings[head].stations);
extra.chord = hs.flatMap((s, k) => s.ends.map((e, i) => e.label === "short" ? [k, i, e.point_m, d.rings[head].stations[k].centre_m] : null)).filter(Boolean);
""")
    assert r["fails"] == [], r["fails"]
    relabelled, short = 0, []
    for rg, got in zip(d["rings"], r["drawn"]):
        want = py_drawn(rg["stations"])
        assert got == want, rg["record"]
        relabelled += sum(e["label"] == "cut_plane" and g == "skin" for s, row in zip(rg["stations"], got) for e, g in zip(s["ends"], row))
        short += [(rg["record"], k, rg["stations"][k]["ends"][i]["ray"]) for k, row in enumerate(got) for i, g in enumerate(row) if g == "short"]
    cut = sum(e["label"] == "cut_plane" for rg in d["rings"] for s in rg["stations"] for e in s["ends"])
    print(f"memo 122: {relabelled} of {cut} cut-plane ends drawn as skin; short rays {short}")
    assert 0 < relabelled < cut
    assert short and {x[0] for x in short} == {"seg.head_neck"} and {x[2] for x in short} == {"ant"}, short
    for k, i, p, c in r["chord"]:   # a short end is drawn on its neighbours' chord, along its own ray
        s = next(rg for rg in d["rings"] if rg["record"] == "seg.head_neck")["stations"][k]
        a, b = s["ends"][(i - 1) % 8]["ray_mm"], s["ends"][(i + 1) % 8]["ray_mm"]
        chord = a * b / ((a + b) * math.sin(math.pi / 4))
        assert abs(np.linalg.norm(np.array(p) - np.array(c)) * 1000 - chord) < 1e-6
        u = (np.array(s["ends"][i]["point_m"]) - np.array(c)) / np.linalg.norm(np.array(s["ends"][i]["point_m"]) - np.array(c))
        assert np.allclose((np.array(p) - np.array(c)) / np.linalg.norm(np.array(p) - np.array(c)), u, atol=1e-9)


def test_g_c8_and_the_page(tmp_path):
    d = body_doc()
    site = tmp_path / "site" / "vendor"
    site.mkdir(parents=True)
    shutil.copy(THREE, site / "three.min.js")  # the page loads three.js on demand, from vendor/ beside it
    app = app_for(REPO)
    meshes = sorted({p["mesh"] for p in d["parts"]})
    targets = ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/scene", "/api/body"] + [f"/api/ui/file?path={m.replace('/', '%2F')}&raw=1" for m in meshes]
    r = app_page(tmp_path, app, targets, JS + r"""
await sleep(1500);
const B = window.FreyjaBody;
check("the test handle is there", !!B);
extra.parts = B.parts(); extra.counts = B.counts(); extra.hrefs = B.hrefs(); extra.lights = B.lights(); extra.gems = B.gems(); extra.metal = B.metal();
extra.nonFinite = B.nonFinite(); extra.renderer = B.renderer(); extra.reduce = B.reduce; extra.moving = B.moving(); extra.cam = B.camera(); extra.view = B.view();
extra.nimbus = {};
for (const m of ["light", "mass", "falls"]) { const s = $(".sec-body select"); s.value = m; s.dispatchEvent(new Event("change")); await sleep(30); extra.nimbus[m] = { seg: B.nimbus(), legend: $(".glegend").textContent }; }
extra.list = $$(".glist a").map((a) => a.getAttribute("href"));
extra.dots = $$(".glist a[data-id]").map((a) => [a.dataset.id, a.querySelector(".dot").className]);
extra.banners = $(".gbanners").textContent;
extra.trunkLink = $$(".gbanners a").map((a) => a.getAttribute("href"));
extra.presets = $$(".sec-body [data-preset]").map((b) => b.dataset.preset);
extra.root = $(".sec-body").className;
""", start="#/body")  # this file's app_page asks for reduced motion: the opening move is skipped
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    bodies = {b["name"]: b for b in d["bodies"]}
    worst, n = 0.0, 0
    for p in d["parts"]:
        v, _ = registry.read_stl(REPO / p["mesh"])
        b = bodies[p["body"]]
        w = (qmat(b["world_quat"]) @ (v / 1000.0).T).T + np.array(b["world_pos"])
        sides = {"right": (w.min(axis=0), w.max(axis=0))}
        m = w * np.array([1, -1, 1])
        sides["left"] = (m.min(axis=0), m.max(axis=0))
        for side in p["sides"]:
            got = next(x for x in r["parts"] if x["id"] == p["id"] and x["side"] == side)
            worst = max(worst, float(np.abs(np.array(got["min"]) - sides[side][0]).max()), float(np.abs(np.array(got["max"]) - sides[side][1]).max()))
            n += 1
    print(f"G-C8: {n} placed copies, worst bound error {worst:.2e} m")
    assert n == sum(len(p["sides"]) for p in d["parts"]) == len(r["parts"]) and worst <= TOL
    # Amendment 4, item 1: the rings are the body; every bound body has a hit target; a body no ledger covers is a schematic bone line
    c = r["counts"]
    ledger_bodies = {x["body"] for x in d["rings"]} | {x["body"].replace("_right", "_left") for x in d["rings"] if x["mirror"]}
    assert c["stations"] == sum(len(x["stations"]) for x in d["rings"]) and c["surfaces"] == len(d["rings"])
    assert c["cutArcs"] > 0 and c["skinArcs"] + c["cutArcs"] == 8 * c["stations"]
    assert c["schematic"] == [b["name"] for b in d["bodies"] if b["segment"] and b["name"] not in ledger_bodies] == ["toe_right", "toe_left"]
    assert r["nonFinite"] == []  # memo 122: an error bar stated as "unstated" made a sphere of radius NaN (three.js logged it)
    assert c["schematicLines"] == []  # memo 122: the toes' segment (the foot) has rings, so no bone line runs out past the foot
    assert c["hits"] == len(ledger_bodies) + len(c["schematic"]) and c["joints"] == sum(len(j["hinges"]) for j in d["joints"]) + len(d["other_hinges"])
    assert c["frames"] == sum(len(x["frames"]) for x in d["characterization"])
    assert {f"#/files/{p['sidecar'].replace('/', '%2F')}" for p in d["parts"]} <= set(r["hrefs"])
    assert {f"#/files/{x['path'].replace('/', '%2F')}" for x in d["characterization"]} <= set(r["hrefs"])
    assert {f"#/thread/{s['id']}" for s in d["segments"]} <= set(r["hrefs"]) and all(h.startswith("#/") for h in r["hrefs"])
    # item 3: the trunk and head are drawn, labelled provisional, linked to the node
    assert "provisional trunk offset" in r["banners"] and "/roadmap/#/node/rm.v1-trunk-offset-decided" in r["trunkLink"]
    # item 4: the graph's light, computed by the same function, equal to Python's reading of the rule; the gems are tags.yaml's, lifted
    from test_ui_graph import py_lights
    py = py_lights(build.build_root(REPO))
    assert r["lights"] == {s: py.get(s) for s in r["lights"]} and sorted(r["lights"]) == sorted(s["id"] for s in d["segments"])
    colour = {"blue": "#62b6ff", "amber": "#ffb238", "red": "#ff5a4f", "violet": "#b59cff"}  # Amendment 2's light colours
    assert r["nimbus"]["light"]["seg"] == {s: colour.get(l) for s, l in r["lights"].items()}
    regions = json.loads(app.handle("GET", "/api/thread/scene", HOST).body)["regions"]
    for s, g in r["gems"].items():
        assert g == py_lift(regions[REGION_OF[s]]), s
    assert all(x["seg"][s] is None or x["seg"][s].startswith("#") for x in r["nimbus"].values() for s in x["seg"])
    assert "Light" in r["nimbus"]["light"]["legend"] and "% used" in r["nimbus"]["mass"]["legend"] and "case" in r["nimbus"]["falls"]["legend"]
    for m in ("mass", "falls"):  # one gold-to-amber ramp
        assert all(v is None or v == ramp_at(v) for v in r["nimbus"][m]["seg"].values()), m
    assert dict(r["dots"]) == {i: "dot l-" + (py.get(i) or "none") for i, _ in r["dots"]}
    assert r["metal"]["metalness"] >= 0.9 and r["metal"]["roughness"] <= 0.25 and r["metal"]["env"] == r["renderer"]
    assert r["reduce"] and not r["moving"] and r["view"] == "three" and abs(r["cam"]["az"] + math.pi / 4) < 1e-9  # reduced motion: straight to three-quarter
    assert r["presets"] == ["three", "front", "side", "top", "fit"] and "sec-thread" in r["root"]


REGION_OF = {"seg.pelvis": "pelvis", "seg.abdomen": "torso", "seg.thorax": "torso", "seg.head_neck": "head", "seg.upper_arm": "arm", "seg.forearm": "arm",
             "seg.hand": "hand", "seg.thigh": "leg", "seg.shank": "leg", "seg.foot": "foot"}  # the prototype's, as logic.js copies it (Amendment 3, ruling 2)


def py_lift(hex_):
    """WCAG AA against the night (#05080f): mixed toward white in 5 % steps until the contrast is at least 4.5."""
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    base = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    for k in range(21):
        f = k * 0.05
        h = "#" + "".join(f"{round(x + (255 - x) * f):02x}" for x in base)
        a, b = lum(h), lum("#05080f")
        if (max(a, b) + 0.05) / (min(a, b) + 0.05) >= 4.5:
            return h
    return "#ffffff"


def ramp_at(hex_):
    """hex_ itself when it lies on the gold-to-amber ramp (#c9a45c to #ffb238), to rounding."""
    a, b = np.array([0xc9, 0xa4, 0x5c]), np.array([0xff, 0xb2, 0x38])
    c = np.array([int(hex_[i:i + 2], 16) for i in (1, 3, 5)])
    t = float(np.clip(np.dot(c - a, b - a) / np.dot(b - a, b - a), 0, 1))
    return hex_ if np.abs(a + (b - a) * t - c).max() <= 1.0 else None


def test_no_green_for_health():
    """Amendment 4: green is not used for health anywhere in the app."""
    body = (REPO / "tools" / "ui" / "static" / "body.js").read_text(encoding="utf-8")
    app = (REPO / "tools" / "ui" / "static" / "app.js").read_text(encoding="utf-8")
    index = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    assert "WORK_COLOUR" not in app and "#59a14f" not in body and "green" not in body.lower()
    live = re.search(r"#live\.on i \{([^}]*)\}", index).group(1)
    assert "--c-ready" not in live  # the roadmap palette's green is its `ready` status, not health
    for name, src in (("logic.js", (REPO / "tools" / "ui" / "static" / "logic.js").read_text(encoding="utf-8")),):
        light = re.search(r"const LIGHT_COLOUR = \{([^}]*)\}", src).group(1)
        assert "green" not in light, name
