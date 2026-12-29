"""
Thread viewer brief 1, T16: the data views (the file page of a file declaring segment-characterization/1, cad-sidecar/1 or run-summary/1
shows a view built from the schema and the file; every other JSON keeps the generic tree; `?view=tree` or `?at=<pointer>` shows the tree).

Gate G-C6: on the characterization file, the sidecar and every run summary, every number shown links to a pointer, and that pointer resolves
to the number shown. An automated walk over each rendered page checks it: every text node in the view that carries a digit sits inside an
element with `data-ptr` (a chart's axis ticks aside, which are the scale, and a key's name, marked `.dk`, which is a name, not a value), and every such element's text is its pointer's value as
Python reads it (a number to the 6 significant digits shown, a string exactly, null as a dash).

Run from the repo root:
    python -m pytest tests/test_ui_data.py
"""
import json
import math
from urllib.parse import quote

from rmhelp import REPO
from test_ui_graph import JS, app_for, app_page
from test_ui_library import tracked

CHAR = "data/characterization/upper_arm.json"
SIDECAR = "cad/sidecars/part.arm.upper_member.json"
SCHEMAS = {"segment-characterization/1", "cad-sidecar/1", "run-summary/1"}


def runs():
    return sorted(f for f in tracked() if f.startswith("sim/runs/") and f.endswith("/summary.json"))


def resolve(doc, ptr):
    cur = doc
    for t in ptr.split("/")[1:]:
        t = t.replace("~1", "/").replace("~0", "~")
        cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur


def agrees(value, kind, shown):
    if value is None:
        return kind == "null" and shown == "–"
    if isinstance(value, bool):
        return kind == "bool" and shown == ("true" if value else "false")
    if isinstance(value, (int, float)):
        if kind != "num":
            return False
        s = float(shown.replace("−", "-"))
        return math.isclose(s, value, rel_tol=5e-6, abs_tol=1e-300) or (value != 0 and abs(value) < 5e-13 and s == 0)
    return kind == "str" and shown == value


WALK = r"""
const walk = (root) => {
  const loose = [], ptrs = [];
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) {
    const n = w.currentNode;
    if (!/[0-9]/.test(n.nodeValue)) continue;
    const el = n.parentElement;
    if (el.closest("[data-ptr]") || el.closest(".tick") || el.closest(".dk") || el.closest("button.copy")) continue;
    loose.push(n.nodeValue.trim().slice(0, 80));
  }
  const text = (el) => { let s = ""; const t = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); while (t.nextNode()) if (!t.currentNode.parentElement.closest("button.copy")) s += t.currentNode.nodeValue; return s; };
  for (const el of root.querySelectorAll("[data-ptr]")) if (!el.querySelector("[data-ptr]")) ptrs.push([el.dataset.ptr, el.dataset.kind, text(el)]);
  return { loose, ptrs, href: Array.from(root.querySelectorAll("a[data-ptr]")).every((a) => a.getAttribute("href").includes("?at=" + encodeURIComponent(a.dataset.ptr))) };
};
extra.pages = {};
for (const p of D.paths) {
  await go("#/files/" + encodeURIComponent(p), 400);
  const v = $(".dataview");
  extra.pages[p] = v ? Object.assign({ view: v.dataset.schema, sections: $$(".dataview h2").map((e) => e.textContent), lines: $$(".dataview .chart polyline").length,
    gov: $$(".dataview tr.gov").length, cls: $$(".dataview .pclass").map((e) => e.className) }, walk(v)) : { view: null };
}
await go("#/files/" + encodeURIComponent(D.paths[0]) + "?view=tree", 300);
extra.tree = !!$(".jtree") && !$(".dataview");
await go("#/files/" + encodeURIComponent(D.paths[0]) + "?at=" + encodeURIComponent("/volume/inner_volume_l"), 300);
extra.at = $(".jtree li.hl") ? $(".jtree li.hl").textContent : null;
await go("#/files/" + encodeURIComponent("sim/runs/DIGEST.md"), 300);
extra.digest = $$(".md table").length;
"""


def test_g_c6_every_number_shown_links_to_its_pointer(tmp_path):
    app = app_for(REPO)
    paths = [CHAR, SIDECAR] + runs()
    targets = ["/api/ui/index", "/api/thread/status", "/api/ui/commits?n=10", "/api/ui/file?path=" + quote("sim/runs/DIGEST.md", safe=""), "/api/ui/history?path=" + quote("sim/runs/DIGEST.md", safe="")]
    for p in paths:
        targets += ["/api/ui/file?path=" + quote(p, safe=""), "/api/ui/history?path=" + quote(p, safe="")]
    targets += ["/api/library/schema?id=" + quote(s, safe="") for s in sorted(SCHEMAS)]
    targets += ["/api/ui/file?path=" + quote(f"docs/schemas/{s.replace('/', '-')}.schema.json", safe="") for s in sorted(SCHEMAS)]
    r = app_page(tmp_path, app, targets, JS + WALK, data={"paths": paths}, start="#/files/" + quote("sim/runs/DIGEST.md", safe=""))
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    total = 0
    for p in paths:
        page = r["pages"][p]
        doc = json.loads((REPO / p).read_text(encoding="utf-8"))
        assert page["view"] == doc["schema"], p
        assert page["loose"] == [], (p, page["loose"][:10])
        assert page["href"], p
        bad = [(ptr, kind, shown) for ptr, kind, shown in page["ptrs"] if not agrees(resolve(doc, ptr), kind, shown)]
        assert bad == [], (p, bad[:5])
        nums = sum(k == "num" for _, k, _ in page["ptrs"])
        assert nums > 10, (p, nums)
        total += nums
    char = r["pages"][CHAR]
    for s in ("Anchors", "Interface frames", "Governing loads", "Fall cases", "Range of motion", "Volume", "Static sweep", "Swing loads"):
        assert any(h.startswith(s) for h in char["sections"]), (s, char["sections"])
    doc = json.loads((REPO / CHAR).read_text(encoding="utf-8"))
    assert char["lines"] == len(doc["load_cases"]["static"])  # one line per static row
    families = [f for f in doc["load_cases"]["fall"] if "direction_family" in f] + [w for f in doc["load_cases"]["fall"] for w in f.get("wrenches", {}).values() if "direction_family" in w]
    assert char["gov"] == sum(sum(row["governs"] for row in f["direction_family"]["rows"]) for f in families) >= 1
    side = r["pages"][SIDECAR]
    sd = json.loads((REPO / SIDECAR).read_text(encoding="utf-8"))
    assert sorted(c.split()[-1] for c in side["cls"]) == sorted("c-" + x["class"] for x in sd["parameters"])
    assert r["tree"] and r["at"] and "1.1246" in r["at"] and r["digest"] >= 1      # memo 172b; 0.8346 at k 1.051120 (memo 113b); 0.8346 before the k 1.054395 ledger (memo 96c); 0.8351 at k 1.052736 (memo 106); 0.8346 at k 1.051120 (memo 113b)
    print(f"G-C6: {len(paths)} files, {total} numbers, every one at its pointer")
