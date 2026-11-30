"""`fy characterize <segment> [--dry-run]`: a segment's characterization (tools/characterization; the upper-arm brief, T11). Writes
data/characterization/<segment>.json (segment-characterization/1, through writer.characterize) only when it validates, and prints a summary (no arrays);
--dry-run prints the summary and writes nothing. The file is the output of the segment's characterization work item, whose `consumes` must equal the
addresses this run resolved; the summary says whether it does."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import writer
from .reader import CharacterizationError, Reader


def summary(g: dict) -> list:
    p, r = g["part"], g["report"]
    out = [f"{g['segment']}: geometry (right-side CAD frame, mm, deg)"]
    for led, v in r["provenance"].items():
        out.append(f"  ledger {led}: {v['mesh_file']}, inputs {v['inputs_sha256_12']}")
    fc = r["frame_checks"]
    out.append(f"  frame: axes orthonormal to {fc['orthonormal_error']:.1e}, det {fc['determinant']:+.0f}, shared {fc['axes_shared']}; "
               f"distal origin {fc['distal_distance_mm']:.4f} mm along {fc['distal_direction']} (sheet {fc['sheet_length_mm']:.4f})")
    for n, a in p["anchors"].items():
        b = a["position"]["bar"]
        out.append(f"  anchor {n}: {a['position']['mm']}, bar {b['value_mm']}{' mm' if b['value_mm'] != 'unstated' else ''}"
                   f"{' ' + b['direction'] if 'direction' in b else ''}")
    t = p["axis_tilt_bound"]
    out.append(f"  axis tilt bound {t['value_deg']:.4f} deg ({t['from']}; {t['plane']})")
    for n, i in p["interfaces"].items():
        rows = "; ".join(f"s {x['station_mm']} (offset {x['offset_from_joint_mm']:+.4f}): "
                         f"{sum(v['label'] == 'skin' for v in x['rays'].values())} skin, {sum(v['label'] == 'cut_plane' for v in x['rays'].values())} cut_plane"
                         for x in i["sections"])
        out.append(f"  interface {n}: station {i['joint_station_mm']}; rows {rows}")
    d = r["distal_room"]
    out.append(f"  distal room: row s {d['station_mm']} (offset {d['offset_from_joint_mm']:+.4f}); min r_ {min(d['r_mm'].values())}, min hw_ {min(d['hw_mm'].values())}; "
               f"r ant-post {d['r_ant_minus_post_mm']}, med-lat {d['r_med_minus_lat_mm']}; hw ant-post {d['hw_ant_minus_post_mm']}, med-lat {d['hw_med_minus_lat_mm']}")
    rom = p["rom"]
    out.append(f"  ROM {rom['joint']}: anatomical {rom['anatomical']['min_deg']} to {rom['anatomical']['max_deg']}, mechanism {rom['mechanism']['min_deg']} to "
               f"{rom['mechanism']['max_deg']}, loaded arc {'source needed' if rom['loaded_arc'].get('source_needed') else rom['loaded_arc']}; {rom['sign']}")
    fc = rom["flexion_clearance"]
    pick = {r["angle_deg"]: r for r in fc["rows"]}
    at = ", ".join(f"{a:g} deg {pick[a]['inner_separation_mm']:+.2f}/{pick[a]['skin_interpenetration_mm']:.2f}" for a in (0.0, 90.0, rom["mechanism"]["max_deg"]) if a in pick)
    first = "none within the travel" if fc["inner_first_contact_deg"] is None else f"{fc['inner_first_contact_deg']:g} deg"
    out.append(f"  flexion clearance (zones {fc['zone_h_mm']:g} mm excluded): inner shells first contact {first}; inner separation/skin mm at {at}; {len(fc['rows'])} rows")
    v = p["volume"]
    out.append(f"  volume: {v['inner_volume_l']} l inside the {v['shell_mm']:g} mm shell; {len(v['stations'])} station rows")
    return out


def load_summary(doc: dict, report: dict) -> list:
    """The loads part of the summary: the governing wrench per interface (|F| and |M|, with the tie notes the file carries), the fall cases with their
    flags, and the lateral case's direction family. No arrays."""
    out = []
    lc = doc["load_cases"]
    out.append(f"  loads: {len(lc['static'])} static rows, {len(lc['inertial'])} swing rows, {len(lc['fall'])} fall cases; "
               f"hinge {report['hinge']['joint']} by {report['hinge']['address']} (clinical factor {report['hinge']['clinical_factor']:+d})")
    for name, itf in doc["interfaces"].items():
        for w in itf["wrenches"]:
            if w["governs"] in ("force_magnitude", "moment_magnitude"):
                v = (sum(x * x for x in w["force_n" if w["governs"] == "force_magnitude" else "moment_nm"]) ** 0.5)
                unit = "N" if w["governs"] == "force_magnitude" else "N m"
                out.append(f"  governing {name} {w['governs']}: {v:.1f} {unit}, {w['case']}" + (f" ({w['note']})" if "note" in w else ""))
    for c in lc["fall"]:
        out.append(f"  fall {c['case']}: {c['energy_j']} J, {c['flag']}{' provisional' if c['provisional'] else ''}, rating {c['rating']['value_n'] / 1000:g} kN; "
                   f"reaches by {', '.join(c['reaches_by'])}")
        fam = c.get("direction_family")
        if fam:
            gov = next(r for r in fam["rows"] if r["governs"])
            out.append(f"    direction family: {len(fam['rows'])} gamma rows, gamma {gov['gamma_deg']:g} governs; worst |M| {fam['worst']['moment_magnitude_nm']:g} N m "
                       f"at gamma {fam['worst']['gamma_deg']:g}")
    return out


def main(args, default_root=None, say=print) -> int:
    ap = argparse.ArgumentParser(prog="fy characterize", description=__doc__)
    ap.add_argument("segment", help="the pre_processor segment name (upper_arm)")
    ap.add_argument("--dry-run", action="store_true", help="print a summary; write nothing")
    ap.add_argument("--root", default=None)
    ns = ap.parse_args(args)
    root = Path(ns.root or default_root or ".")
    try:
        rd = Reader(root)
        made = writer.characterize(rd, ns.segment)
    except CharacterizationError as e:
        say(f"fy characterize: {e}")
        return 1
    doc = made["doc"]
    bad = writer.errors(doc)
    g = {"segment": doc["segment"], "part": doc, "report": made["report"]}
    for line in summary(g) + load_summary(doc, made["report"]):
        say(line)
    work = f"work.{ns.segment.replace('_', '-')}-characterization"
    ok, rec = rd.build.resolve(f"{work}#/consumes")
    agree = "the work item does not exist" if not ok else ("equals the work item's" if sorted(rec) == doc["consumes"] else
                                                          f"DIFFERS from {work}'s ({len(set(doc['consumes']) - set(rec))} more, {len(set(rec) - set(doc['consumes']))} fewer)")
    say(f"  consumes {len(doc['consumes'])} addresses: {agree}; inputs {doc['inputs']}")
    if bad:
        say(f"fy characterize: the file does not validate ({len(bad)} errors), nothing written: " + "; ".join(bad[:3]))
        return 1
    if ns.dry_run:
        return 0
    out = root / writer.output_path(ns.segment)
    data = writer.render(doc)
    if out.is_file() and out.read_bytes() == data:
        say(f"{writer.output_path(ns.segment)} unchanged")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        say(f"wrote {writer.output_path(ns.segment)} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
