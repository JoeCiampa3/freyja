"""
Body mesh brief 1, T5: sim/scripts/gait_replay.py, `fy gait replay` (gates G-B1, G-B2's file half, G-B3's data half, G-B5).

Offline, on a synthetic dataset whose answer is known: two subjects of three strides each at 1.4 m/s, every stride's sagittal angles one
shape times an amplitude (0.8, 1.0, 1.2 and 0.9, 1.05, 1.1), so the stride closest to the mean curve is the one whose amplitude is closest
to the mean amplitude, 1.0083: S1's stride 1 overall, S2's stride 1 within S2. The retargeting is the real model's and the gait pipeline's.

Run from the repo root:
    python -m pytest tests/test_gait_replay.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "tools"))

import gait  # noqa: E402
import gait_replay as gr  # noqa: E402
import retarget  # noqa: E402

AMPS = {"S1": (0.8, 1.0, 1.2), "S2": (0.9, 1.05, 1.1)}
SPEC = "replay_fixture"
RECORD = "20261217-0900-" + SPEC
G_B1_TOL = 1e-9  # the brief's: same code, float64


def _stride(a, k):
    """(ik (101, 18), fp (2, 101, 7), T): one synthetic stride of amplitude a; stride k of a subject lasts 1.00 + 0.01 k s."""
    ph = 2 * np.pi * np.arange(101) / 100
    ch = {n: np.zeros(101) for n in retarget._channels()}
    ch.update(pelvis_tilt=2 * np.sin(2 * ph), pelvis_list=np.sin(ph), pelvis_rotation=90 + 4 * np.sin(ph), pelvis_tx=0.58 + 0.01 * np.sin(2 * ph),
              pelvis_ty=0.96 + 0.015 * np.cos(2 * ph), pelvis_tz=-1.05 + 0.02 * np.sin(ph),
              hip_flexion_r=a * (5 + 22 * np.cos(ph)), hip_flexion_l=a * (5 + 22 * np.cos(ph + np.pi)),
              hip_adduction_r=3 * np.sin(ph), hip_adduction_l=-3 * np.sin(ph), hip_rotation_r=np.full(101, -10.0), hip_rotation_l=np.full(101, -4.0),
              knee_angle_r=-a * (25 - 20 * np.cos(ph - 4.0)), knee_angle_l=-a * (25 - 20 * np.cos(ph - 4.0 + np.pi)),
              ankle_angle_r=a * (3 + 10 * np.sin(ph)), ankle_angle_l=a * (3 + 10 * np.sin(ph + np.pi)))
    ik = np.stack([ch[n] for n in retarget._channels()], axis=1)
    fp = np.zeros((2, 101, 7))
    k_ = np.arange(101)
    fp[0, :, 6] = k_ < 62
    fp[1, :, 6] = (k_ >= 50) | (k_ < 12)
    return ik, fp, 1.0 + 0.01 * k


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("replay")
    proc = tmp / "processed"
    proc.mkdir()
    subjects = {}
    for s, amps in AMPS.items():
        st = [_stride(a, k) for k, a in enumerate(amps)]
        n = len(st)
        np.savez(proc / f"{s}.npz", **{"1.4_ik": np.array([x[0] for x in st]), "1.4_fp": np.array([x[1] for x in st]),
                                         "1.4_duration_s": np.array([x[2] for x in st]), "1.4_id": np.zeros((n, 101, 18)),
                                         "1.4_foot_markers": np.zeros((n, 101, 2, 2, 3))})
        subjects[s] = {"height_m": 1.70, "mass_kg": 65.0, "sex": "F", "hip_in_pelvis_os_m": [-0.07, -0.07, 0.087],
                       "static_dumas_tilt_deg": 15.0, "static_pelvis_pitch_deg": 0.0, "strides": {"1.4": n}}
    manifest = tmp / "manifest.json"
    manifest.write_text(json.dumps({"subjects": subjects}, sort_keys=True), encoding="utf-8")
    spec = yaml.safe_load((REPO / "sim" / "scenarios" / "gait" / "walk_treadmill.yaml").read_text(encoding="utf-8"))
    spec.update(name=SPEC, speeds_mps=[1.4], subjects=None, stride_cap_per_subject=None)
    specs = tmp / "specs"
    specs.mkdir()
    (specs / f"{SPEC}.yaml").write_text(yaml.safe_dump(spec, sort_keys=True), encoding="utf-8")
    gait_dir = tmp / "gait"
    (gait_dir / "20261201-0800-other_spec").mkdir(parents=True)
    (gait_dir / ("20261210-0800-" + SPEC)).mkdir()
    (gait_dir / RECORD).mkdir()
    kw = dict(specs_dir=specs, processed=proc, manifest_path=manifest, gait_dir=gait_dir)
    built = gr.build(SPEC, 1.4, **kw)
    return {"kw": kw, "built": built, "spec": spec, "manifest": json.loads(manifest.read_text(encoding="utf-8")), "proc": proc, "gait_dir": gait_dir}


def _cycle(fx, subject, index):
    task = gr.stride_task(fx["spec"], fx["manifest"], gait.simrun.MODEL_FILE, fx["proc"], "1.4", subject, index)
    return gait.stride_cycles(task)[0]


def test_the_default_stride_is_the_one_closest_to_the_speeds_mean_curve(fx):
    arrays, doc, record, name = fx["built"]
    assert (doc["subject"], doc["stride_index"], doc["selection"]["strides_in_mean"]) == ("S1", 1, 6)
    assert record.name == RECORD and name == "1p4-S1-s01"  # the newest record of this spec, not another spec's
    _, doc2, _, name2 = gr.build(SPEC, 1.4, subject="S2", **fx["kw"])
    assert (doc2["subject"], doc2["stride_index"], name2) == ("S2", 1, "1p4-S2-s01")
    assert doc2["selection"]["rms_deg"] > doc["selection"]["rms_deg"]


def test_g_b1_the_replay_at_the_strides_phase_points_is_the_cycles_grid(fx):
    """G-B1: the replay's pose at the stride's 101 phase points, less the root's added progression, equals the cycle's grid() within 1e-9; and
    every sampled frame is the replay's pose at its t."""
    arrays, doc, _, _ = fx["built"]
    cyc = _cycle(fx, "S1", 1)
    rp = gr.Replay(cyc, 1.4)
    grid = cyc.grid()[0]
    worst = 0.0
    for k in range(101):
        t = cyc.T * k / 100
        q = rp.pose(t)[0]
        q[rp.x_adr] -= 1.4 * t
        worst = max(worst, float(np.abs(q - grid[k]).max()))
    assert worst <= G_B1_TOL, worst
    for j in (0, 1, len(arrays["t"]) // 2, len(arrays["t"]) - 1):
        assert np.abs(arrays["qpos"][j] - rp.pose(arrays["t"][j])[0]).max() <= G_B1_TOL
    assert doc["stride_s"] == pytest.approx(1.01)


def test_the_replay_samples_three_strides_at_500_hz_in_the_run_format(fx):
    arrays, doc, _, _ = fx["built"]
    t = arrays["t"]
    assert doc["strides"] == 3 and doc["timestep_s"] == 0.002
    assert np.allclose(np.diff(t), 0.002) and t[0] == 0 and t[-1] < 3 * 1.01 <= t[-1] + 0.002 + 1e-12  # the last frame is the last before the third stride ends
    assert sorted(arrays) == ["joint_names", "q", "qd", "qpos", "qpos_names", "t"]  # no tau: the pipeline has none at these samples
    names = list(arrays["qpos_names"])
    m = gait.mujoco.MjModel.from_xml_path(str(gait.simrun.MODEL_FILE))
    assert names == gait.simrun.qpos_names(m) and arrays["qpos"].shape == (len(t), m.nq)
    for c, j in enumerate(arrays["joint_names"]):
        assert np.array_equal(arrays["q"][:, c], arrays["qpos"][:, names.index(str(j))])


def test_g_b3_the_root_walks_on_with_no_seam_at_a_stride_boundary(fx):
    """G-B3's data half: no root step at a stride boundary is larger than twice the largest root step inside a stride (a seam would be a jump
    of a whole stride); the root's x advances at the walking speed on average."""
    arrays, doc, _, _ = fx["built"]
    names = list(arrays["qpos_names"])
    xyz = arrays["qpos"][:, [names.index(n) for n in names if n.endswith(("_x", "_y", "_z")) and n.startswith(names[0][:-2])]]
    steps = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
    t, T = arrays["t"], doc["stride_s"]
    boundary = np.floor(t[1:] / T) != np.floor(t[:-1] / T)
    assert boundary.sum() == 2
    assert steps[boundary].max() <= 2 * steps[~boundary].max(), (steps[boundary].max(), steps[~boundary].max())
    k = int(round(T / 0.002))
    adv = (xyz[k:, 0] - xyz[:-k, 0]) / (t[k:] - t[:-k])
    assert abs(adv.mean() - 1.4) < 0.05  # the cycle's own x swings within a stride; only the mean is the speed


def test_g_b5_the_same_spec_speed_and_subject_give_identical_arrays(fx):
    arrays, doc, _, _ = fx["built"]
    again, doc2, _, _ = gr.build(SPEC, 1.4, **fx["kw"])
    assert sorted(again) == sorted(arrays)
    for k in arrays:
        assert np.array_equal(again[k], arrays[k]), k
    assert doc2 == doc


def test_g_b2_the_files_say_kinematics_only_and_are_gitignored(fx, tmp_path):
    """G-B2's file half: the writer writes the two files of one replay and nothing else, both say the replay is kinematics only, and the
    repo ignores every sim/gait/<id>/replay/ path, so writing a replay changes no tracked file."""
    arrays, doc, _, name = fx["built"]
    rec = tmp_path / RECORD
    rec.mkdir()
    npz, js = gr.write(arrays, doc, rec, name)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()) == [
        f"{RECORD}/replay/{name}.json", f"{RECORD}/replay/{name}.npz"]
    back = json.loads(js.read_text(encoding="utf-8"))
    assert back["kinematics_only"] is True and back["label"] == "gait replay: kinematics only, no contact forces"
    assert "no contact solver ran and no contact forces were recorded" in back["note"][0] and "speed times t" in back["note"][1]
    assert back["schema"] == "gait-replay/1" and "CC BY 4.0" in back["attribution"]
    with np.load(npz) as z:
        assert sorted(z.files) == sorted(arrays) and "tau" not in z.files and "normal_n" not in z.files
    for p in (f"sim/gait/{RECORD}/replay/{name}.npz", f"sim/gait/{RECORD}/replay/{name}.json"):
        assert subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", p]).returncode == 0, p


def test_the_replay_refuses_what_it_cannot_play(fx):
    with pytest.raises(gr.ReplayError, match="no speed 1.6"):
        gr.build(SPEC, 1.6, **fx["kw"])
    with pytest.raises(gr.ReplayError, match="no subject S9"):
        gr.build(SPEC, 1.4, subject="S9", **fx["kw"])
    with pytest.raises(gr.ReplayError, match="at least 1"):
        gr.build(SPEC, 1.4, strides=0, **fx["kw"])
    with pytest.raises(gr.ReplayError, match="run `fy gait replay_fixture` first"):
        gr.build(SPEC, 1.4, **{**fx["kw"], "gait_dir": fx["gait_dir"] / "20261201-0800-other_spec"})


def test_fy_gait_replay_goes_to_the_replay_and_plain_fy_gait_does_not(monkeypatch):
    from fy import cli as fy_cli
    seen = []
    monkeypatch.setattr(gr, "main", lambda a: seen.append(("replay", a)) or 0)
    monkeypatch.setattr(gait, "main", lambda a: seen.append(("gait", a)) or 0)
    fy_cli.run_gait(REPO, ["replay", "walk_treadmill", "--speed", "1.4"])
    fy_cli.run_gait(REPO, ["walk_treadmill"])
    assert seen == [("replay", ["walk_treadmill", "--speed", "1.4"]), ("gait", ["walk_treadmill"])]
