/*
 * The body page (thread viewer brief 1, T18 as Amendment 4 rewrote it): the model at q = 0, drawn in the graph's visual language.
 *
 * - The rings are the body. Each tracked envelope ledger's sections come from /api/body as the ends of their eight rays in the model body frame,
 *   each labelled skin or cut plane on the server (tools/characterization/geometry.ray_label). A section is a closed gold curve through its ray
 *   ends; an arc that meets a cut-plane end is dotted, never drawn as skin; a faint surface is lofted through the skin arcs only. A body no
 *   ledger covers is a thin gold bone line, schematic. Every segment keeps an invisible capsule as its hit target.
 * - The trunk and head ledgers are placed on the server through tools/envelope/frames.model_to_segment_mm, the provisional trunk offset, and
 *   are labelled so, with a link to rm.v1-trunk-offset-decided.
 * - The graph's sky (FreyjaScene.makeSky, the same shader and fallback), its gold, its region gems (FreyjaLogic.regionColours) and its light
 *   (FreyjaLogic.lights on FreyjaLogic.threadModel, the same function the graph calls): a segment's light is a soft additive nimbus.
 * - CAD parts from their canonical STL (FreyjaLogic.parseStl) as polished metal, lit by an environment built here from shapes (no texture file);
 *   the left copy is the right mirrored in world y. Interface frames as gold triads with their error bars faintly lit.
 * - three.js r160 is loaded on this page only, from its one home. The orbit control is written here. Units: metres, z up.
 * app.js hands render() its page kit (U); nothing here keeps state between pages.
 */
(function () {
  "use strict";
  const L = window.FreyjaLogic;
  const GOLD = "#c9a45c", HOT = "#f1d48c", INK = "#ece5d2", NEUTRAL = "#8b8a94";
  const RAMP = ["#c9a45c", "#ffb238"]; // gold to amber: mass budget used and fall cases (Amendment 4)
  const MODES = [["light", "light"], ["mass", "mass budget used"], ["falls", "fall cases that strike it"]];
  const PRESETS = { front: [0, 0.03], side: [-Math.PI / 2, 0.03], top: [0, Math.PI / 2 - 1e-3], three: [-Math.PI / 4, 0.3] };
  const PRESET_WORDS = [["three", "¾"], ["front", "Front"], ["side", "Side"], ["top", "Top"], ["fit", "Fit"]];
  const OPEN_MS = 2600, MOVE_MS = 650, SUB = 6, SKY_EVERY_S = 1 / 15;
  const TRUNK_NODE = "rm.v1-trunk-offset-decided";

  function mix(a, b, t) {
    const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const x = p(a), y = p(b), k = Math.max(0, Math.min(1, t));
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join("");
  }
  const ramp = (t) => mix(RAMP[0], RAMP[1], t);
  const ease = (x) => x * x * (3 - 2 * x);

  /* Memo 122 (Joe's edit list), drawing only: what each ray end is drawn as. The ledgers and /api/body are unchanged.
   * Pass 1: a cut-plane end between two skin ends of the same ray at the neighbouring stations, within ISOLATED_MM of their mean, is drawn as
   *   skin. These are the ray_label rule's ~4 % mislabels (memo 63; the crossing within 0.005 mm of a 0.25 mm step) that drew dark bands
   *   across whole segments. ISOLATED_MM is half the 10 mm station spacing; on the ledgers of 2026-12-14 it sits in the gap of the
   *   deviations (4.3 mm and below, then 6.9 mm and up).
   * Pass 2, on pass 1's labels: a skin end between two skin ends of its own section that lies more than SHORT_INSIDE_MM inside their chord
   *   and is shorter than SHORT_RATIO of both is "short": the ray met something inside the body first (on 2026-12-14 only the head's
   *   anterior ray below the nose, where the face looked bitten away). It is drawn on the chord, dotted, never as skin. */
  const ISOLATED_MM = 5, SHORT_INSIDE_MM = 10, SHORT_RATIO = 0.6;
  function drawnSections(stations) {
    const lab = stations.map((s) => s.ends.map((e) => e.label));
    const out = lab.map((row) => row.slice());
    for (let k = 1; k < stations.length - 1; k++) for (let i = 0; i < 8; i++) {
      if (lab[k][i] !== "cut_plane" || lab[k - 1][i] !== "skin" || lab[k + 1][i] !== "skin") continue;
      const mean = (stations[k - 1].ends[i].ray_mm + stations[k + 1].ends[i].ray_mm) / 2;
      if (Math.abs(stations[k].ends[i].ray_mm - mean) <= ISOLATED_MM) out[k][i] = "skin";
    }
    return stations.map((s, k) => ({ centre_m: s.centre_m, ends: s.ends.map((e, i) => {
      const a = (i + 7) % 8, b = (i + 1) % 8;
      if (out[k][i] !== "skin") return { label: "cut", point_m: e.point_m, relabelled: false };
      const relabelled = lab[k][i] !== "skin";
      if (out[k][a] === "skin" && out[k][b] === "skin") {
        const ra = s.ends[a].ray_mm, rb = s.ends[b].ray_mm, chord = ra * rb / ((ra + rb) * Math.SQRT1_2); // the chord's distance along this ray (45 deg apart)
        if (chord - e.ray_mm > SHORT_INSIDE_MM && e.ray_mm < SHORT_RATIO * Math.min(ra, rb)) {
          const c = s.centre_m, t = chord / e.ray_mm;
          return { label: "short", point_m: [0, 1, 2].map((j) => c[j] + (e.point_m[j] - c[j]) * t), relabelled };
        }
      }
      return { label: "skin", point_m: e.point_m, relabelled };
    }) }));
  }

  let threeLoading = null;
  function loadThree() { // relative: the page is served at /, so this is /vendor/three.min.js
    if (window.THREE) return Promise.resolve(window.THREE);
    if (!threeLoading) threeLoading = new Promise((res, rej) => { const s = document.createElement("script"); s.src = "vendor/three.min.js"; s.onload = () => res(window.THREE); s.onerror = () => { threeLoading = null; rej(new Error("three.js did not load")); }; document.head.append(s); });
    return threeLoading;
  }

  /** A section's closed curve through its eight ray ends (centripetal Catmull-Rom), SUB points per arc; arc i joins end i to end i + 1. */
  function outline(THREE, ends) {
    const pts = ends.map((e) => new THREE.Vector3(e.point_m[0], e.point_m[1], e.point_m[2]));
    return new THREE.CatmullRomCurve3(pts, true, "centripetal").getPoints(8 * SUB).slice(0, 8 * SUB); // t = i / 8 is end i exactly
  }

  async function render(main, r, live, U) {
    const { h, add, api } = U;
    const [res, gr, st, sc] = await Promise.all([api("/api/body"), api("/api/thread/graph"), api("/api/thread/status"), api("/api/thread/scene")]);
    if (!live()) return;
    const mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    const reduce = !!(mq && mq.matches);
    let listOpen = U.pref("bodyList") === "1";

    /* -- the page: the graph's stage, bar, legend, hover card and records list */
    const sky = h("canvas", { class: "gsky", "aria-hidden": "true" });
    const cv = h("canvas", { class: "gscene bscene", tabindex: "0", role: "img",
      "aria-label": "The body at q = 0: each segment drawn from its envelope sections, its light as a glow. Drag to turn, shift-drag or right-drag to pan, wheel to zoom; 3, F, S, T and 0 for the views; the Records list beside it holds every record drawn." });
    const tip = h("div", { class: "gtip", role: "tooltip", hidden: true });
    const labels = h("div", { class: "blabels", "aria-hidden": "true" });
    const banners = h("div", { class: "gbanners" });
    const legend = h("aside", { class: "glegend blegend", "aria-label": "Legend" });
    const modeSel = h("select", { class: "gbtn", "aria-label": "Colour by" }, MODES.map(([v, l]) => h("option", { value: v, selected: v === (U.pref("bodyMode") || "light") ? "" : null }, l)));
    const toggles = { rings: h("input", { type: "checkbox", checked: "" }), parts: h("input", { type: "checkbox", checked: "" }), frames: h("input", { type: "checkbox", checked: "" }) };
    const presetBtns = PRESET_WORDS.map(([p, w]) => h("button", { type: "button", class: "gbtn", "data-preset": p, title: p === "three" ? "Three-quarter (3)" : w }, w));
    const bList = h("button", { type: "button", class: "gbtn", "aria-controls": "blist", onclick: () => setList(!listOpen) }, "Records");
    const bar = h("div", { class: "gbar" }, h("div", { class: "gbrand" }, h("span", { class: "gmark" }, "Body"), h("span", { class: "gsub" }, "the model at q = 0")),
      h("div", { class: "gctl" }, modeSel, ...Object.entries(toggles).map(([k, el]) => h("label", { class: "gchk" }, el, " " + k)), h("div", { class: "gseg", role: "group", "aria-label": "View" }, presetBtns), bList));
    const stage = h("div", { class: "gstage" }, sky, cv, labels, bar, banners, legend, tip);
    const list = h("nav", { class: "glist", id: "blist", "aria-label": "Records", tabindex: "-1" });
    const page = h("div", { class: "sec-thread sec-body" + (listOpen ? " list-open" : "") }, stage, list);
    add(main, page);
    function setList(on) { listOpen = on; U.pref("bodyList", on ? "1" : "0"); page.classList.toggle("list-open", on); setTimeout(kick, 0); }
    const SK = window.FreyjaScene ? window.FreyjaScene.makeSky(sky, true) : null;
    if (!SK) sky.classList.add("nogl");

    if (!res.ok || !res.body) { add(banners, h("div", { class: "gbanner" }, "The body did not load: " + ((res.body && res.body.error) || res.status))); return; }
    const d = res.body;
    if (!d.bodies.length) { add(banners, h("div", { class: "gbanner" }, "No model to draw. " + d.problems.join(" "))); return; }

    /* -- light and gems: the graph's own functions on the graph's own documents */
    const graph = gr.ok && gr.body ? gr.body.graph : null, scene = sc.ok ? sc.body : null;
    const m = graph ? L.threadModel(graph, st.ok ? st.body : null, scene, {}) : null;
    const lit = m ? L.lights(m) : {};
    const regions = L.regionColours(scene && scene.regions);
    const gem = (id) => ((regions[L.REGION_OF[id]] || {}).colour) || NEUTRAL;
    const lightOf = (id) => (lit[id] && lit[id].light) || null;
    const segs = new Map(d.segments.map((s) => [s.id, s]));
    const bodies = new Map(d.bodies.map((b) => [b.name, b]));
    const ringOf = new Map(); // record -> its ledgers
    for (const rg of d.rings) { if (!ringOf.has(rg.record)) ringOf.set(rg.record, []); ringOf.get(rg.record).push(rg); }
    const provisional = d.rings.filter((x) => x.provisional);
    const ledgerBodies = new Set(d.rings.flatMap((x) => x.mirror ? [x.body, x.body.replace(/_right$/, "_left")] : [x.body]));
    if (provisional.length) add(banners, h("div", { class: "gbanner" }, "Trunk and head placed by the provisional trunk offset (",
      h("a", { href: "/roadmap/#/node/" + TRUNK_NODE, "data-peek": TRUNK_NODE }, TRUNK_NODE + " open"), ")"));
    const notes = d.problems.filter((p) => !/provisional/.test(p));
    if (notes.length) add(banners, h("details", { class: "gbanner bnotes" }, h("summary", null, notes.length + (notes.length === 1 ? " note" : " notes") + " on what is not drawn"),
      h("ul", null, notes.map((p) => h("li", null, U.linkText(p))))));

    buildList();
    let THREE;
    try { THREE = await loadThree(); } catch (e) { add(banners, h("div", { class: "gbanner" }, e.message + ": the body cannot be drawn; the Records list holds what it shows.")); return; }
    if (!live()) return;

    /* -- the scene */
    const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
    const Q = (q) => new THREE.Quaternion(q[1], q[2], q[3], q[0]); // w x y z -> three's x y z w
    const scn = new THREE.Scene();
    scn.add(new THREE.AmbientLight(0xc8c0e0, 0.55));
    const key = new THREE.DirectionalLight(0xfff1dc, 1.6); key.position.set(2.5, -2, 3.5); scn.add(key);
    const rim = new THREE.DirectionalLight(0x8fb0ff, 0.7); rim.position.set(-2, 2.5, 1); scn.add(rim);
    const groups = { bones: new THREE.Group(), rings: new THREE.Group(), surfaces: new THREE.Group(), nimbus: new THREE.Group(), hits: new THREE.Group(),
      parts: new THREE.Group(), frames: new THREE.Group(), marks: new THREE.Group() };
    Object.values(groups).forEach((g) => scn.add(g));
    const pickables = [];
    const pick = (o, info) => { o.userData.pick = info; pickables.push(o); return o; };
    const MIRROR = new THREE.Matrix4().makeScale(1, -1, 1);
    const bodyMatrix = (name) => { const b = bodies.get(name); return new THREE.Matrix4().compose(V(b.world_pos), Q(b.world_quat), new THREE.Vector3(1, 1, 1)); };
    const texCache = new Map();
    const tex = (k, make) => { if (!texCache.has(k)) { const t = new THREE.CanvasTexture(make()); t.colorSpace = THREE.SRGBColorSpace; texCache.set(k, t); } return texCache.get(k); };
    const sprite = (kind, colour, px, size) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex(kind + colour, () => window.FreyjaScene.paintAlone(kind, colour, px)), depthTest: false, sizeAttenuation: false, transparent: true }));
      s.scale.set(size, size, 1); s.renderOrder = 10; return s;
    };
    const glow = (col, size, opacity) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex("glow" + col, () => window.FreyjaScene.glowSprite(col)), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity }));
      s.scale.set(size, size, 1); return s;
    };
    const goldLine = new THREE.LineBasicMaterial({ color: GOLD, transparent: true, opacity: 0.3 });

    // skeleton: each body origin linked to its parent's, faint gold
    const bonePts = [];
    for (const b of d.bodies) if (b.parent && bodies.has(b.parent)) bonePts.push(V(bodies.get(b.parent).world_pos), V(b.world_pos));
    groups.bones.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(bonePts), goldLine));

    // segments drawn from their ledgers
    const segVis = new Map(); // record -> {nimbus: [materials], glows: [sprites], centres: [Vector3 world], extent}
    const vis = (id) => { if (!segVis.has(id)) segVis.set(id, { shells: [], glows: [], centres: [], ledger: [] }); return segVis.get(id); };
    let skinArcs = 0, cutArcs = 0, stationsDrawn = 0, surfaces = 0, relabelled = 0, shortEnds = 0;
    for (const rg of d.rings) {
      const S = rg.stations;
      if (S.length < 2) continue;
      const D = drawnSections(S); // memo 122: mislabelled ends drawn as skin, short rays on their chord
      relabelled += D.reduce((t, s) => t + s.ends.filter((e) => e.relabelled).length, 0);
      shortEnds += D.reduce((t, s) => t + s.ends.filter((e) => e.label === "short").length, 0);
      const rings = D.map((s) => outline(THREE, s.ends));
      const cutOf = D.map((s) => s.ends.map((e, i) => e.label !== "skin" || s.ends[(i + 1) % 8].label !== "skin"));
      const skin = [], cut = [];
      rings.forEach((pts, k) => {
        for (let i = 0; i < 8; i++) {
          const dst = cutOf[k][i] ? cut : skin;
          for (let j = 0; j < SUB; j++) { const a = pts[i * SUB + j], b = pts[(i * SUB + j + 1) % (8 * SUB)]; dst.push(a, b); }
          if (cutOf[k][i]) cutArcs++; else skinArcs++;
        }
      });
      stationsDrawn += S.length;
      const local = new THREE.Group();
      const skinGeo = new THREE.BufferGeometry().setFromPoints(skin);
      local.add(new THREE.LineSegments(skinGeo, new THREE.LineBasicMaterial({ color: GOLD, transparent: true, opacity: 0.34, depthWrite: false })));
      if (cut.length) {
        const cl = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(cut), new THREE.LineDashedMaterial({ color: HOT, dashSize: 0.004, gapSize: 0.005, transparent: true, opacity: 0.3, depthWrite: false }));
        cl.computeLineDistances(); local.add(cl);
      }
      // the faint surface, lofted between neighbouring sections through skin arcs; the nimbus is the same loft pushed outward. Memo 122: the
      // arcs on a cut plane (or a short ray's chord) get a fainter surface of their own, so a segment reads closed without passing for skin
      const n = 8 * SUB, pos = [], shell = [], idx = [], cutIdx = [];
      rings.forEach((pts, k) => {
        const c = V(S[k].centre_m);
        for (const p of pts) {
          pos.push(p.x, p.y, p.z);
          const o = new THREE.Vector3(p.x - c.x, p.y - c.y, 0); const len = o.length() || 1;
          shell.push(p.x + o.x / len * 0.009, p.y + o.y / len * 0.009, p.z);
        }
      });
      for (let k = 0; k < S.length - 1; k++) for (let j = 0; j < n; j++) {
        const arc = Math.floor(j / SUB);
        const a = k * n + j, b = k * n + (j + 1) % n, c = (k + 1) * n + j, e = (k + 1) * n + (j + 1) % n;
        (cutOf[k][arc] || cutOf[k + 1][arc] ? cutIdx : idx).push(a, b, c, b, e, c);
      }
      const surf = new THREE.BufferGeometry(); surf.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); surf.setIndex(idx);
      const shellGeo = new THREE.BufferGeometry(); shellGeo.setAttribute("position", new THREE.Float32BufferAttribute(shell, 3)); shellGeo.setIndex(idx);
      const surfMesh = new THREE.Mesh(surf, new THREE.MeshBasicMaterial({ color: gem(rg.record), transparent: true, opacity: 0.085, side: THREE.DoubleSide, depthWrite: false }));
      const cutGeo = new THREE.BufferGeometry(); cutGeo.setAttribute("position", surf.getAttribute("position")); cutGeo.setIndex(cutIdx);
      const cutMesh = new THREE.Mesh(cutGeo, new THREE.MeshBasicMaterial({ color: gem(rg.record), transparent: true, opacity: 0.03, side: THREE.DoubleSide, depthWrite: false }));
      const shellMat = new THREE.MeshBasicMaterial({ color: "#000000", transparent: true, opacity: 0, side: THREE.BackSide, blending: THREE.AdditiveBlending, depthWrite: false });
      const shellMesh = new THREE.Mesh(shellGeo, shellMat);
      surfaces++;
      // the invisible hit target: a capsule along the sections' centres, as thick as their mean half-width
      const c0 = V(S[0].centre_m), c1 = V(S[S.length - 1].centre_m), mid = c0.clone().add(c1).multiplyScalar(0.5);
      const half = S.reduce((t, s) => t + s.ends.reduce((u, e) => u + e.ray_mm, 0) / 8, 0) / S.length / 1000;
      const hit = new THREE.Mesh(new THREE.CapsuleGeometry(Math.max(0.015, half * 0.9), Math.max(0.001, c0.distanceTo(c1)), 4, 10), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.copy(mid); hit.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), c1.clone().sub(c0).normalize());
      const copies = [[rg.body, bodyMatrix(rg.body)]];
      if (rg.mirror) copies.push([rg.body.replace(/_right$/, "_left"), MIRROR.clone().multiply(bodyMatrix(rg.body))]);
      const v_ = vis(rg.record);
      v_.ledger.push(rg);
      for (const [bn, mat] of copies) {
        const ring = local.clone(); ring.matrixAutoUpdate = false; ring.matrix.copy(mat); groups.rings.add(ring);
        const sm = surfMesh.clone(); sm.matrixAutoUpdate = false; sm.matrix.copy(mat); groups.surfaces.add(sm);
        if (cutIdx.length) { const cm = cutMesh.clone(); cm.matrixAutoUpdate = false; cm.matrix.copy(mat); groups.surfaces.add(cm); }
        const sh = new THREE.Mesh(shellGeo, shellMat); sh.matrixAutoUpdate = false; sh.matrix.copy(mat); groups.nimbus.add(sh);
        const ht = hit.clone(); ht.matrixAutoUpdate = false; ht.updateMatrix(); ht.matrix.premultiply(mat); groups.hits.add(pick(ht, { kind: "segment", id: rg.record, body: bn }));
        const wc = mid.clone().applyMatrix4(mat);
        const g = glow("#ffffff", Math.max(0.12, c0.distanceTo(c1) * 1.5), 0); g.position.copy(wc); groups.nimbus.add(g);
        v_.glows.push(g); v_.centres.push({ at: wc, body: bn });
        const med = sprite("medallion", gem(rg.record), 64, 0.017); med.position.copy(wc); groups.marks.add(pick(med, { kind: "segment", id: rg.record, body: bn }));
      }
      v_.shells.push(shellMat);
    }
    // bodies no ledger covers: thin gold bone lines, schematic, each with an invisible hit target (and a medallion when its segment has no ledger)
    const firstHinge = new Map();
    const allHinges = [...d.joints.flatMap((j) => j.hinges.map((hg) => Object.assign({ joint: j.id }, hg))), ...d.other_hinges];
    for (const hg of allHinges) if (!firstHinge.has(hg.body)) firstHinge.set(hg.body, hg);
    const schematic = [], schematicLines = [];
    for (const b of d.bodies) {
      if (!b.segment || ledgerBodies.has(b.name)) continue;
      const a = V(b.world_pos), kids = d.bodies.filter((k) => k.parent === b.name);
      let e;
      if (kids.length) { e = new THREE.Vector3(); kids.forEach((k) => e.add(V(k.world_pos))); e.multiplyScalar(1 / kids.length); }
      if (!e || e.distanceTo(a) < 0.02) { const p = b.parent ? V(bodies.get(b.parent).world_pos) : a.clone().add(new THREE.Vector3(0, 0, -0.1)); const dir = a.clone().sub(p); if (dir.length() < 0.02) dir.set(0.05, 0, 0); e = a.clone().add(dir.multiplyScalar(0.6)); }
      // memo 122: a body whose segment is already drawn by rings (the toes, in the foot's) gets no line: it ran out past the foot
      const inRings = ringOf.has(b.segment);
      if (inRings) e = a.clone().add(e.clone().sub(a).multiplyScalar(0.25)); // and a short hit target at its origin
      else { groups.bones.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, e]), new THREE.LineBasicMaterial({ color: GOLD, transparent: true, opacity: 0.85 }))); schematicLines.push(b.name); }
      const hit = new THREE.Mesh(new THREE.CapsuleGeometry(0.012, Math.max(0.001, a.distanceTo(e)), 4, 8), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.copy(a.clone().add(e).multiplyScalar(0.5)); hit.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), e.clone().sub(a).normalize());
      groups.hits.add(pick(hit, { kind: "segment", id: b.segment, body: b.name, schematic: true }));
      const v_ = vis(b.segment), mid = a.clone().add(e).multiplyScalar(0.5);
      if (!ringOf.has(b.segment)) {
        const med = sprite("medallion", gem(b.segment), 64, 0.015); med.position.copy(mid); groups.marks.add(pick(med, { kind: "segment", id: b.segment, body: b.name }));
        const g = glow("#ffffff", Math.max(0.1, a.distanceTo(e) * 1.4), 0); g.position.copy(mid); groups.nimbus.add(g); v_.glows.push(g); v_.centres.push({ at: mid, body: b.name });
      }
      schematic.push(b.name);
    }
    // joints: the graph's joint form, gold-rimmed in the joint's region gem, with its light as a small glow
    for (const hg of allHinges) {
      const jid = hg.joint || null, at = V(hg.anchor_world);
      const s = sprite("joint", gem(jid), 32, 0.0075); s.position.copy(at);
      groups.marks.add(jid ? pick(s, { kind: "joint", id: jid, hinge: hg.name }) : s);
      if (jid && lightOf(jid)) { const g = glow(L.LIGHT_COLOUR[lightOf(jid)], 0.05, 0.5); g.position.copy(at); groups.nimbus.add(g); }
    }
    // parts: polished metal from the canonical STL, lit by an environment built from shapes
    let envMap = null, renderer = null;
    try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, alpha: true }); renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setClearColor(0x000000, 0); }
    catch (e) { add(banners, h("div", { class: "gbanner" }, "WebGL is not available here, so the body is not drawn; the Records list holds what it shows.")); }
    if (renderer) {
      const env = new THREE.Scene();
      const dome = new THREE.SphereGeometry(10, 32, 16), cols = [];
      for (let i = 0; i < dome.attributes.position.count; i++) { const z = dome.attributes.position.getZ(i) / 10, c = new THREE.Color().lerpColors(new THREE.Color(0x0b1020), new THREE.Color(0xd9d3c4), (z + 1) / 2); cols.push(c.r, c.g, c.b); }
      dome.setAttribute("color", new THREE.Float32BufferAttribute(cols, 3));
      env.add(new THREE.Mesh(dome, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
      for (const [x, y, z, c] of [[4, -3, 5, 0xfff4e0], [-5, 2, 2, 0x9fb8ff], [0, 6, -2, 0xf1d48c]]) { const p = new THREE.Mesh(new THREE.PlaneGeometry(4, 2), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); p.position.set(x, y, z); p.lookAt(0, 0, 0); env.add(p); }
      const pm = new THREE.PMREMGenerator(renderer);
      envMap = pm.fromScene(env, 0.02).texture;
      pm.dispose();
    }
    const metal = new THREE.MeshStandardMaterial({ color: 0xdfe3ea, metalness: 1.0, roughness: 0.16, envMap, envMapIntensity: 1.15, side: THREE.DoubleSide });
    const partInfo = [];
    await Promise.all(d.parts.filter((p) => p.mesh && p.body && bodies.has(p.body)).map(async (p) => {
      let parsed;
      try {
        const rr = await fetch("/api/ui/file?path=" + encodeURIComponent(p.mesh) + "&raw=1");
        if (!rr.ok) throw new Error("status " + rr.status);
        parsed = L.parseStl(await rr.arrayBuffer());
      } catch (e) { add(banners, h("div", { class: "gbanner" }, p.id + ": its mesh " + p.mesh + " did not load (" + e.message + ").")); return; }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(Float32Array.from(parsed.positions, (x) => x / 1000), 3));
      geo.computeVertexNormals();
      const put = (matrix, side) => {
        const mesh = new THREE.Mesh(geo, metal); mesh.matrixAutoUpdate = false; mesh.matrix.copy(matrix);
        groups.parts.add(pick(mesh, { kind: "part", id: p.id, side, href: L.routeFormat({ name: "files", path: p.sidecar }), file: p.sidecar }));
        partInfo.push({ id: p.id, side, mesh });
      };
      const right = bodyMatrix(p.body);
      if (p.sides.includes(p.side) || !p.sides.length) put(right, p.side);
      if (p.side === "right" && p.sides.includes("left")) put(MIRROR.clone().multiply(right), "left");
    }));
    if (!live()) return;
    // interface frames: gold triads, error bars faintly lit
    let frameCount = 0;
    const triadMat = [HOT, GOLD, "#a8884c"].map((c) => new THREE.LineBasicMaterial({ color: c }));
    const barMat = new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: 0.1, blending: THREE.AdditiveBlending, depthWrite: false });
    for (const c of d.characterization) {
      if (!c.body || !bodies.has(c.body)) continue;
      const g = new THREE.Group(); g.matrixAutoUpdate = false; g.matrix.copy(bodyMatrix(c.body));
      const href = L.routeFormat({ name: "files", path: c.path });
      for (const f of c.frames) {
        const o = V(f.origin_body_m);
        f.axes_body.forEach((ax, i) => g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([o, o.clone().add(V(ax).multiplyScalar(i ? 0.045 : 0.06))]), triadMat[i])));
        const mk = sprite("diamond", GOLD, 32, 0.009); mk.position.copy(o); g.add(pick(mk, { kind: "frame", id: c.path, frame: f.interface, href, file: c.path }));
        if (typeof f.bar_mm === "number" && f.bar_mm > 0) { const s = new THREE.Mesh(new THREE.SphereGeometry(f.bar_mm / 1000, 18, 12), barMat); s.position.copy(o); g.add(s); }
        frameCount++;
      }
      // a bar stated as "unstated" is not drawn: it made a sphere of radius NaN (memo 122)
      for (const a of c.anchors) if (typeof a.bar_mm === "number" && a.bar_mm > 0) { const s = new THREE.Mesh(new THREE.SphereGeometry(a.bar_mm / 1000, 18, 12), barMat); s.position.copy(V(a.body_m)); g.add(s); }
      groups.frames.add(g);
    }
    scn.updateMatrixWorld(true);

    /* -- colour by: light (the graph's), or a gold-to-amber ramp for the mass budget used and the fall cases */
    const maxFalls = Math.max(1, ...d.segments.map((s) => new Set([...(s.fall_cases || []), ...(s.fall_contacts || [])]).size));
    const maxUsed = Math.max(0.01, ...d.segments.map((s) => (s.mass_budget && s.mass_budget.target_kg ? s.mass_budget.claimed_kg / s.mass_budget.target_kg : 0)));
    const nimbusOf = (id, mode) => {
      const s = segs.get(id);
      if (mode === "light") { const l = lightOf(id); return l ? [L.LIGHT_COLOUR[l], 1] : [null, 0]; }
      if (mode === "mass") { const b = s && s.mass_budget; const t = b && b.target_kg ? b.claimed_kg / b.target_kg : 0; return t > 0 ? [ramp(t / maxUsed), 0.35 + 0.65 * t / maxUsed] : [null, 0]; }
      const n = s ? new Set([...(s.fall_cases || []), ...(s.fall_contacts || [])]).size : 0;
      return n ? [ramp(n / maxFalls), 0.35 + 0.65 * n / maxFalls] : [null, 0];
    };
    let mode = modeSel.value;
    function recolour() {
      mode = modeSel.value;
      for (const [id, v_] of segVis) {
        const [col, k] = nimbusOf(id, mode);
        for (const sm of v_.shells) { sm.color.set(col || "#000000"); sm.opacity = col ? 0.16 * k : 0; }
        for (const g of v_.glows) { g.material.map = col ? tex("glow" + col, () => window.FreyjaScene.glowSprite(col)) : g.material.map; g.material.opacity = col ? 0.32 * k : 0; g.material.needsUpdate = true; }
      }
      legend.replaceChildren();
      if (mode === "light") {
        add(legend, h("b", null, "Light"), ...[["blue", "current"], ["amber", "stale, an input moved"], ["red", "broken"], ["violet", "proposed or unstamped"]].map(([l, w]) => h("span", null, h("i", { class: "dot l-" + l }), w)),
          h("span", null, h("i", { class: "dot l-none" }), "no work touches it"));
      } else {
        const top = mode === "mass" ? Math.round(maxUsed * 100) + " % used" : maxFalls + (maxFalls === 1 ? " case" : " cases");
        add(legend, h("b", null, mode === "mass" ? "Mass budget used" : "Fall cases that strike it"),
          h("span", { class: "bramp" }, h("span", null, mode === "mass" ? "0 %" : "0"), h("i", { style: `background:linear-gradient(90deg, ${RAMP[0]}, ${RAMP[1]})` }), h("span", null, top)),
          h("span", { class: "gw" }, "no glow: nothing claimed or no case"));
      }
      const fromLedger = [...ringOf.keys()].sort(), schem = [...new Set(schematic.map((b) => bodies.get(b).segment))].filter((x) => !ringOf.has(x));
      add(legend, h("b", null, "Drawn"), h("span", { class: "gw" }, "from envelope ledgers: " + fromLedger.map(U.human).join(", ")),
        h("span", { class: "gw" }, schem.length ? "schematic bone lines: " + schem.map(U.human).join(", ") : "the toes: inside the foot's rings, no line of their own"),
        h("span", { class: "gw" }, "dotted gold: a section edge on a cut plane, or where a ray stopped inside the body (the face below the nose); not skin"),
        provisional.length ? h("span", { class: "gw" }, h("a", { href: "/roadmap/#/node/" + TRUNK_NODE }, "trunk and head: provisional offset")) : null);
      kick();
    }
    modeSel.addEventListener("change", () => { U.pref("bodyMode", modeSel.value); recolour(); });
    for (const [k, el] of Object.entries(toggles)) el.addEventListener("change", () => { if (k === "rings") { groups.rings.visible = el.checked; groups.surfaces.visible = el.checked; } else groups[k].visible = el.checked; kick(); });

    /* -- the records list, as the graph's */
    function buildList() {
      list.replaceChildren(h("h2", { class: "sec" }, "Records ", h("span", { class: "muted" }, String(d.segments.length + d.joints.length + d.parts.length))));
      const row = (id, extra) => h("li", null, h("a", { href: L.routeFormat({ name: "record", id }), "data-id": id }, h("i", { class: "dot l-" + (lightOf(id) || "none"), "aria-hidden": "true" }),
        h("span", { class: "nm" }, U.human(id)), h("span", { class: "mono id" }, id), extra ? h("span", { class: "sr" }, extra) : null));
      for (const [title, ids] of [["Segments", d.segments.map((s) => s.id)], ["Joints", d.joints.map((j) => j.id)], ["Parts", d.parts.map((p) => p.id)]]) {
        if (!ids.length) continue;
        add(list, h("h3", null, title + " ", h("span", { class: "muted" }, String(ids.length))), h("ul", null, ids.map((id) => row(id, ", light " + L.LIGHT_WORD[lightOf(id)]))));
      }
      if (d.characterization.length) add(list, h("h3", null, "Frames"), h("ul", null, d.characterization.map((c) => h("li", null, h("a", { href: L.routeFormat({ name: "files", path: c.path }) }, h("span", { class: "nm" }, c.path.split("/").pop()))))));
    }

    /* -- the hover card, as the graph's */
    function showTip(hit, x, y) {
      if (!hit) { tip.hidden = true; return; }
      tip.replaceChildren();
      if (hit.kind === "segment" || hit.kind === "joint" || hit.kind === "part") {
        const id = hit.id, rec = (m && m.recs[id]) || {}, n = (m && m.nodes[id]) || { kind: hit.kind, status: "" }, l = lit[id] || { light: null, reason: "" };
        add(tip, h("strong", null, U.human(id) + (hit.side ? " (" + hit.side + ")" : "")), h("span", { class: "id" }, id),
          h("span", { class: "h" }, (U.KIND_WORD[n.kind] || n.kind) + (n.status ? ", " + n.status : "") + (hit.body ? ", body " + hit.body : hit.hinge ? ", hinge " + hit.hinge : "")),
          h("span", { class: "h" }, "Light: " + L.LIGHT_WORD[l.light] + ". " + l.reason));
        const v_ = segVis.get(id);
        if (hit.kind === "segment" && v_ && v_.ledger.length) for (const rg of v_.ledger)
          add(tip, h("span", { class: "h muted" }, "Drawn from " + rg.ledger.split("/").pop() + ": " + rg.counts.sections + " sections, " + rg.counts.rays_cut + " of " + rg.counts.rays + " rays end on a cut plane" + (rg.provisional ? "; placed by the provisional trunk offset" : "")));
        else if (hit.kind === "segment") add(tip, h("span", { class: "h muted" }, "Schematic: no ledger covers " + hit.body));
        if (hit.kind === "part") add(tip, h("span", { class: "h muted" }, "Mesh in place from its sidecar, " + hit.file));
        if (rec.purpose) add(tip, h("span", { class: "h muted" }, rec.purpose.length > 160 ? rec.purpose.slice(0, 159) + "…" : rec.purpose));
      } else if (hit.kind === "frame") {
        add(tip, h("strong", null, "the " + hit.frame + " frame"), h("span", { class: "id" }, hit.file), h("span", { class: "h" }, "Converted from the CAD frame through registry.isb_to_segment; click for the characterization view."));
      }
      tip.hidden = false;
      const W = stage.clientWidth, bw = tip.offsetWidth, bh = tip.offsetHeight;
      tip.style.left = Math.min(W - bw - 10, x + 16) + "px";
      tip.style.top = Math.max(8, Math.min(stage.clientHeight - bh - 8, y + 16)) + "px";
    }
    const hrefOf = (p) => p.href || L.routeFormat({ name: "record", id: p.id });

    /* -- the camera: an orbit written here; the opening move settles on three-quarter */
    const camera = new THREE.PerspectiveCamera(32, 1, 0.01, 60);
    camera.up.set(0, 0, 1);
    const orbit = { target: new THREE.Vector3(), r: 3, az: 0, el: 0.1 };
    const place = () => { const ce = Math.cos(orbit.el); camera.position.set(orbit.target.x + orbit.r * ce * Math.cos(orbit.az), orbit.target.y + orbit.r * ce * Math.sin(orbit.az), orbit.target.z + orbit.r * Math.sin(orbit.el)); camera.lookAt(orbit.target); };
    const box = new THREE.Box3().setFromObject(groups.rings).union(new THREE.Box3().setFromObject(groups.bones));
    const fitFor = (az, el) => {
      const size = box.getSize(new THREE.Vector3()), aspect = Math.max(0.3, (stage.clientWidth || 1200) / Math.max(1, (stage.clientHeight || 800) - 60));
      const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), across = Math.abs(Math.sin(az)) * size.x + Math.abs(Math.cos(az)) * size.y;
      const top = el > 1.2, tall = top ? size.x : size.z, deep = top ? size.z : Math.abs(Math.cos(az)) * size.x + Math.abs(Math.sin(az)) * size.y;
      return { target: box.getCenter(new THREE.Vector3()).add(new THREE.Vector3(0, 0, top ? 0 : size.z * 0.02)), r: Math.max(tall / 2 / t, across / 2 / (t * aspect)) * 1.1 + deep / 2, az, el };
    };
    let move = null;
    const goTo = (to, ms) => { if (reduce || !ms) { move = null; Object.assign(orbit, { r: to.r, az: to.az, el: to.el }); orbit.target.copy(to.target); place(); kick(); return; }
      move = { from: { target: orbit.target.clone(), r: orbit.r, az: orbit.az, el: orbit.el }, to, t0: performance.now(), ms }; kick(); };
    let current = "three";
    const preset = (p, ms) => { current = p === "fit" ? current : p; const [az, el] = p === "fit" ? [orbit.az, orbit.el] : PRESETS[p]; goTo(fitFor(az, el), ms === undefined ? MOVE_MS : ms); };
    for (const b of presetBtns) b.addEventListener("click", () => preset(b.dataset.preset));

    /* -- labels: the graph's serif, placed without overlap, nearest first */
    const segLabels = [];
    for (const [id, v_] of segVis) for (const c of v_.centres) if (!/_left$/.test(c.body)) segLabels.push({ id, at: c.at, el: h("span", { class: "blabel" }, U.human(id)) });
    labels.append(...segLabels.map((x) => x.el));
    function placeLabels() {
      const W = stage.clientWidth, H = stage.clientHeight, boxes = [];
      const items = segLabels.map((x) => { const p = x.at.clone().project(camera); return { x, sx: (p.x + 1) / 2 * W, sy: (1 - p.y) / 2 * H, z: p.z }; }).sort((a, b) => a.z - b.z);
      for (const it of items) {
        const w = it.x.el.offsetWidth || 60, hh = it.x.el.offsetHeight || 18, bx = [it.sx + 14, it.sy - hh / 2, w, hh];
        const free = it.z < 1 && bx[0] + w < W - 4 && bx[1] > 60 && bx[1] + hh < H - 4 && !boxes.some((b) => bx[0] < b[0] + b[2] + 3 && b[0] < bx[0] + bx[2] + 3 && bx[1] < b[1] + b[3] + 2 && b[1] < bx[1] + bx[3] + 2);
        it.x.el.style.visibility = free ? "visible" : "hidden";
        if (free) { boxes.push(bx); it.x.el.style.transform = `translate(${bx[0].toFixed(1)}px, ${bx[1].toFixed(1)}px)`; }
      }
    }

    /* -- the frame loop: the sky drifts at 15 redraws a second, the scene draws when something moves */
    let raf = 0, dirty = true, skyAt = -1, frames = 0;
    function kick() { dirty = true; if (!raf) raf = requestAnimationFrame(frame); }
    function frame(now) {
      raf = 0;
      if (!document.body.contains(cv)) return;
      if (document.hidden) return;
      const T = now / 1000, W = stage.clientWidth, H = stage.clientHeight;
      if (SK && (sky.dataset.w !== String(W) || sky.dataset.h !== String(H))) { SK.resize(W, H); sky.dataset.w = String(W); sky.dataset.h = String(H); skyAt = -1; }
      if (SK && (skyAt < 0 || (!reduce && T - skyAt >= SKY_EVERY_S))) { SK.draw(reduce ? 20 : T); skyAt = T; }
      if (move) {
        const f = Math.min(1, (now - move.t0) / move.ms), k = ease(f), a = move.from, b = move.to;
        orbit.target.lerpVectors(a.target, b.target, k); orbit.r = a.r + (b.r - a.r) * k; orbit.az = a.az + (b.az - a.az) * k; orbit.el = a.el + (b.el - a.el) * k;
        place(); dirty = true;
        if (f >= 1) move = null;
      }
      if (renderer && dirty) {
        const pr = renderer.getPixelRatio();
        if (cv.width !== Math.round(W * pr) || cv.height !== Math.round(H * pr)) { renderer.setSize(W, H, false); camera.aspect = W / Math.max(1, H); camera.updateProjectionMatrix(); }
        renderer.render(scn, camera); frames++;
        placeLabels();
        dirty = false;
      }
      if (move || (!reduce && SK && SK.gl)) raf = requestAnimationFrame(frame);
    }
    document.addEventListener("visibilitychange", () => { if (!document.hidden) kick(); });

    /* -- pointer and keys */
    const ray = new THREE.Raycaster();
    const hitAt = (ev) => {
      const rc = cv.getBoundingClientRect();
      ray.setFromCamera(new THREE.Vector2((ev.clientX - rc.left) / rc.width * 2 - 1, -((ev.clientY - rc.top) / rc.height) * 2 + 1), camera);
      const on = pickables.filter((o) => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; });
      const hits = ray.intersectObjects(on, false);
      return hits.length ? hits[0].object.userData.pick : null;
    };
    let drag = null;
    cv.addEventListener("pointerdown", (ev) => { cv.setPointerCapture(ev.pointerId); move = null; drag = { x: ev.clientX, y: ev.clientY, pan: ev.shiftKey || ev.button === 2, moved: false }; });
    cv.addEventListener("pointermove", (ev) => {
      if (!drag) { const hit = hitAt(ev); cv.style.cursor = hit ? "pointer" : "grab"; const rc = stage.getBoundingClientRect(); showTip(hit, ev.clientX - rc.left, ev.clientY - rc.top); return; }
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 2) drag.moved = true;
      drag.x = ev.clientX; drag.y = ev.clientY;
      if (drag.pan) { const k = orbit.r * 0.0013, right = new THREE.Vector3().subVectors(camera.position, orbit.target).cross(camera.up).normalize(); orbit.target.addScaledVector(right, dx * k).addScaledVector(camera.up, dy * k); }
      else { orbit.az -= dx * 0.008; orbit.el = Math.max(-1.55, Math.min(1.55, orbit.el + dy * 0.008)); }
      tip.hidden = true; place(); kick();
    });
    cv.addEventListener("pointerup", (ev) => { const was = drag; drag = null; if (was && !was.moved) { const hit = hitAt(ev); if (hit) location.hash = hrefOf(hit); } });
    cv.addEventListener("pointerleave", () => { tip.hidden = true; });
    cv.addEventListener("contextmenu", (ev) => ev.preventDefault());
    cv.addEventListener("wheel", (ev) => { ev.preventDefault(); move = null; orbit.r = Math.max(0.2, Math.min(20, orbit.r * Math.exp(ev.deltaY * 0.001))); place(); kick(); }, { passive: false });
    cv.addEventListener("keydown", (ev) => { const p = { 3: "three", f: "front", s: "side", t: "top", 0: "fit" }[ev.key]; if (p) { ev.preventDefault(); preset(p); } });
    if (window.ResizeObserver) new ResizeObserver(() => kick()).observe(stage);

    recolour();
    // the opening: from a wider front view, slowly round to three-quarter (reduced motion: straight there)
    const end = fitFor(...PRESETS.three);
    if (reduce) goTo(end, 0);
    else { Object.assign(orbit, { r: end.r * 1.35, az: 0.25, el: 0.08 }); orbit.target.copy(end.target); place(); goTo(end, OPEN_MS); }

    window.FreyjaBody = { // for the tests and the memo
      parts: () => partInfo.map((p) => { const b = new THREE.Box3().setFromObject(p.mesh, true); return { id: p.id, side: p.side, min: b.min.toArray(), max: b.max.toArray() }; }),
      counts: () => ({ stations: stationsDrawn, skinArcs, cutArcs, surfaces, hits: groups.hits.children.length, joints: allHinges.length, frames: frameCount, schematic: schematic.slice(),
        schematicLines: schematicLines.slice(), relabelled, shortEnds, pickables: pickables.length }),
      lights: () => Object.fromEntries([...segVis.keys()].map((id) => [id, lightOf(id)])),
      gems: () => Object.fromEntries([...segVis.keys()].map((id) => [id, gem(id)])),
      nimbus: () => Object.fromEntries([...segVis].map(([id, v_]) => [id, v_.shells.length ? (v_.shells[0].opacity > 0 ? "#" + v_.shells[0].color.getHexString() : null) : (v_.glows[0] && v_.glows[0].material.opacity > 0 ? "glow" : null)])),
      metal: () => ({ metalness: metal.metalness, roughness: metal.roughness, env: !!metal.envMap }),
      preset, renderer: () => !!renderer, reduce, frames: () => frames, moving: () => !!move, view: () => current,
      camera: () => ({ position: camera.position.toArray(), target: orbit.target.toArray(), az: orbit.az, el: orbit.el, r: orbit.r }),
      look: (target, r_, az, el) => { move = null; orbit.target.set(...target); orbit.r = r_; orbit.az = az; orbit.el = el; place(); kick(); },
      hrefs: () => pickables.map((o) => hrefOf(o.userData.pick)),
      nonFinite: () => { // memo 122: what drew three.js's "computed radius is NaN" console errors
        const bad = [];
        for (const [name, g] of Object.entries(groups)) g.traverse((o) => {
          const a = o.geometry && o.geometry.getAttribute && o.geometry.getAttribute("position");
          if (a && Array.from(a.array).some((x) => !Number.isFinite(x))) bad.push(name + ":" + o.type + ":" + (o.userData.pick ? o.userData.pick.id : o.parent && o.parent.type));
        });
        return bad;
      },
    };
  }

  window.FreyjaBodyPage = { render, outline, drawnSections, RAMP };
})();
