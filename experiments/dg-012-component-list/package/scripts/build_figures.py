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
BLUE, GREY, ORANGE, INK = "#8cc4ea", "#d4d4d4", "#f2a65a", "#1a1a1a"
STRONG_BLUE, STRONG_ORANGE = "#0072b2", "#d55e00"
FILL = {"known": BLUE, "estimated": GREY, "blocked": ORANGE}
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


def state(s):
    if s["unknown"] or s["share"] < 0.6: return "blocked"
    return "known" if s["share"] >= 0.9 else "estimated"


def body():
    rows = b.load_rows()
    aside = {seg: sum(set_aside(r) for r in rows if r["segment"] == seg) for seg, _ in b.ORDER}
    st = {seg: b.stats([r for r in rows if r["segment"] == seg and not set_aside(r)]) for seg, _ in b.ORDER if seg != b.SHOULDER}
    v = Svg(1600, 1530)
    cx = 690  # the body's middle

    def shape(seg, x, y, w, h, r):
        v.rect(x, y, w, h, FILL[state(st[seg])], r, INK, 2.5)

    def lines(seg):
        s = st[seg]
        out = [f"{s['rows']} parts, {100 * s['share']:.0f} % sized with a source", f"{s['common_l']:.2f} l, {s['common_kg']:.2f} kg listed"]
        if s["unknown"]: out.append(f"{s['unknown']} with no size yet")
        if aside[seg]: out.append(f"{aside[seg]} set aside")
        return out

    shape("seg.head_neck", cx - 40, 150, 80, 65, 8)
    shape("seg.head_neck", cx - 70, 25, 140, 150, 65)
    v.rect(cx - 37, 160, 74, 20, FILL[state(st["seg.head_neck"])])
    for sgn in (-1, 1):
        def limb(seg, off, y, w, h, r):
            shape(seg, cx + sgn * off - w / 2, y, w, h, r)
        limb("seg.upper_arm", 262, 225, 74, 230, 34)
        limb("seg.forearm", 262, 462, 62, 205, 28)
        limb("seg.hand", 262, 674, 58, 95, 26)
        limb("seg.thigh", 98, 712, 150, 290, 45)
        limb("seg.shank", 98, 1009, 108, 290, 40)
        limb("seg.foot", 108, 1306, 140, 62, 24)
    trunk = [("seg.thorax", 210, 205, 410, 45), ("seg.abdomen", 422, 125, 396, 25), ("seg.pelvis", 554, 150, 410, 40)]
    for seg, y, h, w, r in trunk:
        shape(seg, cx - w / 2, y, w, h, r)
        L = lines(seg)
        n = len(L) + 1
        y0 = y + h / 2 - (n - 1) * 14 + 8
        v.text(cx, y0, b.NAME[seg], 27, "bold", "middle")
        for i, t in enumerate(L, 1): v.text(cx, y0 + 29 * i, t, 21, anchor="middle")
    lx = 1080
    for seg, y, edge in (("seg.head_neck", 95, cx + 70), ("seg.upper_arm", 320, cx + 299), ("seg.forearm", 545, cx + 293), ("seg.hand", 712, cx + 291),
                         ("seg.thigh", 880, cx + 173), ("seg.shank", 1110, cx + 152), ("seg.foot", 1322, cx + 178)):
        v.line(edge + 4, y, lx - 14, y, "#777777", 2)
        v.text(lx, y + 4, b.NAME[seg] + (" (one side)" if seg in b.BILATERAL else ""), 27, "bold")
        for i, t in enumerate(lines(seg), 1): v.text(lx, y + 4 + 31 * i, t, 24)
    y = 830
    for key, name, rule in (("known", "Known", ["at least 90 % of the parts have", "a size with a source"]), ("estimated", "Estimated", ["60 to 90 % have one"]),
                            ("blocked", "Blocked", ["under 60 %, or at least one part", "that something keeps from", "being sized"]), (None, "Set aside", ["room kept for a later version", "and the parked ball-and-socket", "shoulder: not counted in the", "parts, share or colour"])):
        if key: v.rect(30, y, 44, 34, FILL[key], 6, INK, 2)
        v.text(88, y + 26, name, 25, "bold")
        for i, t in enumerate(rule): v.text(88, y + 56 + 27 * i, t, 20)
        y += 70 + 27 * len(rule) + 12
    v.text(30, 1468, "Parts: every row of the list but those set aside, all drive options included. Litres and kilograms: only the parts needed whatever is chosen;", 21)
    v.text(30, 1499, "motors, gears and boards, the battery and the computer come on top. The chest includes the shoulder parts and the room they sweep in a fall.", 21)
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
