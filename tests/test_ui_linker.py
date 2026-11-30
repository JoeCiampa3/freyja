"""
Thread viewer brief 1, T4, gate G-A7: the id linker. It uses tools/roadmap/refs.token_re's token rule; ids inside longer tokens are not
linked and a sentence-ending full stop does not extend an id; ids in fenced code are not linked and ids in inline code are; an id that
names nothing is shown plain with a dotted underline and a "not found" peek. On the real repo, FreyjaLogic.findIds over every Markdown
file under docs/, decisions/ and roadmap/ finds exactly the occurrences that token_re finds over the same text.

Run from the repo root:
    python -m pytest tests/test_ui_linker.py
"""
import subprocess

import pytest
from test_ui_harness import BROWSER, REPO, run_page, utf16

from roadmap.refs import token_re
from ui import ids

pytestmark = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the linker tests need one")

CASES = [  # (text, the ids linked, in order)
    ("see rm.v1-thread-viewer.", ["rm.v1-thread-viewer"]),
    ("rm.v1-thread-viewer-api and rm.v1-thread-viewer", ["rm.v1-thread-viewer-api", "rm.v1-thread-viewer"]),
    ("xrm.a, a.rm.b, _rm.c, -rm.d, rm.e_f", []),
    ("(adr-0045) adr-00451 adr-004", ["adr-0045"]),
    ("seg.upper_arm. Then jnt.elbow, part.arm.upper_member!", ["seg.upper_arm", "jnt.elbow", "part.arm.upper_member"]),
    ("thread/records/seg.upper_arm.yaml and seg.upper_arm.yaml", []),
    ("thread/stamps/work.upper-arm-cad/20261027-2231.json", ["work.upper-arm-cad"]),
    ("check.mjcf.mass_closure.target, check.mjcf.mirror.", ["check.mjcf.mass_closure.target", "check.mjcf.mirror"]),
    ("memo76 memo1b memo76s memos memo 76 (memo7).", ["memo76", "memo1b", "memo76s", "memo7"]),
    ("lc.fall-hand-arm-backward vs lc.fall-hand-arm", ["lc.fall-hand-arm-backward", "lc.fall-hand-arm"]),
    ("run.20261028-1653-hold_pose and gait.20261028-1654-walk_treadmill", ["run.20261028-1653-hold_pose", "gait.20261028-1654-walk_treadmill"]),
    ("Seg.x RM.y ADR-0001", []),
    ("seg.upper_arm#/purpose and snapshot#/x", ["seg.upper_arm"]),
    ("req.ankle.df_min.", ["req.ankle.df_min"]),
]


def python_occurrences(text, known):
    """Every (start, end, id) token_re finds, for every known id and every id-shaped token in the text, in UTF-16 offsets."""
    cands = set(known) | {m["id"] for m in ids.find(text)}
    occ = set()
    for c in cands:
        if c not in text:
            continue
        for m in token_re(c).finditer(text):
            occ.add((utf16(text, m.start()), utf16(text, m.end()), c))
    return sorted(occ)


def markdown_files():
    out = subprocess.run(["git", "ls-files", "docs", "decisions", "roadmap"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    return [p for p in out if p.endswith(".md")]


def test_the_table_of_cases_and_the_dom_rules(tmp_path):
    known = {"rm.v1-thread-viewer": "node", "rm.v1-thread-viewer-api": "node", "adr-0045": "decision", "seg.upper_arm": "record", "memo76": "memo"}
    data = {"cases": CASES, "known": known,
            "python": [[t, [o[2] for o in python_occurrences(t, known)]] for t, _ in CASES]}
    script = r"""
for (const [text, want] of D.cases) check("findIds " + JSON.stringify(text), eq(L.findIds(text).map((f) => f.id), want), L.findIds(text).map((f) => f.id));
// the table agrees with Python's token_re, ordered by position
for (const [text, py] of D.python) check("token_re " + JSON.stringify(text), eq(L.findIds(text).map((f) => f.id), py), [L.findIds(text).map((f) => f.id), py]);
const U = window.FreyjaUI;
U.setKnown({ ids: D.known, paths: new Set(["CONVENTIONS.md", "docs/memos/m.md"]), dirs: new Set(["docs", "docs/memos"]) });
const r = U.mdEl("See rm.v1-thread-viewer and `adr-0045` in CONVENTIONS.md, docs/memos/ and seg.upper_arm#/purpose.\n\n```\nrm.v1-thread-viewer in a fence\n```\n\nAnd rm.no-such-node.\n", "x.md");
const refs = Array.from(r.el.querySelectorAll(".ref"));
const ids = refs.map((e) => e.getAttribute("data-peek"));
check("prose and inline code are linked; fenced code is not", eq(ids, ["rm.v1-thread-viewer", "adr-0045", "CONVENTIONS.md", "docs/memos", "seg.upper_arm#/purpose", "rm.no-such-node"]), ids);
check("the fence keeps its text", r.el.querySelector("pre").textContent.includes("rm.v1-thread-viewer in a fence") && r.el.querySelector("pre .ref") === null);
check("inline code: the link sits inside the code element", r.el.querySelector("code .ref") !== null && r.el.querySelector("code .ref").textContent === "adr-0045");
const miss = refs[refs.length - 1];
check("an id that names nothing is plain (not a link), marked missing (dotted: tests/test_ui_static.py), and peeks", miss.tagName === "SPAN" && miss.classList.contains("missing") && miss.hasAttribute("data-peek") && !miss.hasAttribute("href"));
check("a node links to the roadmap page", refs[0].getAttribute("href") === "/roadmap/#/node/rm.v1-thread-viewer");
check("an address links to its page", refs[4].getAttribute("href") === "#/address/seg.upper_arm%23%2Fpurpose");
check("every link has a copy button with its text", refs.every((e) => e.parentNode.querySelector(".copy").getAttribute("data-copy") === e.getAttribute("data-peek")));
"""
    out = run_page(tmp_path, data, script, with_app=True)
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 2 * len(CASES) + 7


def test_on_the_real_repo_the_linker_finds_what_token_re_finds(tmp_path):
    files = markdown_files()
    assert len(files) > 300
    known = {}
    for p in (REPO / "roadmap" / "nodes").glob("*.md"):
        known[p.stem] = "node"
    for p in (REPO / "thread" / "records").glob("*.yaml"):
        known[p.stem] = "record"
    for p in (REPO / "decisions").glob("[0-9][0-9][0-9][0-9]-*.md"):
        known["adr-" + p.name[:4]] = "decision"
    for p in (REPO / "docs" / "memos").glob("memo*.md"):
        known[ids.memo_id(p.name)] = "memo"
    texts, want = [], []
    for p in files:
        t = (REPO / p).read_text(encoding="utf-8")
        texts.append(t)
        want.append([[s, e, i] for s, e, i in python_occurrences(t, known)])
    total = sum(len(w) for w in want)
    script = r"""
let diff = 0; const shown = [];
D.texts.forEach((t, k) => {
  const got = L.findIds(t).map((f) => [f.start, f.end, f.id]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const w = D.want[k].slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (JSON.stringify(got) !== JSON.stringify(w)) { diff++; if (shown.length < 5) shown.push([D.names[k], got.length, w.length]); }
});
check("every file agrees", diff === 0, shown);
extra.found = D.texts.reduce((n, t) => n + L.findIds(t).length, 0);
"""
    out = run_page(tmp_path, {"texts": texts, "want": want, "names": files}, script)
    assert out["fails"] == [], out["fails"]
    assert out["found"] == total and total > 1000
    print(f"G-A7: {len(files)} Markdown files, {total} id occurrences, 0 differences")
