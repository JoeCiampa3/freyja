"""analysis/shoulder_packaging.py (shoulder packaging brief): gates G1 to G6.

G1 and G2 build the screen (no cache) in a temporary root holding only the declared files and the catalog, so they also show that the script reads
nothing else. G3 and G4 are synthetic. G5 reads the committed output's own comparison with data/shoulder/fall_arc.json, which G6's rebuild reproduces.
G6 and the keep-out's comparison with memo 71's paths need data/envelope/cache/ (gitignored) and skip without it, saying so."""
import importlib.util
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))
SPEC = importlib.util.spec_from_file_location("shoulder_packaging", ROOT / "analysis" / "shoulder_packaging.py")
sp = importlib.util.module_from_spec(SPEC)
sys.modules["shoulder_packaging"] = sp
SPEC.loader.exec_module(sp)

from thread import addr  # noqa: E402

OUT = ROOT / sp.OUT
CACHE = ROOT / "data" / "envelope" / "cache"
HAS_CACHE = (CACHE / "thorax.npz").exists() and (CACHE / "upper_arm_R.npz").exists()


def committed():
    return json.loads(OUT.read_text(encoding="utf-8"))


def copy_root(tmp_path) -> Path:
    for rel in sp.INPUTS_DECL.sources() + sp.catalog_files(ROOT):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return tmp_path


# ---- G1 -----------------------------------------------------------------------------------------------------------------------------------------

def test_g1_every_demand_figure_equals_its_address():
    out = committed()
    demand = json.loads((ROOT / sp.DEMAND).read_text(encoding="utf-8"))
    blocks = [out["demand"]] + [s["demand"] for s in out["information_rows"]["screens"].values()]
    for block in blocks:
        for a in sp.AXES:
            d = block[str(a)]
            ok, v = addr.pointer_get(demand, d["addresses"]["static"].split("#", 1)[1])
            assert ok and d["static_Nm"] == v
            for row, (w, pl) in d["rows"].items():
                ok, v = addr.pointer_get(demand, d["addresses"][f"peak_speed_{row}"].split("#", 1)[1])
                assert ok and d["peak_speed_rad_s"][row] == v
                peaks = [abs(t["peaks"][str(a)]["tau_Nm"]) for t in demand["D3"]["trials"] if t["omega_pk_deg_s"] == w and t["payload"] == pl]
                assert d[f"swing_peak_{row}_Nm"] == max(peaks)
                # the kept samples (every 4th of 401, demand.json's own decimation) peak at or just below the trials' own peaks (memo 72: a refinement to
                # 1601 samples moved the governing peaks by at most 6.9e-4 N m)
                got = d[f"swing_peak_{row}_from_samples_Nm"]
                assert got <= max(peaks) + 1e-4 and got >= max(peaks) * (1 - 1e-3), (a, row, got, max(peaks))
            if d["rows"]["loaded"][0] == 360.0:                     # demand.json's own summary of the 360 deg/s, 1 kg row
                assert d["swing_peak_loaded_Nm"] == demand["D4"][str(a)]["swing_peak_1kg_Nm"]["360"]
    # the packaging brief's table (360 / 720), to its printed digits, from the information pair that keeps those rows
    old = out["information_rows"]["screens"]["360/720"]["demand"]
    want = {1: (8.7, 20.6, 27.4), 2: (12.1, 31.3, 42.3), 3: (4.7, 9.8, 9.0)}   # on k 1.051120 (memo 113b: 27.4065, 31.3293 / 42.2845, 9.8361); (8.7, 20.6, 27.5),
    #   (12.1, 31.4, 42.4), (4.7, 9.9, 9.0) on k 1.052736 (memo 104b; memo 106);
    #   (8.7, 20.7, 27.6), (12.1, 31.5, 42.5), (4.8, 9.9, 9.0) on the k of adr-0040 D6;
    #   the brief printed (8.7, 20.5, 27.4), (12.1, 31.3, 42.2), (4.7, 9.8, 9.0) (memo 96)
    for a, (st, l, u) in want.items():
        d = old[str(a)]
        assert (round(d["static_Nm"], 1), round(d["swing_peak_loaded_Nm"], 1), round(d["swing_peak_unloaded_from_samples_Nm"], 1)) == (st, l, u)


def test_g1_every_actuator_value_equals_its_catalog_entry():
    out = committed()
    files = sp.catalog_files(ROOT)
    assert [c["file"] for c in out["catalog"]] == files
    for c in out["catalog"]:
        fm = sp.front_matter(ROOT, c["file"])
        assert c["id"] == fm["id"] and c["category"] == fm["category"]
        assert c["ratio"] == fm["mechanical"]["reduction_ratio"]
        assert (c["mass_g"], c["od_mm"], c["length_mm"], c["bore_mm"]) == tuple(fm["physical"][k] for k in ("mass_g", "outer_diameter_mm", "length_mm", "hollow_bore_mm"))
        assert c["km_nm_per_sqrt_w"] == fm["motor"]["km_nm_per_sqrt_w"] and c["rotor_inertia_gcm2"] == fm["motor"]["rotor_inertia_gcm2"]
        assert c["suspect_fields"] == list(fm["suspect_fields"] or [])
        for r, fr in zip(c["ratings"], fm["ratings"]):
            assert all(r[k] == fr[k] for k in ("voltage_v", *sp.RATING_KEYS))
    assert not any(c["category"] == "gimbal_motor" for c in out["catalog"]), "T0a pruned every gimbal_motor entry"


def _row(tables, key, e_id):
    return next(r for r in tables[key] if r["id"] == e_id)


def test_g1_a_catalog_value_and_a_demand_value_move_the_output(tmp_path):
    root = copy_root(tmp_path)
    base = sp.build_screen(root)["tables"]
    key = "3|direct"
    e_id = "cubemars-ak70-10-kv100"
    rel = f"{sp.CATALOG_DIR}/{e_id}.md"
    text = (root / rel).read_text(encoding="utf-8")
    (root / rel).write_text(text.replace("  rated_torque_nm: 8.3\n", "  rated_torque_nm: 9.3\n"), encoding="utf-8")
    moved = sp.build_screen(root)["tables"]
    assert _row(moved, key, e_id)["u"] != _row(base, key, e_id)["u"]
    (root / rel).write_text(text, encoding="utf-8")
    p = root / sp.DEMAND
    d = json.loads(p.read_text(encoding="utf-8"))
    d["D4"]["3"]["static_Nm"]["design"] *= 1.5
    p.write_text(json.dumps(d), encoding="utf-8")
    moved = sp.build_screen(root)["tables"]
    assert _row(moved, key, e_id)["u"]["thermal"] > _row(base, key, e_id)["u"]["thermal"]


# ---- G2 -----------------------------------------------------------------------------------------------------------------------------------------

def test_g2_unread_edits_leave_the_inputs_hash_and_read_edits_move_it(tmp_path):
    root = copy_root(tmp_path)
    h0 = sp.inputs_hash(root)
    assert h0 == sp.inputs_hash(ROOT), "the copied root does not hash as the repo: the hash reads a file it does not declare"

    def edit(rel, fn, expect_same):
        p = root / rel
        before = p.read_bytes()
        fn(p)
        h = sp.inputs_hash(root)
        p.write_bytes(before)
        assert (h == h0) == expect_same, (rel, expect_same)

    def json_edit(fn):
        def go(p):
            d = json.loads(p.read_text(encoding="utf-8"))
            fn(d)
            p.write_text(json.dumps(d), encoding="utf-8")
        return go
    # the demand file: an unread part, then a read value
    edit(sp.DEMAND, json_edit(lambda d: d["D1"]["entries"]["S4"].__setitem__("least_angle_deg", 9.0)), True)
    edit(sp.DEMAND, json_edit(lambda d: d["gates"].__setitem__("G1", {})), True)
    edit(sp.DEMAND, json_edit(lambda d: d["D4"]["2"]["static_Nm"].__setitem__("design", 13.0)), False)
    edit(sp.DEMAND, json_edit(lambda d: d["samples"]["torque"][0][1].__setitem__(5, 99.0)), False)
    # a catalog entry: its notes and its Markdown body are unread; a rating is read
    rel = f"{sp.CATALOG_DIR}/cubemars-ake90-8-kv35.md"
    edit(rel, lambda p: p.write_text(p.read_text(encoding="utf-8") + "\nAn unread line of the body (G2).\n", encoding="utf-8"), True)
    edit(rel, lambda p: p.write_text(p.read_text(encoding="utf-8").replace("notes:\n", "notes:\n- an unread note (G2)\n", 1), encoding="utf-8"), True)
    edit(rel, lambda p: p.write_text(p.read_text(encoding="utf-8").replace("  rated_torque_nm: 55\n", "  rated_torque_nm: 56\n", 1), encoding="utf-8"), False)
    # the inputs file: a note is unread, a value is read
    def yaml_edit(fn):
        def go(p):
            d = yaml.safe_load(p.read_text(encoding="utf-8"))
            fn(d)
            p.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return go
    edit(sp.INPUTS, yaml_edit(lambda d: d["bus"]["nominal"].__setitem__("note", "edited (G2)")), True)
    edit(sp.INPUTS, yaml_edit(lambda d: d["capstan"]["r_min"].__setitem__("value", 9)), False)
    # room.json: an unread part, then a read value
    edit(sp.ROOM, json_edit(lambda d: d.__setitem__("unheld_sheet", {})), True)
    edit(sp.ROOM, json_edit(lambda d: d["ball"].__setitem__("R_B_mm", 30.0)), False)


def test_g2_the_catalog_files_ending_up_in_texts_are_every_entry():
    texts = sp.catalog_texts(ROOT)
    files = {k.split("#", 1)[0] for k in texts}
    assert files == set(sp.catalog_files(ROOT)) and len(files) == 47 + sum(1 for f in sp.catalog_files(ROOT) if not Path(f).name.startswith("cubemars-"))
    assert committed()["inputs"] == f"sha256:{sp.inputs_hash(ROOT)}", f"{sp.OUT} is stale: rerun analysis/shoulder_packaging.py"


# ---- G3 -----------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mu, bend", [(0.0, 0.0), (0.1, 2.0), (0.2, 3.7)])
def test_g3_the_chain_equals_the_closed_form_and_conserves_power(mu, bend):
    rng = np.random.default_rng(0)
    tau = rng.uniform(0.5, 50.0, 50)
    w = rng.uniform(0.1, 30.0, 50)
    r_cap, r_drum, eta = 0.0293, 0.0071, 0.95
    ch = sp.cable_chain(tau, w, r_cap, r_drum, eta, mu, bend)
    t_cf, w_cf = sp.chain_closed_form(tau, w, r_cap, r_drum, eta, mu, bend)
    assert np.max(np.abs(ch["tau_act"] - t_cf)) <= 1e-9 and np.max(np.abs(ch["omega_act"] - w_cf)) <= 1e-9
    resid = ch["P_act"] - ch["P_joint"] - ch["P_loss_capstan"] - ch["P_loss_conduit"]
    assert np.max(np.abs(resid)) <= 1e-9
    # the screen's own map is the same chain: N = r_cap / r_drum, eta = eta_cap, loss = e^(mu sum theta)
    t2, w2 = sp.to_actuator(tau, w, r_cap / r_drum, eta, math.exp(mu * bend))
    assert np.max(np.abs(t2 - t_cf)) <= 1e-9 and np.max(np.abs(w2 - w_cf)) <= 1e-9
    # without loss the conduit costs nothing
    if mu == 0.0:
        assert np.max(np.abs(ch["P_loss_conduit"])) <= 1e-12


def test_g3_braking_multiplies_by_the_losses():
    t, w = sp.to_actuator(np.array([10.0]), np.array([-2.0]), 4.0, 0.9, 1.5)
    assert abs(t[0] - 10.0 * 0.9 / (4.0 * 1.5)) <= 1e-12 and abs(w[0] + 8.0) <= 1e-12
    t, _ = sp.to_actuator(np.array([10.0]), np.array([0.0]), 4.0, 0.9, 1.5)       # the hold pays the friction
    assert abs(t[0] - 10.0 * 1.5 / (4.0 * 0.9)) <= 1e-12


def test_the_hull_screen_equals_a_screen_of_every_sample():
    """The screen's rows from Hull equal a brute-force evaluation over every sample (random trials, both signs)."""
    rng = np.random.default_rng(1)
    tau = rng.normal(0, 20, (30, 41))
    qd = rng.normal(0, 8, (30, 41))
    h = sp.Hull(tau, qd)
    rating = {"rated_torque_nm": 30.0, "peak_torque_nm": 90.0, "rated_speed_rpm": 150.0, "no_load_speed_rpm": 300.0}
    f = {"envelope": 1.25, "recurring_peak": 1.25, "tail": 1.0, "thermal": 1.25}
    for N, eta, loss in ((1.0, 1.0, 1.0), (2.3, 0.95, 1.4), (1.1, 0.95, 1.2)):
        u = sp.screen_one(rating, {"c": h}, 5.0, N, eta, loss, f)["u"]
        ta, wa = sp.to_actuator(tau, qd, N, eta, loss)
        ta, wa = np.abs(ta), np.abs(wa)
        mot = tau * qd >= 0
        w0 = 300 * sp.RPM
        ok = wa <= w0
        capE = np.where(mot, sp.boundary(rating, wa, 30.0), sp.boundary(rating, wa, 30.0, motoring=False))
        capT = np.where(mot, sp.boundary(rating, wa, 90.0), sp.boundary(rating, wa, 90.0, motoring=False))
        env = np.max(np.where(ok, 1.25 * ta / np.maximum(capE, 1e-300), np.inf))
        tail = np.max(np.where(ok, ta / np.maximum(capT, 1e-300), np.inf))
        p95 = np.percentile(ta.max(axis=1), 95)
        assert (u["envelope"] == env == np.inf) or abs(u["envelope"] - env) <= 1e-9
        assert (u["tail"] == tail == np.inf) or abs(u["tail"] - tail) <= 1e-9
        assert abs(u["recurring_peak"] - 1.25 * p95 / 30.0) <= 1e-9
        assert abs(u["speed"] - wa.max() / w0) <= 1e-12


def test_the_boundary_is_the_line_through_the_cited_points():
    r = {"rated_torque_nm": 18.0, "peak_torque_nm": 53.0, "rated_speed_rpm": 235.0, "no_load_speed_rpm": 320.0}
    assert abs(sp.boundary(r, [235 * sp.RPM], 1e9)[0] - 18.0) <= 1e-9
    assert abs(sp.boundary(r, [320 * sp.RPM], 1e9)[0]) <= 1e-9
    assert sp.boundary(r, [0.0], 53.0)[0] == 53.0 and sp.boundary(r, [330 * sp.RPM], 53.0)[0] == 0.0
    assert sp.boundary(r, [300 * sp.RPM], 53.0, motoring=False)[0] == 53.0


# ---- G4 -----------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gap", [3.0, 11.5])
def test_g4_a_cylinder_against_a_cylinder_component(gap):
    comp = sp.Cylinder("component", [0, 0, 0], [0, 0, 1], 45.0, 81.5)
    clr = 5.0
    D = 20.0 + 45.0 + clr + gap
    cand = sp.Cylinder("candidate", [D, 0, 0], [0, 0, 1], 20.0, 40.0)
    m = sp.two_sided(cand, comp, clr)
    assert abs(m - gap) <= sp.oracle.SAMPLE_MM, m
    # at 30 deg between the axes the nearest points are the rims; the margin stays within the sample spacing of the analytic value
    cand2 = sp.Cylinder("candidate", [D, 0, 0], [0, math.sin(math.radians(30)), math.cos(math.radians(30))], 20.0, 10.0)
    exact = D - 45.0 - 20.0 * 1.0 - clr               # the rim's nearest point lies in the plane y = 0 at x = D - 20
    assert abs(sp.two_sided(cand2, comp, clr) - exact) <= sp.oracle.SAMPLE_MM


def test_g4_a_cylinder_against_the_keep_outs_synthetic_analogue():
    ko = sp.KeepOut([0, 0, 0], [100, 0, 0], 20.0, 5.0, math.radians(10.0), 30.0)
    cyl = sp.Cylinder("c", [100, 60, 0], [0, 0, 1], 10.0, 10.0)
    edge = 100 * np.array([math.cos(math.radians(10)), math.sin(math.radians(10)), 0.0])     # the cone's rim, nearest to the cylinder's axis
    exact = math.hypot(100 - edge[0], 60 - edge[1]) - 10.0 - 20.0
    m = float(ko.sdf(cyl.samples).min())
    assert abs(m - exact) <= sp.oracle.SAMPLE_MM, (m, exact)
    # beside the member: a cylinder parallel to the cone's rim generatrix, 20 mm off it in the plane; the member capsule binds at 20 - 4 - 5 = 11
    gen = np.array([math.cos(math.radians(10)), math.sin(math.radians(10)), 0.0])
    perp = np.array([-math.sin(math.radians(10)), math.cos(math.radians(10)), 0.0])
    cyl2 = sp.Cylinder("c", 50 * gen + 20 * perp, gen, 4.0, 10.0)
    assert abs(float(ko.sdf(cyl2.samples).min()) - 11.0) <= sp.oracle.SAMPLE_MM


def test_the_keep_out_holds_every_rotated_and_translated_pose_of_memo_71s_parts():
    """The keep-out's signed distance against memo 71's moving set (shoulder_fall_arc.Part, rotated about P by its rotation_path rule and translated by
    its axial rule): never above any pose's distance, and equal to the least over a dense set of poses within 0.5 mm."""
    P, sjc = np.zeros(3), np.array([30.0, -170.0, -40.0])
    R_B, r_c, dth, ax = 29.33, 8.68, math.radians(15.3), 60.0
    ko = sp.KeepOut(P, sjc, R_B, r_c, dth, ax)
    rest = [sp.fa.Part("ball", sjc, sjc, R_B), sp.fa.Part("capsule", P, sjc, r_c)]
    uc = (sjc - P) / np.linalg.norm(sjc - P)
    e1 = np.cross(uc, [0, 0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(uc, e1)
    from scipy.spatial.transform import Rotation
    poses = []
    for phi in np.radians(np.arange(0, 360, 3)):
        n = math.cos(phi) * e1 + math.sin(phi) * e2
        for th in np.linspace(0, dth, 12):
            Rm = Rotation.from_rotvec(n * th).as_matrix()
            poses.append([q.moved(Rm, P - Rm @ P) for q in rest])
    for dl in np.linspace(0, ax, 31):
        poses.append([rest[0].moved(np.eye(3), -dl * uc), sp.fa.Part("capsule", P, sjc - dl * uc, r_c)])
    rng = np.random.default_rng(3)
    X = sjc + rng.uniform(-90, 90, (400, 3))
    brute = np.min([np.min([q.sdf(X) for q in ps], axis=0) for ps in poses], axis=0)
    got = ko.sdf(X)
    outside = brute > 0
    assert np.all(got[outside] <= brute[outside] + 1e-9)
    assert np.max(brute[outside] - got[outside]) <= 0.5


# ---- G5 -----------------------------------------------------------------------------------------------------------------------------------------

def test_the_cable_and_the_bend_bound_are_the_inputs_rows():
    """The thinnest DM20 row whose spliced strength is at least 3 times the tension; the bend bound is D/d times d / 2."""
    assert sp.cable_for(ROOT, 2000.0)["diameter_mm"] == 2.5          # 3 x 2000 = 6.0 kN <= 8.2 kN
    assert sp.cable_for(ROOT, 3000.0)["diameter_mm"] == 3            # 9.0 kN > 8.2, <= 12.3
    assert sp.cable_for(ROOT, 13000.0)["diameter_mm"] is None        # 39 kN > 37.5
    ctx = sp.Context(ROOT)
    g = sp.bowden_geometry(ctx, 2, 8.0, 0.1, 61.6)
    assert not g["ok"] and g["r_bend_min_mm"] == pytest.approx(ctx.bend_ratio * g["cable"]["diameter_mm"] / 2)


def test_g5_the_recomputed_sweep_reproduces_memo_71s_ball_only_s_avail():
    g = committed()["gates"]["G5"]
    assert {(r["family"], r["path"]) for r in g["rows"]} >= {("forward", "R"), ("lateral", "R"), ("lateral", "A-A")}
    assert all(r["difference_mm"] <= 0.1 for r in g["rows"]) and g["pass"]


@pytest.mark.xfail(strict=True, reason="memo 106 (a known red): the committed r_c is 13.36 mm against adr-0025's 8.68; remove when adr-0025's r_c is revised or the packaging meets 8.68; owner Joe; review by 2027-01-11 (memo 111)")
def test_g5_delta_theta_res_is_adr_0025s():
    k = committed()["keep_out"]
    assert k["dtheta_matches_reference"] and abs(k["dtheta_res_deg"] - 15.3) <= 0.05
    assert k["r_c_mm"] == 8.68 and k["lever_min_mm"] == pytest.approx(167.3, abs=0.05)


# ---- G6 -----------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): G6 rebuilds data/shoulder/packaging.json from the thorax and upper-arm caches")
def test_g6_a_fresh_build_is_byte_identical_to_the_committed_build():
    """The committed file is itself a build, so this compares two builds byte for byte (one build here: 992 s alone on one worker and 1527 s inside
    the parallel suite, on 6 logical CPUs, memo 87; the two consecutive in-process builds of the commit were also compared, memo 75)."""
    testkit.rebuild_or_attest(OUT, lambda: sp.render(sp.build(ROOT)))  # test economy brief 1, T12: attested, or built and compared


@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): the region comparison needs the thorax and upper-arm caches")
def test_the_cast_once_region_holds_points_as_in_region_does():
    rng = np.random.default_rng(5)
    for name in ("thorax", "upper_arm_R"):
        seg = sp.field.Segment.load(CACHE / f"{name}.npz")
        lo = seg.o
        hi = seg.o + seg.h * np.array(seg.sd.shape)
        P = rng.uniform(lo, hi, (20000, 3))
        assert np.array_equal(sp.Region(seg)(P), seg.in_region(P)), name


def test_g6_the_committed_file_carries_no_timestamp_or_absolute_path():
    text = OUT.read_text(encoding="utf-8")
    assert "C:\\" not in text and "/Users/" not in text and "\\\\" not in text
    out = committed()
    assert out["generated_by"] == "analysis/shoulder_packaging.py" and out["inputs"].startswith("sha256:")
