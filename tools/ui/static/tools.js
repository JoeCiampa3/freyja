/*
 * The Tools menu's pages. One so far: the trunk joints in the sculpt (record 0040, proposed), a 3D view of the sculpt with the trunk joints
 * placed in it, the model's chain in the sculpt stance, the design-stance stack (today's) and the zero-pose stack, for a ballpark check by eye.
 * Every number comes from /api/ui/tools/trunk-joints (tools/ui/trunkview.py), which reads data/envelope/trunk_joints.json; nothing is computed
 * here but the drawing. three.js r160 is loaded on this page only, from its one home (as the body page does). Units: mm, z up.
 * app.js hands render() its page kit (U); nothing here keeps state between pages.
 */
(function () {
  "use strict";
  const TOOLS = [
    { id: "tests", title: "Tests", note: "Each test file's last outcome from this clone's .fy-cache/, failing files first; the last full run and any trace holes; Run fy test." },
    { id: "trunk-joints", title: "Trunk joints in the sculpt", note: "The trunk joint centres placed in the unmoved sculpt from surface landmarks (record 0040, proposed), the model's chain in the sculpt stance, and today's stack. A ballpark check by eye." },
  ];
  const COL = { skin: 0xd8c2a4, placed: 0xc9a45c, sculpt: 0x2b7bd6, design: 0xe69f00, zero: 0x8c8c88, landmark: 0xd55e00 };
  const CSS = (n) => "#" + n.toString(16).padStart(6, "0");
  const PRESETS = { side: [0, 0.0], front: [Math.PI / 2, 0.0], top: [Math.PI / 2, Math.PI / 2 - 1e-3], three: [Math.PI / 4, 0.35] };  // azimuth from the right side (camera on -y), elevation

  let threeLoading = null;
  function loadThree() { // relative: the page is served at /, so this is /vendor/three.min.js
    if (window.THREE) return Promise.resolve(window.THREE);
    if (!threeLoading) threeLoading = new Promise((res, rej) => { const s = document.createElement("script"); s.src = "vendor/three.min.js"; s.onload = () => res(window.THREE); s.onerror = () => { threeLoading = null; rej(new Error("three.js did not load")); }; document.head.append(s); });
    return threeLoading;
  }

  function listPage(main, U) {
    const { h, add, section } = U;
    add(main, section("sec-tools", h("h1", null, "Tools"),
      h("ul", { class: "tlist" }, TOOLS.map((t) => h("li", null, h("a", { href: "#/tools/" + t.id }, t.title), h("div", { class: "muted small" }, t.note))))));
  }

  /* The Tests page (workbench brief 1, T11): each test file's last outcome as tools/testkit recorded it in .fy-cache/ (/api/ui/tests,
   * tools/ui/testsview.py, read-only), failing files first; the last `fy test --all`; any trace holes; and the T3 `test` action, which the
   * app asks about first. .fy-cache/ is gitignored, so the live refresh does not see a run end: the page reads the records again itself. */
  async function testsPage(main, live, U) {
    const { h, add, api, section, banner } = U;
    const body = h("div", { class: "tests-body" });
    const result = h("p", { class: "tests-result small muted", "aria-live": "polite" });
    add(main, section("sec-tools", h("h1", null, "Tests"),
      h("p", { class: "muted small" }, "Each test file's last outcome, as `fy test` recorded it in .fy-cache/ (this clone's records, read-only)."),
      h("div", { class: "tests-bar" }, h("button", { type: "button", class: "tests-run go", title: "fy test: runs the files whose recorded inputs changed (asks first)",
        onclick: () => { result.textContent = "fy test started; its lines are in the log pane."; if (U.act) U.act("test", undefined, (run) => {
          result.textContent = run.error ? "refused: " + run.error : run.stopped ? "fy test stopped." : "fy test exited " + run.code + "; the records below are read again.";
          if (live()) draw(); }); } }, "Run fy test…"), result),
      body));
    const num = (x) => (typeof x === "number" ? x.toFixed(1) : "–");
    async function draw() {
      const res = await api("/api/ui/tests");
      if (!live()) return;
      if (!res.ok || !res.body) { body.replaceChildren(banner("The records did not load: " + ((res.body && res.body.error) || res.status))); return; }
      const d = res.body, T = d.totals;
      body.replaceChildren();
      if (!d.exists || !T) { add(body, banner(d.message)); return; }
      const bad = T.failed + T.error;
      add(body,
        h("p", { class: "tests-summary" }, T.files + " files, " + T.tests + " tests: " + T.passed + " passed, " + bad + " failed, " + T.skipped + " skipped, " + T.xfailed + " xfailed"
          + (T.xpassed ? ", " + T.xpassed + " xpassed" : "") + (T.untraceable ? "; " + T.untraceable + " file" + (T.untraceable === 1 ? "" : "s") + " the tracer cannot follow (rerun every time)" : "")
          + ". Recorded " + new Date(d.written_s * 1000).toLocaleString() + "."),
        h("p", { class: "tests-last small" }, d.last_all ? "Last fy test --all at " + d.last_all.head + ": " + d.last_all.tests + " tests, " + d.last_all.failed + " failed."
          + (d.last_all.is_head === false ? " That commit is not this checkout's HEAD (another branch, or an older commit)." : "") : "No fy test --all recorded in this clone."),
        d.holes.length ? h("div", { class: "tests-holes banner" }, h("b", null, "Trace holes from the last full run"), h("pre", null, d.holes.join("\n") + (d.holes_more ? "\n… " + d.holes_more + " more lines" : ""))) : null,
        h("table", { class: "tests-table grid small" },
          h("thead", null, h("tr", null, ["file", "passed", "failed", "skipped", "wall s", "note"].map((x) => h("th", null, x)))),
          h("tbody", null, d.files.map((f) => h("tr", { class: f.counts.failed + f.counts.error ? "tests-bad" : f.untraceable.length ? "tests-untraced" : "" },
            h("td", { class: "mono" }, f.file), h("td", { class: "num" }, String(f.counts.passed)), h("td", { class: "num" }, String(f.counts.failed + f.counts.error)),
            h("td", { class: "num" }, String(f.counts.skipped)), h("td", { class: "num" }, num(f.wall)),
            h("td", { class: "small muted" }, f.untraceable.length ? "untraceable: " + f.untraceable.join("; ") : f.children.length ? "admitted: " + f.children.join(", ") : ""))))));
    }
    await draw();
  }

  async function render(main, r, live, U) {
    const { h, add, api, section, banner } = U;
    if (!r.tool) { listPage(main, U); return; }
    if (r.tool === "tests") return testsPage(main, live, U);
    if (r.tool !== "trunk-joints") { add(main, section("sec-tools", banner("No such tool: " + r.tool))); return; }
    const res = await api("/api/ui/tools/trunk-joints");
    if (!live()) return;
    if (!res.ok || !res.body) { add(main, section("sec-tools", banner("The trunk joints did not load: " + ((res.body && res.body.error) || res.status)))); return; }
    const d = res.body;
    let THREE;
    try { THREE = await loadThree(); } catch (e) { add(main, section("sec-tools", banner(e.message))); return; }
    if (!live()) return;

    /* -- the page */
    const cv = h("canvas", { class: "tcanvas", tabindex: "0", role: "img",
      "aria-label": "The sculpt, translucent, with the trunk joints placed in it and the model's chains. Drag to turn, shift-drag to pan, wheel to zoom; S, F, T and 3 for the views." });
    const labels = h("div", { class: "tlabels", "aria-hidden": "true" });
    const toggles = {};
    const tog = (k, label, colour, on) => { toggles[k] = h("input", { type: "checkbox", checked: on ? "" : null }); return h("label", { class: "tchk" }, toggles[k], h("i", { style: "background:" + CSS(colour) }), " " + label); };
    const opacity = h("input", { type: "range", min: "0", max: "60", value: "16", "aria-label": "Skin opacity" });
    const presets = Object.keys(PRESETS).map((p) => h("button", { type: "button", "data-preset": p }, { side: "Side (S)", front: "Front (F)", top: "Top (T)", three: "¾ (3)" }[p]));
    const g = d.gates, a = d.angles_deg;
    const gateRows = Object.entries(g).map(([k, ok]) => h("li", { class: ok ? "ok" : "bad" }, (ok ? "pass " : "FAIL ") + k.replace(/_/g, " ")));
    const m = d.margins_mm;
    const f1 = (x) => (x >= 0 ? "+" : "") + Number(x).toFixed(1);
    const marg = (o) => ["ljc", "tjc", "cjc"].map((k) => k.toUpperCase() + " " + f1(o[k])).join(", ");
    const side = h("aside", { class: "tside" },
      h("h2", { class: "sec" }, "Show"),
      tog("skin", "skin (the v3 sculpt)", COL.skin, true), h("label", { class: "tchk" }, "opacity ", opacity),
      tog("placed", "joints placed from landmarks", COL.placed, true),
      tog("landmarks", "landmarks: C7, SUP, MSR10, vertex", COL.landmark, true),
      tog("sculpt", d.chains.sculpt_stance.label, COL.sculpt, true),
      tog("design", d.chains.design_stance.label, COL.design, true),
      tog("zero", d.chains.zero_pose.label, COL.zero, false),
      h("h2", { class: "sec" }, "Segment tilts, deg forward of vertical"),
      h("p", { class: "small" }, "pelvis " + f1(a.pelvis_tilt_deg) + ", abdomen " + f1(a.abdomen_deg) + ", thorax " + f1(a.thorax_deg) + ", head and neck " + f1(a.head_neck_deg)),
      h("h2", { class: "sec" }, "Skin margin at the joints, mm"),
      h("p", { class: "small" }, "sculpt stance: " + marg(m.sculpt_stance), h("br"), "design stance: " + marg(m.design_stance), h("br"), "zero pose: " + marg(m.zero_pose)),
      h("h2", { class: "sec" }, "Gates"), h("ul", { class: "tgates small" }, gateRows),
      h("p", { class: "small muted" }, "Frame: " + d.frame + ". The legs are drawn unconformed. Source: ", U.pathRef(d.source), "; record ", U.idRef(d.record), "."));
    const stage = h("div", { class: "tstage" }, cv, labels, h("div", { class: "tbar" }, presets));
    add(main, section("sec-tools", h("h1", null, "Trunk joints in the sculpt"), h("div", { class: "tgrid" }, stage, side)));

    /* -- the scene */
    const renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, alpha: true });
    renderer.setPixelRatio(window.devicePixelRatio || 1);
    const scene = new THREE.Scene();
    scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    const sun = new THREE.DirectionalLight(0xffffff, 0.8); sun.position.set(600, -400, 900); scene.add(sun);
    const camera = new THREE.PerspectiveCamera(30, 1, 5, 20000);
    camera.up.set(0, 0, 1);
    const groups = {};
    const group = (k) => { const gr = new THREE.Group(); scene.add(gr); groups[k] = gr; return gr; };

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(d.mesh.v, 3));
    geo.setIndex(d.mesh.f);
    geo.computeVertexNormals();
    const skinMat = new THREE.MeshLambertMaterial({ color: COL.skin, transparent: true, opacity: 0.16, depthWrite: false, side: THREE.DoubleSide });
    group("skin").add(new THREE.Mesh(geo, skinMat));

    const v3 = (p) => new THREE.Vector3(p[0], p[1], p[2]);
    const ball = (gr, p, colour, r) => { const s = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), new THREE.MeshLambertMaterial({ color: colour, depthTest: false })); s.position.copy(v3(p)); s.renderOrder = 2; gr.add(s); return s; };
    const rod = (gr, p, q, colour, r) => {
      const A = v3(p), B = v3(q), L = A.distanceTo(B);
      const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, 12), new THREE.MeshLambertMaterial({ color: colour, depthTest: false }));
      c.position.copy(A.clone().add(B).multiplyScalar(0.5));
      c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
      c.renderOrder = 1; gr.add(c);
    };
    const tags = [];
    const tag = (gr, p, text, colour) => { const el = h("span", { class: "tlabel", style: "color:" + CSS(colour) }, text); labels.append(el); tags.push({ gr, p: v3(p), el }); };
    const chain = (k, pts, colour, names) => {
      const gr = group(k);
      pts.forEach((p, i) => { ball(gr, p, colour, 7); if (names) tag(gr, p, names[i], colour); });
      for (let i = 1; i < pts.length; i++) rod(gr, pts[i - 1], pts[i], colour, 2.5);
    };
    const pl = d.points.placed;
    const gp = group("placed");
    for (const k of ["ljc", "tjc", "cjc"]) { ball(gp, pl[k], COL.placed, 10); tag(gp, pl[k], k.toUpperCase(), COL.placed); }
    const gl = group("landmarks");
    for (const [k, w] of [["c7", "C7"], ["sup", "SUP"], ["msr10_predicted", "MSR10 (pred.)"], ["vertex", "vertex"]]) { ball(gl, d.points.landmarks[k], COL.landmark, 5); tag(gl, d.points.landmarks[k], w, COL.landmark); }
    chain("sculpt", d.chains.sculpt_stance.points, COL.sculpt, null);
    chain("design", d.chains.design_stance.points, COL.design, null);
    chain("zero", d.chains.zero_pose.points, COL.zero, null);
    const hip = group("hip");
    ball(hip, [0, 0, 0], 0x555555, 6); tag(hip, [0, 0, 0], "HJC (hip line)", 0x777777);

    /* -- the view: an orbit about the trunk, written here */
    const target = new THREE.Vector3(0, 0, 330);
    let az = PRESETS.side[0], el = PRESETS.side[1], dist = 2300;
    function place() {
      camera.position.set(target.x + dist * Math.cos(el) * Math.sin(az), target.y - dist * Math.cos(el) * Math.cos(az), target.z + dist * Math.sin(el));
      camera.lookAt(target);
    }
    function draw() {
      if (!document.body.contains(cv)) { renderer.dispose(); geo.dispose(); return; }
      const w = cv.clientWidth, ht = cv.clientHeight;
      if (cv.width !== Math.round(w * renderer.getPixelRatio()) || cv.height !== Math.round(ht * renderer.getPixelRatio())) { renderer.setSize(w, ht, false); camera.aspect = w / Math.max(ht, 1); camera.updateProjectionMatrix(); }
      for (const [k, el2] of Object.entries(toggles)) if (groups[k]) groups[k].visible = el2.checked;
      groups.hip.visible = true;
      skinMat.opacity = Number(opacity.value) / 100;
      place();
      renderer.render(scene, camera);
      for (const t of tags) {
        const s = t.p.clone().project(camera);
        const show = t.gr.visible && s.z < 1;
        t.el.hidden = !show;
        if (show) t.el.style.transform = "translate(" + ((s.x + 1) / 2 * w + 9).toFixed(1) + "px," + ((1 - s.y) / 2 * ht - 8).toFixed(1) + "px)";
      }
    }
    let raf = 0;
    const kick = () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; draw(); }); };
    let drag = null;
    cv.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, pan: e.shiftKey || e.button === 2 }; cv.setPointerCapture(e.pointerId); });
    cv.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY;
      if (drag.pan) {
        const k = dist / 900, right = new THREE.Vector3(Math.cos(az), Math.sin(az), 0);
        target.add(right.multiplyScalar(-dx * k)); target.z += dy * k;
      } else { az -= dx * 0.008; el = Math.max(-1.5, Math.min(1.5, el + dy * 0.008)); }
      kick();
    });
    cv.addEventListener("pointerup", () => { drag = null; });
    cv.addEventListener("contextmenu", (e) => e.preventDefault());
    cv.addEventListener("wheel", (e) => { e.preventDefault(); dist = Math.max(300, Math.min(8000, dist * Math.exp(e.deltaY * 0.001))); kick(); }, { passive: false });
    cv.addEventListener("keydown", (e) => { const p = { s: "side", f: "front", t: "top", 3: "three" }[e.key.toLowerCase()]; if (p) { [az, el] = PRESETS[p]; kick(); } });
    for (const b of presets) b.addEventListener("click", () => { [az, el] = PRESETS[b.dataset.preset]; kick(); });
    for (const el2 of Object.values(toggles)) el2.addEventListener("change", kick);
    opacity.addEventListener("input", kick);
    if (window.ResizeObserver) new ResizeObserver(kick).observe(cv);
    kick();
    window.FreyjaToolsView = { scene, camera, draw, groups, doc: d }; // for tests and captures
  }

  window.FreyjaTools = { render, TOOLS };
})();
