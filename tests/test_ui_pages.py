"""
Thread viewer brief 1: the app's pages, booted for real in a headless browser on a git fixture, with every response taken beforehand from the
composed App (tests/test_ui_harness.app_page). T5: the Files section: the tree, directory descriptions, kinds, the hide-generated filter,
Markdown with front matter and contents, JSON and YAML trees opened at a pointer, a CSV cell marked, history and mentions. Agent team brief 2,
T8: the Agents tab on tests/test_ui_agents.py's fixture (two goal branches and audit/1 as remote-tracking refs).

Run from the repo root:
    python -m pytest tests/test_ui_pages.py
"""
from urllib.parse import quote

import pytest
from test_ui_agents import BAD, GOOD, make_agents_repo
from test_ui_harness import BROWSER, app_page
from test_ui_repo import FILES, KIND_FILES, app_for, git, make_repo

pytestmark = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the page tests need one")

EXTRA = {
    "notes/n.md": "---\nid: rm.x\nlinks: [adr-0001]\n---\n# The note\n\nSee notes/a.md and rm.x.\n\n## First\n\ntext\n\n## Second\n\n```\nrm.x in a fence\n```\n\n### Deeper\n",
    "data/t.csv": "# note\nstation,hw\n40.0,1\n30.0,2\n",
    "data/deep.json": '{"a": {"b": [' + ",".join(str(i) for i in range(30)) + '], "c": "notes/a.md"}, "v": 0.1234567890123}',
}


def targets_for(app, root):
    paths = [f["path"] for f in app.handle("GET", "/api/ui/index", {"Host": "127.0.0.1:8765"}).json()["files"]]
    t = ["/api/ui/index", "/api/ui/commits?n=10"]
    for p in paths:
        t += ["/api/ui/file?path=" + quote(p, safe=""), "/api/ui/history?path=" + quote(p, safe="")]
    for s in ("docs/schemas/run-summary-1.schema.json", "docs/schemas/cad-binding-1.schema.json"):
        t.append("/api/ui/file?path=" + quote(s, safe=""))
    t.append("/api/library/schema?id=" + quote("run-summary/1", safe=""))  # T16: data/m.json declares it, so its page asks for the data view's schema
    return t, paths


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    root = make_repo(tmp_path_factory.mktemp("pages") / "r", {**FILES, **KIND_FILES, **EXTRA})
    return root


def test_the_files_section(fx, tmp_path):
    app = app_for(fx)
    targets, paths = targets_for(app, fx)
    gen = sorted(f["path"] for f in app.handle("GET", "/api/ui/index", {"Host": "127.0.0.1:8765"}).json()["files"] if f["kind"] == "generated")
    history_n = len(git(fx, "log", "--follow", "--format=%h", "--", "notes/a.md").stdout.split())
    script = r"""
    await go("#/files");
    check("the files tab is current", $("#nav a[aria-current=page]").dataset.sec === "files");
    check("the root page lists the top directories with their descriptions", $$(".dirlist tr").some((tr) => tr.textContent.includes("notes/") && tr.textContent.includes("hand-written notes")));
    check("the layout problem is shown", document.body.textContent.includes("ghost/: the layout row names no existing path"));
    check("every root file carries its kind", $$(".dirlist .kind").length >= 2 && $$(".dirlist .kind").every((k) => ["generated", "authored", "event", "imported", "unmarked"].includes(k.textContent)));
    check("the kind problems are shown", document.body.textContent.includes("data/code.py: a GENERATED banner on a file the kinds table calls authored") && document.body.textContent.includes("`nothing/**`: no tracked file matches"));
    // AF4: the four kinds and unmarked, with the kinds table's Made by
    await go("#/files/" + encodeURIComponent("data/raw.csv"));
    const kindSec = () => $$(".side section").find((s) => s.querySelector("h2") && s.querySelector("h2").textContent === "Kind");
    check("an imported file says so", $(".filehead .kind").textContent === "imported");
    check("its side panel gives the kinds-table row and its Made by", kindSec() && kindSec().textContent.includes("data/raw.csv") && kindSec().textContent.includes("a supplier's export"), kindSec() && kindSec().textContent);
    await go("#/files/" + encodeURIComponent("notes/events/e1.json"));
    check("an event file says so, in the badge and the tree", $(".filehead .kind").textContent === "event" && $$(".tree .mk.evt").length >= 1);
    check("its Made by is shown", kindSec() && kindSec().textContent.includes("fy note"));
    await go("#/files/" + encodeURIComponent("data/vendor/deep/x.txt"));
    check("a ** pattern reaches a deep file", $(".filehead .kind").textContent === "imported" && $$(".tree .mk.imp").length >= 1);
    await go("#/files/" + encodeURIComponent("data/code.py"));
    check("a banner the table contradicts is a problem on the file's page", $(".filepage").textContent.includes("a GENERATED banner on a file the kinds table calls authored"));
    await go("#/files/" + encodeURIComponent("data/runs/r1/other.json"));
    check("an unmarked file says no rule covers it", $(".filehead .kind").textContent === "unmarked" && kindSec() && kindSec().textContent.includes("No banner"));
    await go("#/files/notes");
    check("a directory page shows its CONVENTIONS row", $(".sec-files .content h1").textContent === "notes/" && $(".sec-files .content header").textContent.includes("hand-written notes"));
    check("the tree opens the current directory", $$(".tree .row.cur a").some((a) => a.textContent === "notes/"));
    // markdown
    await go("#/files/" + encodeURIComponent("notes/n.md"));
    check("front matter is a key-value panel with ids linked", $(".front dl.kv") && $(".front").textContent.includes("links") && $(".front .ref") !== null);
    check("the body is rendered without the front matter", $(".md h1") && $(".md h1").textContent.startsWith("The note") && !$(".md").textContent.includes("links: [adr"));
    check("the contents list the headings", $$(".toc a").map((a) => a.textContent).join("|") === "The note|First|Second|Deeper", $$(".toc a").map((a) => a.textContent));
    check("ids in prose are linked, in fences not", $(".md p .ref") !== null && $(".md pre .ref") === null);
    check("the kind badge says authored", $(".filehead .kind").textContent === "authored");
    check("an authored-by-directory file names its layout row", kindSec() && kindSec().textContent.includes("notes/"));
    check("history lists the commits", $$(".side section")[2 - 0] && $$(".side li").length >= 1);
    await go("#/files/" + encodeURIComponent("notes/a.md"));
    check("history of a.md has its commits", $$(".side section").find((s) => s.textContent.startsWith("History")).querySelectorAll("li").length === D.history_n);
    check("mentions list the file that names it", $$(".side section").find((s) => s.textContent.startsWith("Mentioned in")).textContent.includes("notes/n.md:7"));
    // generated
    await go("#/files/" + encodeURIComponent("notes/gen/out.md"));
    check("a generated file shows its banner", $(".filehead .kind").textContent === "generated" && $(".filehead .bannerline").textContent.includes("tools/x") && $(".filehead .bannerline").textContent.includes("0123456789ab"));
    // json at a pointer, past the first 20 items
    await go("#/files/" + encodeURIComponent("data/deep.json") + "?at=" + encodeURIComponent("/a/b/25"));
    const hl = $(".jtree li.hl");
    check("the value at ?at= is highlighted, inside a long array", hl && hl.dataset.ptr === "/a/b/25" && hl.textContent.includes("25"), hl && hl.dataset.ptr);
    check("numbers at full precision", document.querySelector(".jtree").textContent.includes("0.1234567890123"));
    check("a long array says how many more", $$(".jtree .more").some((b) => b.textContent === "and 4 more"), $$(".jtree .more").map((b) => b.textContent));
    check("strings that name files are linked", $$(".jtree .ref").some((r) => r.dataset.peek === "notes/a.md"));
    check("a key shows its pointer", $$(".jtree .jk").some((k) => k.title.startsWith("/a/b")));
    await go("#/files/" + encodeURIComponent("data/m.json"));
    check("a declared schema links to its file", $(".filehead a[data-peek='run-summary/1']") !== null);
    // csv
    await go("#/files/" + encodeURIComponent("data/t.csv") + "?at=" + encodeURIComponent("/30.0/hw"));
    check("the CSV cell at ?at= is marked", $("table.csv td.hl") && $("table.csv td.hl").textContent === "2" && $("table.csv td.hl").title === "data/t.csv#/30.0/hw");
    // the hide-generated filter
    await go("#/files/notes");
    const genShown = () => $$(".tree a.nm").map((a) => a.getAttribute("href")).filter((h) => D.gen.some((g) => h === "#/files/" + encodeURIComponent(g))).length;
    const before = genShown();
    $("#hidegen").click(); await new Promise((r) => setTimeout(r, 250));
    check("hide generated removes the generated files from the tree", before > 0 && genShown() === 0, [before, genShown()]);
    $("#hidegen").click(); await new Promise((r) => setTimeout(r, 250));
    // an untracked path
    await go("#/files/" + encodeURIComponent("untracked.md"));
    check("an untracked path is not served", $(".sec-files .content h1").textContent === "Not a tracked file");
    """
    out = app_page(tmp_path, app, targets, script, data={"gen": gen, "history_n": history_n}, start="#/files")
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] >= 31
    assert all("/api/ui/peek" in u or "/api/ui/open" in u or u == "GET /api/thread/status" for u in out["uncaptured"]), out["uncaptured"][:5]  # T11: the top bar's rework count


def test_the_search_page(fx, tmp_path):
    app = app_for(fx)
    targets = ["/api/ui/index", "/api/ui/search?q=notes%2Fa.md", "/api/ui/search?q=notes%2Fa.md&group=text", "/api/ui/search?q=edited"]
    script = r"""
    await go("#/search?q=" + encodeURIComponent("notes/a.md"));
    check("the search tab is current and the box carries the query", $("#q").value === "notes/a.md" && $(".sec-search input").value === "notes/a.md");
    const groups = $$(".sec-search .group h2").map((x) => x.firstChild.textContent.trim());
    check("groups appear in the brief's order: paths, then text", groups.join("|") === "Paths|Text", groups);
    check("the path result opens the file page", $(".sec-search .group .hit a.t").getAttribute("href") === "#/files/notes%2Fa.md");
    check("a text hit shows its line with the words marked", $$(".sec-search .snip mark").length > 0 && $$(".sec-search .snip a").some((a) => /^:\d+ $/.test(a.textContent)));
    const textBtn = $$(".sec-search .filters button").find((b) => b.textContent === "Text");
    click(textBtn); await new Promise((r) => setTimeout(r, 300));
    check("a group filter narrows and is marked pressed", location.hash.includes("group=text") && $$(".sec-search .group").length === 1 && $$(".sec-search .filters button[aria-pressed=true]")[0].textContent === "Text");
    await go("#/search?q=edited");
    check("a word search finds the edited line", document.querySelector(".sec-search").textContent.includes("notes/a.md"));
    """
    out = app_page(tmp_path, app, targets, script, start="#/home")
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 7


def test_every_tab_has_a_key(tmp_path):
    """Memo 122 (Joe's edit list: a hotkey for each tab). 1 to 9 are the tabs in the bar's order, and g plus a letter does the same (the
    Agents, Harmonia and Tools tabs had none). A key taken as a tab key is not also a page's key: g b on a Harmonia plan, where b alone
    means back to the board, goes to the Body tab."""
    root = make_agents_repo(tmp_path / "fx")[0]
    script = r"""
    await go("#/home");
    const nav = $$("#nav > a").map((a) => [a.getAttribute("href"), a.title]);
    check("each tab's link names its keys", nav.every(([, t], i) => t.includes(String(i + 1)) && /g [a-z]/.test(t)), nav);
    const want = { "1": "#/home", "3": "#/thread", "4": "#/body", "5": "#/library/decisions", "6": "#/files", "7": "#/agents", "8": "#/harmonia" };
    const got = {};
    for (const [k, h] of Object.entries(want)) { await go("#/nowhere", 60); key(k); got[k] = location.hash; }
    check("1 to 8 open the tabs (2, the roadmap, leaves the page)", Object.keys(want).every((k) => got[k] === want[k]), got);
    await go("#/nowhere", 60); key("g"); key("a"); const ga = location.hash;
    await go("#/nowhere", 60); key("g"); key("m"); const gm = location.hash;
    check("g a and g m open Agents and Harmonia", ga === "#/agents" && gm === "#/harmonia", [ga, gm]);
    await go("#/home", 100); key("9");
    check("9 opens the Tools menu", $("#toolsmenu").open === true);
    key("Escape");
    await go("#/harmonia/bp.000000000000", 150); key("g"); key("b"); const gb = location.hash; location.hash = "#/home";
    check("g b on a Harmonia plan goes to Body, not back to the board", gb === "#/body", gb);
    await go("#/home", 100);
    const own = document.createElement("div"); own.tabIndex = 0; document.body.append(own); own.focus();
    own.addEventListener("keydown", (ev) => { if (ev.key === "3") ev.preventDefault(); });
    key("3", own); const kept = location.hash; own.remove();
    check("a focused control that takes a digit keeps it (the body view's 3)", kept === "#/home", kept);
    const rows = $$("#keys tr").map((r) => r.textContent);
    check("the key list names the new tabs", rows.some((t) => /g\s*a/.test(t) && /agents/i.test(t)) && rows.some((t) => /g\s*m/.test(t) && /harmonia/i.test(t)) && rows.some((t) => /1.*9/.test(t)), rows);
    await sleep(300);
    """
    out = app_page(tmp_path, app_for(root), ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/agents"], script)
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 8


def test_the_theme_button_cycles_through_a_true_black_theme(tmp_path):
    """Memo 122 (Joe's edit list): a true dark theme, black rather than the warm dark grey, as one more step of the theme button: system,
    light, dark, black, then back to the system's."""
    root = make_agents_repo(tmp_path / "fx")[0]
    script = r"""
    try { localStorage.removeItem("freyja.theme"); } catch (e) {}
    await go("#/home");
    const seen = [];
    const bg = () => getComputedStyle(document.body).backgroundColor;
    for (let i = 0; i < 4; i++) {
      click($("#theme")); await sleep(30);
      seen.push([document.documentElement.dataset.theme || "system", localStorage.getItem("freyja.theme"), bg(), $("#theme").title]);
    }
    try { localStorage.removeItem("freyja.theme"); } catch (e) {}
    check("light, dark, black, then the system's", seen.map((s) => s[0]).join() === "light,dark,black,system", seen);
    check("each choice but the system's is remembered", seen.map((s) => s[1]).join() === "light,dark,black,", seen);
    check("black is black and darker than dark", seen[2][2] === "rgb(0, 0, 0)" && seen[1][2] !== "rgb(0, 0, 0)", seen);
    check("the button says which", /black/.test(seen[2][3]), seen[2][3]);
    """
    out = app_page(tmp_path, app_for(root), ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/agents"], script)
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 5


def test_the_home_page_has_a_column_for_the_agent_team(tmp_path):
    """Memo 122 (Joe's edit list): on a wide screen the front door has a third column showing what each role is doing (Hephaestus's briefs and
    newest memos, Daedalus's goals, Athena's verdicts, Heimdall's newest audit), each linking into the Agents tab."""
    root = make_agents_repo(tmp_path / "fx")[0]
    script = r"""
    await go("#/home");
    const cols = $$(".sec-home .grid4 > .col").map((c) => c.getBoundingClientRect());
    check("three columns side by side on a 2560 px screen", cols.length === 3 && Math.abs(cols[0].top - cols[2].top) < 2 && cols[0].left < cols[1].left && cols[1].left < cols[2].left, cols.map((b) => [b.left, b.top]));
    check("the page is not capped at 1500 px", $(".sec-home").getBoundingClientRect().width > 2000, $(".sec-home").getBoundingClientRect().width);
    const roles = $$(".sec-home .agentscol .role").map((r) => r.dataset.role);
    check("the four roles, in the team's order", roles.join() === "hephaestus,daedalus,athena,heimdall", roles);
    const dae = $(".sec-home .role[data-role=daedalus]");
    check("Daedalus lists each goal, linked to its page", $$(".sec-home .role[data-role=daedalus] a[data-goal]").map((a) => a.getAttribute("href")).join() === "#/agents/" + D.good + ",#/agents/" + D.bad && dae.textContent.includes("p3-review"));
    check("a goal that fails its status check says so", / problems?/.test(dae.querySelector("b.bad") ? dae.querySelector("b.bad").textContent : ""), dae.textContent);
    const ath = $(".sec-home .role[data-role=athena]");
    check("Athena's verdicts and model per goal", ath.textContent.includes("1 upheld · 1 without a verdict") && ath.textContent.includes("on opus"), ath.textContent);
    const hei = $(".sec-home .role[data-role=heimdall]");
    check("Heimdall's newest audit opens in the Agents tab, with its top three findings", hei.querySelector("a[data-audit='audit/1']").getAttribute("href") === "#/agents/file?ref=audit%2F1&path=" + encodeURIComponent("docs/audits/audit1-baseline.md") && hei.querySelectorAll("ol.findings li").length === 3 && hei.textContent.includes("12 ranked findings"), hei.textContent);
    check("the column links to the Agents tab", $(".sec-home .agentscol a[href='#/agents']"));
    """
    out = app_page(tmp_path, app_for(root), ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/agents"], script, data={"good": GOOD, "bad": BAD}, size=(2560, 1440))
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 9


def test_the_agents_tab(tmp_path):
    """Brief 2, T8 and G-B1 (fixture half): the list, a goal with its approaches table, findings and questions, a goal that fails the status
    check shown with its problems, the audit's top findings, and a file at a ref."""
    root = make_agents_repo(tmp_path / "fx")[0]
    app = app_for(root)
    enc = lambda s: quote(s, safe="")  # noqa: E731 - encodeURIComponent's output for these strings
    show = lambda ref, p: f"/api/ui/agents/show?ref={enc(ref)}&path={enc(p)}"  # noqa: E731
    targets = ["/api/ui/index", "/api/ui/agents", f"/api/ui/agents/goal?id={GOOD}", f"/api/ui/agents/goal?id={BAD}",
               show(f"exp/daedalus-{GOOD}", f"experiments/{GOOD}/report.md"), show("audit/1", "docs/audits/audit1-baseline.md")]
    script = r"""
    await go("#/agents");
    check("the agents tab is current", $("#nav a[aria-current=page]") && $("#nav a[aria-current=page]").dataset.sec === "agents");
    const rows = $$(".sec-agents table.goals tbody tr");
    check("both goals are listed, in order", rows.map((r) => r.dataset.goal).join("|") === D.good + "|" + D.bad, rows.map((r) => r.dataset.goal));
    check("the good goal's check is ok, the bad one's names its problems", rows[0].textContent.includes("ok") && /\d+ problems?/.test(rows[1].textContent));
    check("ages are shown", rows.every((r) => /ago|\d+ (d|h|min)/.test(r.textContent)), rows.map((r) => r.textContent));
    check("the fetch command is named", $(".sec-agents").textContent.includes("python tools/fy agents fetch"));
    const audit = $(".auditbox[data-audit='audit/1']");
    check("the audit shows its top ten of twelve", audit && audit.querySelectorAll("table.audit tbody tr").length === 10 && audit.textContent.includes("12 ranked findings"));
    check("the audit's first finding is rank 1 with its owner", audit && audit.querySelector("table.audit tbody tr").textContent.startsWith("12") && audit.querySelector("table.audit tbody tr").textContent.includes("Joe"));
    check("backticked text in a cell is code, not raw backticks", audit && audit.querySelector("table.audit tbody td code") && audit.querySelector("table.audit tbody td code").textContent === "tools/x1.py:10" && !audit.querySelector("table.audit").textContent.includes("`"));
    await go("#/agents/" + D.good);
    const ap = $$(".sec-agents table.approaches tbody tr");
    check("the approaches are a table: id, title, state, Athena, why", ap.length === 2 && ap[0].dataset.id === "A1" && ap[0].textContent.includes("promising") && ap[0].textContent.includes("upheld") && ap[1].textContent.includes("pruned"), ap.map((r) => r.textContent));
    check("the findings are plain lines with their verdicts", $$(".sec-agents ul.findings li").length === 2 && $$(".sec-agents ul.findings li")[1].textContent.includes("no verdict"));
    check("the questions are listed", $(".sec-agents ol") && $(".sec-agents ol").textContent.includes("Is 0.5 L enough?"));
    check("phase, rounds, placement and models are shown", $("[data-fact=Phase]").textContent === "p3-review" && $("[data-fact=Rounds]").textContent === "1" && $("[data-fact=Placement]").textContent === "cloud" && $("[data-fact=Models]").textContent === "daedalus fable, athena opus", $$("[data-fact]").map((x) => x.dataset.fact + "=" + x.textContent));
    check("the clock totals the phases", $(".sec-agents table.clock").textContent.includes("total3518"), $(".sec-agents table.clock") && $(".sec-agents table.clock").textContent);
    check("no problem banner on a valid status", !$(".sec-agents .banner"));
    const link = $$(".sec-agents .links a").find((a) => a.textContent === "report.md");
    check("a link opens the file at the ref", link && link.getAttribute("href") === "#/agents/file?ref=" + encodeURIComponent("exp/daedalus-" + D.good) + "&path=" + encodeURIComponent("experiments/" + D.good + "/report.md"));
    await go(link.getAttribute("href"));
    check("the file at the ref is rendered", $(".sec-agents .md h1") && $(".sec-agents .md h1").textContent.startsWith("Report") && $(".sec-agents").textContent.includes("@ " + D.good_commit));
    await go("#/agents/" + D.bad);
    check("a status that fails the check is shown with its problems", $(".sec-agents .banner") && $(".sec-agents .banner").textContent.includes("'phase' is a required property") && $(".sec-agents .banner").textContent.includes("gone.md does not exist"));
    check("and still rendered", $$(".sec-agents table.approaches tbody tr").length === 1 && $(".sec-agents .links .bad").textContent.endsWith("gone.md"));
    await go("#/agents/file?ref=" + encodeURIComponent("audit/1") + "&path=" + encodeURIComponent("docs/audits/audit1-baseline.md"));
    check("the audit file opens", $(".sec-agents .md h2") && $$(".sec-agents .md h2").some((x) => x.textContent.startsWith("Ranked findings")));
    """
    good_commit = git(root, "rev-parse", f"origin/exp/daedalus-{GOOD}").stdout.strip()[:9]
    out = app_page(tmp_path, app, targets, script, data={"good": GOOD, "bad": BAD, "good_commit": good_commit}, start="#/home")
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 20
