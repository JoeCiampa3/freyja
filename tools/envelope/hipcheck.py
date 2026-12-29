"""The hip registration check (volume-extractor brief 8, item 6b; adr-0039 D2 to D4): report only, nothing is fixed.

Since adr-0039 D2 the conform does not move the sculpt sideways at the hip: the shear's lateral target at the HJC node is the hip-plane section's
own centroid, and the thigh frame's origin is the model's HJC (the sheet's lateral offset, 87.8 mm, adr-0039 D1) placed in that unmoved sculpt.
The pelvis body's origin is then on the midline (y = 0), and the same physical hip should read the same in both frames. This reports, in the
thigh frame and in the pelvis frame:

  * the signed skin distance (positive inside) at the model's HJC;
  * the skin distance, lateral, at the HJC plane from the HJC;
  * the lateral extent of the right half of the pelvis section at its HJC plane against the thigh's at its own, placed where the model places it, and the same two extents in the conformed
    mesh frame;
  * the hip-plane section centroid (adr-0039 D3: a soft-tissue centroid, not a joint centre; it used to be called the "mesh HJC") and the model's HJC minus it;
  * the thigh's shear under adr-0039 and under the rejected status quo, and the pelvis and thigh volumes under the status-quo target (the shear's lateral target at the hip the sheet's
    lateral offset): a translation of the trunk and a re-shear of the thigh, so no volume change expected, checked;
  * the HJC's AP target (adr-0048 D1: 21 mm anterior of the hip-plane section centroid), and the thigh's shear and hip-to-knee lean in x under it and under the
    pre-0048 target (the centroid itself).

The flag is the brief's, kept by adr-0039 D4: the two frames differ by more than 5 mm in any of the three quantities.
"""
from __future__ import annotations

import numpy as np

from . import bodies, decompose, features, field, frames, masses, trial, trunk

FLAG_MM = 5.0
STEP_IN_MM = 1.0                      # sections are taken this far inside each body's end plane


def _extent_y(sec, half: str | None = None):
    """(min y, max y) of the section's mask, optionally the half y < 0 (right) only."""
    m = sec.mask(0.0)
    if half == "right":
        m = m & (sec.y[None, :] < 0.0)
    if not m.any():
        return float("nan"), float("nan")
    ys = np.broadcast_to(sec.y[None, :], m.shape)[m]
    return float(ys.min()), float(ys.max())


def frame_numbers(thigh: field.Segment, pelvis: field.Segment, lateral_y_mm: float, hjc_x_mm: float, section_centroid_y_mm: float | None = None) -> dict:
    """Everything of the report that comes from the two built bodies. `lateral_y_mm` is the sheet's signed lateral offset of the right HJC (negative), `hjc_x_mm` the model's HJC x ahead of its
    pelvis origin. Heights: the thigh's origin is its HJC plane (z = 0); the pelvis body's lower plane is at z = -length."""
    t_o, p_o = np.array(thigh.meta["origin_xyz"], float), np.array(pelvis.meta["origin_xyz"], float)
    p_off = frames.segment_offset_mm("pelvis", pelvis.meta)
    # the model's HJC: thigh frame origin; pelvis frame (oracle) x = model x + offset = hjc_x - hjc_x = 0, y = the sheet's lateral offset, z the pelvis's lower plane
    hjc_thigh = np.array([0.0, 0.0, 0.0])
    hjc_pelvis = np.array([hjc_x_mm + p_off[0], lateral_y_mm, pelvis.z_top - pelvis.length])
    sd_t, sd_p = float(thigh.signed_distance(hjc_thigh[None, :])[0]), float(pelvis.signed_distance(hjc_pelvis[None, :])[0])
    sec_t = thigh.section(STEP_IN_MM)
    sec_p = pelvis.section(pelvis.length - STEP_IN_MM)
    lat_t = sec_t.ray((0.0, 0.0), 270)
    lat_p = sec_p.ray((hjc_pelvis[0], hjc_pelvis[1]), 270)
    tmin, _ = _extent_y(sec_t)
    pmin, _ = _extent_y(sec_p, "right")
    model_t = tmin + lateral_y_mm                                                           # the thigh's lateral extent where the model puts the thigh (its origin at the sheet's offset)
    mesh_t = tmin + (t_o[1] - p_o[1])                                                       # and where the mesh has it (the conformed frame: both origins in the conformed mesh)
    out = {
        "model_hjc": {"thigh_frame_mm": hjc_thigh.tolist(), "pelvis_frame_mm": [float(v) for v in hjc_pelvis]},
        "signed_skin_distance_at_hjc_mm": {"thigh_frame": sd_t, "pelvis_frame": sd_p, "difference": sd_p - sd_t},
        "lateral_skin_distance_at_hjc_plane_mm": {"thigh_frame": lat_t, "pelvis_frame": lat_p, "difference": lat_p - lat_t},
        "lateral_extent_right_half_pelvis_frame_mm": {"pelvis_section": pmin, "thigh_section_placed_by_the_model": model_t, "step_model_frames": model_t - pmin,
                                                      "thigh_section_placed_by_the_mesh": mesh_t, "step_conformed_mesh": mesh_t - pmin},
        "origins_conformed_mm": {"thigh": [float(v) for v in t_o], "pelvis": [float(v) for v in p_o], "thigh_minus_pelvis_y": float(t_o[1] - p_o[1])},
        "sheet_lateral_offset_mm": lateral_y_mm,
        "section_station_in_mm": STEP_IN_MM,
    }
    if section_centroid_y_mm is not None:                                                   # adr-0039 D3: the hip-plane section centroid, not a joint centre
        out["hip_section_centroid_from_midline_mm"] = float(abs(section_centroid_y_mm))
        out["model_hjc_minus_hip_section_centroid_mm"] = float(abs(lateral_y_mm) - abs(section_centroid_y_mm))
    out["flag"] = {"limit_mm": FLAG_MM, "frames_differ_by_more_than_limit": bool(abs(sd_p - sd_t) > FLAG_MM or abs(lat_p - lat_t) > FLAG_MM or abs(out["lateral_extent_right_half_pelvis_frame_mm"]["step_model_frames"]) > FLAG_MM),
                   "signed_distance": bool(abs(sd_p - sd_t) > FLAG_MM), "lateral_distance": bool(abs(lat_p - lat_t) > FLAG_MM), "step": bool(abs(out["lateral_extent_right_half_pelvis_frame_mm"]["step_model_frames"]) > FLAG_MM)}
    return out


def registration_numbers(root, mesh_path, voxel=2.0, rebuild_status_quo=True) -> dict:
    """The live registration's hip numbers: the hip-plane section centroid (y, from the midline), the thigh's shear under adr-0039 D2 and under the
    rejected status quo (the sheet's lateral offset as the hip's lateral target), and, with `rebuild_status_quo`, the thigh and pelvis bodies built
    again under the status quo: their volumes are expected unchanged (the trunk is translated and the thigh re-sheared; no section changes)."""
    inp = trial.load_inputs(root, mesh_path)
    feats = trial.find_features(inp)
    reg = trial.make_registration(inp, feats, "chords")
    old = trial.make_registration(inp, feats, "chords", hip_target="model")
    pre = trial.make_registration(inp, feats, "chords", hip_ap_target="section")          # adr-0048's comparison: the HJC on the section centroid in x
    lean = lambda r: float(r.shear_at_node("hjc")[0] - r.shear_at_node("kjc")[0])        # noqa: E731 - hip-to-knee lean in x: the knee section's x less the HJC's, in the unmoved sculpt (memo 113 finding 5)
    out = {"hip_target": reg.hip_target, "hip_section_centroid_y_mm": float(reg.centroids["hjc"][1]),
           "hip_ap_target": reg.hip_ap_target, "hip_ap_offset_mm": reg.hip_ap_offset_mm, "hip_section_centroid_x_mm": float(reg.centroids["hjc"][0]),
           "hjc_sculpt_x_mm": reg.hjc_sculpt_x_mm, "thigh_lean_x_mm": {"adr_0048": lean(reg), "section_centroid": lean(pre)},
           "thigh_shear_mm": {"adr_0039": reg.summary()["shear_mm"]["thigh"], "status_quo": old.summary()["shear_mm"]["thigh"], "section_centroid_ap": pre.summary()["shear_mm"]["thigh"]},
           "thigh_shear_deg": {"adr_0039": reg.summary()["shear_deg"]["thigh"], "status_quo": old.summary()["shear_deg"]["thigh"], "section_centroid_ap": pre.summary()["shear_deg"]["thigh"]}}
    if rebuild_status_quo:
        out["status_quo_shear_target"] = _bodies_under(root, inp, feats, old, voxel)
    return out


def _bodies_under(root, inp, feats, reg, voxel) -> dict:
    thigh = trial.build_segment(inp, feats, reg, "thigh", voxel)
    table = masses.load_dumas_table1(root)
    raster = features.BodyRaster(inp.V, inp.F, inp.stature_mesh + 10.0, h=bodies.RASTER_MM)
    prof = decompose.profile(raster)
    names = np.array(decompose.labels(inp.V, inp.F, raster, feats["crotch_apex_mm"], decompose.neck_height(prof, inp.stature_mesh)))
    ax = bodies.axilla(prof, feats["crotch_apex_mm"])
    sh = {"ajc": inp.sheet.ajc, "kjc": inp.sheet.kjc, **trunk.sheet_nodes(inp.sheet)}
    tm = bodies.trunk_map(inp, reg, table)
    sj = bodies.sjc_in_mesh(table, inp, tm)
    pelvis = bodies.build_body(inp, raster, tm, "pelvis", names == "arms", sh, ax["level_mm"], sj["lateral_mm"], voxel)
    return {"hip_target": reg.hip_target, "target_lateral_y_mm": float(reg.shear.dy[-1] + reg.centroids["hjc"][1]), "thigh_volume_l": thigh.seg.volume(0.0) / 1e6,
            "pelvis_volume_l": pelvis.seg.volume(0.0) / 1e6, "thigh_origin_y_mm": float(thigh.origin_xyz[1]), "pelvis_origin_y_mm": float(pelvis.origin_xyz[1])}
