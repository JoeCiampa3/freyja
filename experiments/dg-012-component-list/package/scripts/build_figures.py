"""dg-012, helper build: figures/build_body_state.svg and .png, figures/build_margins.svg and .png. The SVG is written by hand (matplotlib is not
installed) and the PNG is that same SVG drawn by headless Chrome; without Chrome only the SVGs are written, and the script says so.
Run from the repo root: python experiments/dg-012-component-list/package/scripts/build_figures.py"""
import glob
import json
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

import build_common as b

FONT = "'DejaVu Sans', Arial, sans-serif"
GREY, INK = "#d4d4d4", "#1a1a1a"
STRONG_BLUE, STRONG_ORANGE = "#0072b2", "#d55e00"
# plain names for the margin picture; an option not named here falls back to its motor name
PLAIN = {
    "elbow.ri30-screw": "RI30 motor, ball screw", "elbow.k044050-screw": "Parker K044050, ball screw", "elbow.eci30-gp32s": "maxon EC-i 30, geared ball screw",
    "neck.ak45-36": "AK45-36, 2:1 cable", "neck.ake60": "AKE60-8, 2:1 cable", "neck.ak60-6": "AK60-6, 2:1 cable",
    "pitch.ak10v3-bowden": "AK10-9, cable from the chest", "pitch.ake90-bowden": "AKE90-8, cable from the chest", "pitch.ak80-8-bowden": "AK80-8, cable from the chest",
    "pitch.ake80-direct": "AKE80-8, on the joint", "pitch.ak10v3-direct": "AK10-9, on the joint", "pitch.ake90-direct": "AKE90-8, on the joint",
    "roll.ake90-bowden": "AKE90-8, cable from the chest", "roll.ak60-39-bowden": "AK60-39, cable from the chest", "roll.akh70-16-bowden": "AKH70-16, cable from the chest",
    "roll.k044100-screw": "Parker K044100, ball screw", "roll.ri60-screw": "RI60 motor, ball screw", "roll.ro60-screw": "RO60 motor, ball screw",
    "yaw.ri30-gp32": "RI30 motor, 51:1 gearhead", "yaw.k032100-gp32": "Parker K032100, 51:1 gearhead", "yaw.ak45-36": "AK45-36, on the arm axis",
    "ankle.ro60x3": "three RO60 kits, ball screw", "ankle.ro60x4": "four RO60 kits, ball screw",
    "hip1.ake90-cable": "one AKE90-8, 3.35:1 cable", "hip1.2xake90-cable": "two AKE90-8, 2.9:1 cable",
    "hip2.ake90-cable": "AKE90-8, 4.2:1 cable", "hip2.ake90-cable-turn15": "AKE90-8, 5:1 cable, axes turned 15\u00b0",
    "hiprot.ake90-cable3": "AKE90-8, 3:1 cable", "hiprot.ake90-ple080": "AKE90-8, 4:1 gearbox", "hiprot.ak10v3-cable6": "AK10-9, 6:1 cable",
    "knee.ri85-screw4": "RI85 motor, 4 mm ball screw", "knee.ri85-screw5": "RI85 motor, 5 mm ball screw", "knee.ake90-rod": "AKE90-8, rod linkage",
    "spine-fe.ro100-csg32": "RO100 motor, 100:1 strain wave gear", "spine-fe.ake90-cable5": "one AKE90-8, 5.2:1 cable", "spine-fe.2xake90-cable2.6": "two AKE90-8, 2.6:1 cable",
    "spine-lat.ro100-csg25": "RO100 motor, 100:1 strain wave gear", "spine-lat.ak80-64-cable4": "AK80-64, 4.2:1 cable", "spine-lat.ake90-cable5": "AKE90-8, 5:1 cable",
    "spine-twist.ak60-39-cable2.8": "AK60-39, 2.8:1 cable", "spine-twist.ak80-64-cable2": "AK80-64, 2:1 cable", "spine-twist.ake90-cable1.25": "AKE90-8, 1.25:1 cable",
}
JOINT = [("Neck (each of 3 axes)", ["arm-neck"]), ("Shoulder, arm forward and back", ["arm-shoulder-pitch-chest-bowden", "arm-shoulder-pitch-direct"]),
         ("Shoulder, arm out to the side", ["arm-shoulder-roll-chest-bowden", "arm-shoulder-roll-screw"]), ("Upper arm twist", ["arm-shoulder-yaw"]), ("Elbow", ["arm-elbow-screw"]),
         ("Spine, bend forward and back", ["trunk-spine-fe"]), ("Spine, bend to the side", ["trunk-spine-lat"]), ("Spine twist", ["trunk-spine-twist"]),
         ("Hip, axis 1 (motor in the pelvis)", ["leg-hip-axis1"]), ("Hip, axis 2 (motor in the thigh)", ["leg-hip-axis2"]), ("Hip rotation", ["leg-hip-rotation"]),
         ("Knee", ["leg-knee"]), ("Ankle", ["leg-ankle"])]


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.x = w, h, []

    def rect(self, x, y, w, h, fill, r=0, stroke="none", sw=0):
        self.x.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=2, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.x.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}" stroke-width="{sw:g}"{d}/>')

    def text(self, x, y, s, size=24, weight="normal", anchor="start", fill=INK):
        self.x.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{escape(s)}</text>')

    def write(self, stem):
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" font-family="{FONT}">\n'
             f'<rect width="{self.w}" height="{self.h}" fill="white"/>\n' + "\n".join(self.x) + "\n</svg>\n")
        out = b.PKG / "figures"
        out.mkdir(exist_ok=True)
        (out / f"{stem}.svg").write_text(s)
        chrome = next((c for c in map(shutil.which, ("google-chrome", "chromium", "chrome")) if c), None) or next(iter(sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))), None)
        if not chrome:
            print(f"figures/{stem}.svg written; no Chrome found, so the PNG was NOT redrawn")
            return
        with tempfile.TemporaryDirectory() as t:
            page = Path(t) / "p.html"
            page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>body{{margin:0}}svg{{display:block}}</style>{s}')
            subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-component-update", "--disable-background-networking", "--hide-scrollbars", f"--window-size={self.w},{self.h}", f"--user-data-dir={t}/u",
                            f"--screenshot={out / (stem + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=120)
        print(f"figures/{stem}.svg and .png")


def set_aside(r):
    """Room kept for a later version (obtain n/a, no size) or the parked ball-and-socket idea: listed, but no reason to colour a segment."""
    return r["status"] == "unknown" and (r["obtain"] == "n/a" or r["id"] == "thorax.shoulder-ball-socket")


def body():
    """Each segment is a gauge filled from the bottom up: parts with a sourced size, with an estimated size, with no size."""
    rows = b.load_rows()
    aside = {seg: sum(set_aside(r) for r in rows if r["segment"] == seg) for seg, _ in b.ORDER}
    st, parts = {}, {}
    for seg, _ in b.ORDER:
        if seg == b.SHOULDER: continue
        mine = [r for r in rows if r["segment"] == seg and not set_aside(r)]
        st[seg] = b.stats(mine)
        none = sum(not b.has_size(r) for r in mine)
        parts[seg] = (st[seg]["sourced"], len(mine) - st[seg]["sourced"] - none, none)
    v = Svg(1600, 1580)
    cx = 805  # the body's middle
    clips = 0

    def shape(seg, *boxes):
        """boxes: (x, y, w, h, r), drawn as one outline and filled as one gauge. The outline lies outside the fill, so a thin layer stays visible."""
        nonlocal clips
        clips += 1
        for x, y, w, h, r in boxes: v.rect(x, y, w, h, INK, r, INK, 5)
        v.x.append(f'<clipPath id="seg{clips}">' + "".join(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}"/>' for x, y, w, h, r in boxes) + "</clipPath>")
        x0, x1 = min(q[0] for q in boxes), max(q[0] + q[2] for q in boxes)
        top, bottom = min(q[1] for q in boxes), max(q[1] + q[3] for q in boxes)
        v.x.append(f'<g clip-path="url(#seg{clips})">')
        full, foot = bottom - top, bottom
        for n, color in zip(parts[seg], (STRONG_BLUE, GREY, STRONG_ORANGE)):
            h = full * n / sum(parts[seg])
            foot -= h
            if n: v.x.append(f'<rect x="{x0:g}" y="{foot:.2f}" width="{x1 - x0:g}" height="{h:.2f}" fill="{color}"/>')
        v.x.append("</g>")

    def label(seg, x, y):
        s, (src, est, none) = st[seg], parts[seg]
        v.text(x, y + 9, b.NAME[seg] + (" (one side)" if seg in b.BILATERAL else ""), 27, "bold")
        out = [f"{s['rows']} parts: {src} with a source,", f"{est} estimated, {none} with no size", f"{s['common_l']:.2f} l, {s['common_kg']:.2f} kg needed whatever is chosen"]
        if aside[seg]: out.append(f"{aside[seg]} set aside")
        for i, t in enumerate(out, 1): v.text(x, y + 9 + 30 * i, t, 21)

    shape("seg.head_neck", (cx - 70, 25, 140, 150, 65), (cx - 40, 150, 80, 57, 0))
    for sgn in (-1, 1):
        for seg, off, y, w, h, r in (("seg.upper_arm", 262, 250, 74, 210, 34), ("seg.forearm", 262, 484, 62, 170, 28), ("seg.hand", 262, 678, 58, 95, 26),
                                     ("seg.thigh", 98, 716, 150, 286, 45), ("seg.shank", 98, 1012, 108, 286, 40), ("seg.foot", 108, 1308, 140, 62, 24)):
            shape(seg, (cx + sgn * off - w / 2, y, w, h, r))
    # the trunk's leader lines pass above the arm and through the gaps at the elbow and the wrist
    for seg, y, h, w, r, ly in (("seg.thorax", 212, 203, 410, 45, 234), ("seg.abdomen", 425, 122, 396, 25, 472), ("seg.pelvis", 557, 149, 410, 40, 666)):
        shape(seg, (cx - w / 2, y, w, h, r))
        v.line(30 + 27 * 0.8 * len(b.NAME[seg]), ly, cx - w / 2 - (0 if ly - y > r else -8) - 5, ly, "#777777", 2)
        label(seg, 30, ly)
    lx = 1138
    for seg, y, edge in (("seg.head_neck", 95, 70), ("seg.upper_arm", 330, 299), ("seg.forearm", 545, 293), ("seg.hand", 722, 291),
                         ("seg.thigh", 890, 173), ("seg.shank", 1110, 152), ("seg.foot", 1330, 178)):
        v.line(cx + edge + 6, y, lx - 10, y, "#777777", 2)
        label(seg, lx, y)
    y = 890
    v.text(30, y, "What the colours mean", 25, "bold")
    y += 24
    for color, name, rule in ((STRONG_BLUE, "Blue", ["parts with a size from a real source"]), (GREY, "Grey", ["parts with an estimated size"]),
                              (STRONG_ORANGE, "Orange", ["parts with no size yet"]), (None, "Set aside", ["room kept for a later version and", "the parked ball-and-socket shoulder:", "not counted in the parts or colours"])):
        if color: v.rect(30, y, 44, 34, color, 6, INK, 2)
        v.text(88, y + 26, name, 25, "bold")
        for i, t in enumerate(rule): v.text(88, y + 56 + 28 * i, t, 21)
        y += 62 + 28 * len(rule)
    sc = json.loads((b.PKG / "data/derived/score.json").read_text())
    v.text(30, 1474, f"Drives: {sc['options_pass_load']} of {len(sc['options'])} options carry their load at 48 V; {sc['options_pass_load_and_fit_checked']} of those have been checked for room and fit.", 24, "bold")
    v.text(30, 1520, "Parts: every row of the list but those set aside, all drive options included. Litres and kilograms: only the parts needed whatever is chosen;", 21)
    v.text(30, 1551, "motors, gears and boards, the battery and the computer come on top. The chest includes the shoulder parts and the room they sweep in a fall.", 21)
    v.write("build_body_state")


def margins():
    opts = b.load_options()
    known = {s for _, fs in JOINT for s in fs}
    groups = JOINT + sorted((d["joint"], [f[:-5]]) for f, d, _ in {f: (f, d, o) for f, d, o in opts}.values() if f[:-5] not in known)
    rh, gh, x0, scale, top = 34, 50, 560, 330, 160
    volts = json.loads((b.PKG / "data/derived/voltage_sensitivity.json").read_text())
    low = lambda x, y: v.x.append(f'<path d="M{x} {y} l9 16 h-18 z" fill="{INK}"/>')      # small triangle: over 1 at 43.2 V
    n = len(opts)
    v = Svg(1600, top + n * rh + len(groups) * gh + 60)
    xl = x0 + scale
    y = 20
    v.x.append(f'<defs><pattern id="nofit" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="white"/><rect width="5" height="12" fill="{STRONG_BLUE}"/></pattern>'
               f'<pattern id="nofitover" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="white"/><rect width="5" height="12" fill="{STRONG_ORANGE}"/></pattern></defs>')
    for x, y, c, line, t in ((30, 20, STRONG_BLUE, STRONG_BLUE, "strong enough"), (270, 20, STRONG_ORANGE, STRONG_ORANGE, "over the limit"),
                             (510, 20, "url(#nofit)", STRONG_BLUE, "striped: does not fit (blue: strong enough, orange: over the limit)")):
        v.rect(x, y, 30, 24, c, 4, line, 2)
        v.text(x + 40, y + 20, t, 22)
    v.text(30, 84, "Bar: the worst demand as a share of what the drive can give.", 22)
    v.text(xl, 146, "limit, 1.0", 22, "bold", "middle")
    low(45, 98)
    v.text(70, 114, "over 1 at a 43 V bus (torque at speed; the bars are drawn at 48 V)", 22)
    y = top
    for name, files in groups:
        v.text(30, y + 34, name, 25, "bold")
        y += gh
        for f, d, o in opts:
            if f[:-5] not in files: continue
            u, k = b.worst_margin(o)
            color = STRONG_BLUE if o["passes"] else STRONG_ORANGE
            nofit = o["fit_state"] == "does-not-fit"
            w = min(u, 1.72) * scale
            v.text(x0 - 14, y + 24, PLAIN.get(o["id"], o["motor"]["name"]), 21, anchor="end")
            v.rect(x0, y + 4, w, rh - 9, ("url(#nofit)" if o["passes"] else "url(#nofitover)") if nofit else color, 0, color, 2 if nofit else 0)
            what = b.MARGIN_WORDS.get(k, k).replace(" over the whole required set", "")
            label = f"{u:.3f} {what}" if 0.995 <= u < 1.005 else f"{u:.2f} {what}"
            if u > 1.72:
                v.x.append(f'<path d="M{x0 + w - 34} {y + rh} l14 {-rh} h9 l-14 {rh} z" fill="white"/>')
                label = "past top speed" if u > 100 else label
            v.text(x0 + 1.72 * scale + 24, y + 24, label, 20)
            if volts[o["id"]]["u_43p2v"] > 1: low(x0 + 1.72 * scale + 8, y + 8)
            v.text(1590, y + 24, {"fits-checked": "fits, checked", "not-placed": "not placed", "does-not-fit": "does not fit"}[o["fit_state"]], 20, anchor="end")
            y += rh
    v.text(1590, 146, "room", 22, "bold", "end")
    v.line(xl, 154, xl, y + 6, INK, 3, "9 6")
    v.text(30, y + 38, "The bar is about load only. Room: \"not placed\" means nobody has checked whether it fits.", 21)
    v.write("build_margins")


if __name__ == "__main__":
    body()
    margins()
