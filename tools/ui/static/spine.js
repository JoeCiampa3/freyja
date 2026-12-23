/*
 * The Spine pane (spine-model brief 1, T5): one spine posed two ways under the MakeHuman skin. Display and measurement only.
 *
 * - Human: every level T1/2 .. L5/S1 turns total x its rom.json whole-spine share about its disc centre; a total past what the ranges
 *   allow is refused with the model's message, never clipped (the human is then not drawn).
 * - Machine (memo 124's V1 column): T1 .. T8 one rigid block, T8/9 twists about the twist axis, T9/10 .. L5/S1 bend as round 3's own JS
 *   port of the solver gives (/api/ui/spine/solver.js, build_spring_model.SOLVER_JS verbatim) on spine_model.json's solver inputs for the
 *   chosen spring set (round 3's presets: none, the default and the brief's machine; stock; balanced; round 2's ring; memo 130b); a total
 *   past the stops is shown at the furthest total the column reaches, and the pane says so.
 * - Hips (memo 130d): off (the pelvis fixed, memo 130 to 130c, the default); the human rhythm (the forward slider is then the total trunk
 *   flexion against the thighs, split by spine_diff.json's sourced lumbopelvic rhythm into a hip angle, the same for both bodies, and a spine
 *   total each body takes); the machine matching the chest (the rhythm, plus the machine's extra hip that turns its thorax onto the human's).
 *   The pelvis turns about the hip axis and the legs stay: spine_skin.json's pelvis weight splits by the hips section's pelvis fraction, the
 *   femurs ride the legs. Forward and back bends only.
 * - Reset (the button, or the key 0 outside a form field): the pose upright and the camera behind; the key 9 (and its button) the same with
 *   the camera at her right side; what is shown stays.
 * - The skin: the workbench body mesh, linear blend skinning with spine_skin.json's one weight set for both; the heat map colours the
 *   machine's skin by its distance from the human's (0, 3, 10, 30, 100 mm); the back, waist and front numbers use spine_diff.json's regions.
 * - The bones: the fitted meshes from the gitignored folders (/api/ui/spine/bones), each riding its spine bone; the 6905 housing marker on
 *   the machine (upper parts on T8, the shaft on T9).
 * - three.js r160 as vendored (vendor/three.min.js), y up, mm: the model's own frame. Back, side, front and three-quarter cameras; drag to
 *   orbit, wheel to zoom.
 * render(main, route, live, kit) mounts into `main` and nothing else. window.FreyjaSpineView is the mounted view's handle, for the tests
 * and the memo's screenshots.
 */
(function () {
  "use strict";
  const D2R = Math.PI / 180;
  // mm -> colour [display]: grey to the 3 mm threshold, then yellow, orange, red and purple, so differences of tens of mm stay apart
  const HEAT = [[0, [0.85, 0.85, 0.82]], [3, [1.0, 0.86, 0.3]], [10, [0.96, 0.55, 0.15]], [30, [0.84, 0.15, 0.15]], [100, [0.42, 0.0, 0.45]]];
  const DISPLAY_MM = 3; // the brief's display threshold on the back

  let threeLoading = null, solverLoading = null;
  function loadScript(src, ready) {
    return new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = () => res(ready()); s.onerror = () => rej(new Error(src + " did not load")); document.head.append(s); });
  }
  function loadThree() { // relative: the page is served at /, so this is /vendor/three.min.js
    if (window.THREE) return Promise.resolve(window.THREE);
    if (!threeLoading) threeLoading = loadScript("vendor/three.min.js", () => window.THREE).catch((e) => { threeLoading = null; throw new Error("three.js did not load"); });
    return threeLoading;
  }
  function loadSolver() {
    if (window.FreyjaSpringSolver) return Promise.resolve(window.FreyjaSpringSolver);
    if (!solverLoading) solverLoading = loadScript("api/ui/spine/solver.js", () => window.FreyjaSpringSolver).catch((e) => { solverLoading = null; throw e; });
    return solverLoading;
  }

  /* ---------------------------------------------------------------- the model's maths (spine_model.py's, line for line) */
  const I4 = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  function mul(A, B) {
    const C = new Array(16).fill(0);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += A[4 * i + k] * B[4 * k + j]; C[4 * i + j] = s; }
    return C;
  }
  function rot(axis, deg) { // 3x3 row-major, right hand about the unit axis (Rodrigues)
    const n = Math.hypot(axis[0], axis[1], axis[2]), x = axis[0] / n, y = axis[1] / n, z = axis[2] / n, t = deg * D2R, c = Math.cos(t), s = Math.sin(t), C = 1 - c;
    return [c + x * x * C, x * y * C - z * s, x * z * C + y * s, y * x * C + z * s, c + y * y * C, y * z * C - x * s, z * x * C - y * s, z * y * C + x * s, c + z * z * C];
  }
  function mul3(A, B) { const C = new Array(9).fill(0); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) C[3 * i + j] += A[3 * i + k] * B[3 * k + j]; return C; }
  function about(p, R) { // 4x4: turn R about the point p
    const t = [p[0] - (R[0] * p[0] + R[1] * p[1] + R[2] * p[2]), p[1] - (R[3] * p[0] + R[4] * p[1] + R[5] * p[2]), p[2] - (R[6] * p[0] + R[7] * p[1] + R[8] * p[2])];
    return [R[0], R[1], R[2], t[0], R[3], R[4], R[5], t[1], R[6], R[7], R[8], t[2], 0, 0, 0, 1];
  }
  function levelTurn(f, fe, lb, ar) { return mul3(mul3(rot(f.ml.map((v) => -v), fe), rot(f.ap, lb)), rot(f.n, ar)); }
  function apply(X, p) { return [X[0] * p[0] + X[1] * p[1] + X[2] * p[2] + X[3], X[4] * p[0] + X[5] * p[1] + X[6] * p[2] + X[7], X[8] * p[0] + X[9] * p[1] + X[10] * p[2] + X[11]]; }
  function chain(M, joints) { // {bone: 4x4}, the pelvis fixed, from the bottom level up: X(upper) = X(lower) T(level)
    const X = { [M.base]: I4() };
    for (let i = M.levels.length - 1; i >= 0; i--) { const L = M.levels[i]; X[L.upper] = mul(X[L.lower], joints[L.name] || I4()); }
    return X;
  }
  function humanAngles(M, total) { // {angles} or {refused}
    const lim = M.human.limits_deg, out = {};
    for (const L of M.levels) out[L.name] = { fe: 0, lb: 0, ar: 0 };
    for (const ax of ["fe", "lb", "ar"]) {
      const t = +(total[ax] || 0);
      if (!t) continue;
      const key = ax === "fe" ? (t > 0 ? "flex" : "ext") : ax, word = { flex: "forward", ext: "back", lb: "side", ar: "twist" }[key], l = lim[key];
      if (Math.abs(t) > l.largest_total) return { refused: "human: " + word + " " + Math.abs(t).toFixed(2) + " deg is past what the in-vivo ranges allow: their sum is " + l.sum_of_ranges.toFixed(2) + " deg, and with rom.json's rounded shares the largest total that keeps every level inside its range is " + l.largest_total.toFixed(4) + " deg (" + l.limiting_level + "); refused, not clipped" };
      for (const L of M.levels) out[L.name][ax] = t * L.human.shares[key];
    }
    return { angles: out };
  }
  function humanPose(M, ang) {
    const j = {};
    for (const L of M.levels) { const a = ang[L.name]; j[L.name] = about(L.centre_mm, levelTurn(L.frame, a.fe, a.lb, a.ar)); }
    return chain(M, j);
  }
  function machinePose(M, ang) {
    const j = {}, tw = M.machine.twist;
    for (const L of M.levels) {
      const a = ang[L.name];
      if (L.machine.kind === "pivot") j[L.name] = about(L.machine.pivot_mm, levelTurn(L.frame, a.fe, a.lb, 0));
      else if (L.machine.kind === "twist") j[L.name] = about(tw.axis_point_mm, rot(tw.axis_dir, a.ar));
    }
    return chain(M, j);
  }
  const UNITS = new WeakMap(); // the solver's units per spring set (round 3's preset, its spring set as the 2D page builds it)
  function machineAngles(M, S, total, loads, springs) { // the solver per axis with a spring set; the twist at T8/9; {angles, info} or {refused}
    const sol = M.machine.solver, set = sol.sets[springs || sol.default], out = {}, info = {};
    if (!set) return { refused: "machine: no spring set " + springs };
    if (!UNITS.has(set)) UNITS.set(set, S.unitsFromSet(set.spring_set, sol.names));
    const units = UNITS.get(set);
    for (const L of M.levels) out[L.name] = { fe: 0, lb: 0, ar: 0 };
    for (const [ax, sax] of [["fe", "fe"], ["lb", "lat"]]) {
      const d = Object.assign({}, set.axes[sax], { names: sol.names, locked: null });
      const col = new S.SpringColumn(d, units[sax]);
      const Mv = (loads && loads[ax]) || new Array(sol.names.length).fill(0);
      const q = col.xForTotalSafe(Mv, (+(total[ax] || 0)) * D2R);
      info[ax] = { reachable: q.reachable, reach_deg: q.reach === null ? null : q.reach / D2R, x_mm: q.r.x };
      sol.names.forEach((nm, i) => { out[nm][ax] = q.r.th[i] / D2R; });
    }
    const t = +(total.ar || 0), rng = M.machine.twist.range_each_way_deg;
    if (Math.abs(t) > rng) return { refused: "machine: twist " + Math.abs(t).toFixed(2) + " deg is past the T8/9 joint's range (" + rng.toFixed(1) + " deg each way); refused, not clipped" };
    out[M.machine.twist.level].ar = t;
    return { angles: out, info };
  }
  function boneList(M) { return M.vertebrae.map((v) => v.name).concat([M.base]); }
  /* the hips (memo 130d; spine_hips.py's rules, line for line): the pelvis turns about the hip axis, the legs stay */
  const LEGS = "legs";
  function hipFromDoc(d, T) { // the hip flexion (deg) for a total trunk flexion T, from the rhythm as spine_diff.json carries it
    if (T >= 0) {
      const kT = d.forward.knots_trunk_deg, kH = d.forward.knots_hip_deg, n = kT.length;
      if (T > kT[n - 1]) return kH[n - 1] + (T - kT[n - 1]) * d.forward.beyond_slope;
      for (let i = 1; i < n; i++) if (T <= kT[i]) return kH[i - 1] + (kH[i] - kH[i - 1]) * (T - kT[i - 1]) / (kT[i] - kT[i - 1]);
    }
    const [a, b, c] = d.backward.quadratic_lumbar_on_hip, x0 = d.backward.fit_from_hip_deg, e = -T, e0 = x0 + a * x0 * x0 + b * x0 + c;
    if (e <= e0) return -e * x0 / e0;
    const p = 1 + b;
    return -(-p + Math.sqrt(p * p - 4 * a * (c - e))) / (2 * a);
  }
  function hipTurn(axis, H) { return about(axis.point_mm, rot(axis.direction.map((v) => -v), H)); }
  function withHips(X, Xh) { const out = {}; for (const [k, v] of Object.entries(X)) out[k] = mul(Xh, v); out[LEGS] = I4(); return out; }
  function chestTurn(Vm, Vh, thorax) { // the extra hip flexion that turns the machine's thorax onto the human's (sagittal least squares)
    let mx = 0, my = 0, hx = 0, hy = 0; const n = thorax.length;
    for (const v of thorax) { mx += Vm[3 * v]; my += Vm[3 * v + 1]; hx += Vh[3 * v]; hy += Vh[3 * v + 1]; }
    mx /= n; my /= n; hx /= n; hy /= n;
    let s = 0, c = 0;
    for (const v of thorax) { const a = Vm[3 * v] - mx, b = Vm[3 * v + 1] - my, p = Vh[3 * v] - hx, q = Vh[3 * v + 1] - hy; s += a * q - b * p; c += a * p + b * q; }
    return -Math.atan2(s, c) / D2R;
  }
  function chestOffset(Vm, Vh, thorax) {
    const d = [0, 0, 0];
    for (const v of thorax) for (let j = 0; j < 3; j++) d[j] += Vh[3 * v + j] - Vm[3 * v + j];
    return Math.hypot(...d) / thorax.length;
  }
  function skinInto(out, rest, skin, X, bones, split) { // linear blend skinning, float64 sums into a Float32Array; split: the hip's
    // {pel: the pelvis bone's index, f: per vertex the pelvis share of its pelvis weight}, the rest of that weight on the fixed legs
    const k = skin.influences, idx = skin.skin_index, w = skin.skin_weight, Xs = bones.map((b) => X[b]), n = rest.length / 3;
    const G = split ? X[LEGS] : null;
    for (let v = 0; v < n; v++) {
      const x = rest[3 * v], y = rest[3 * v + 1], z = rest[3 * v + 2];
      let px = 0, py = 0, pz = 0;
      for (let j = 0; j < k; j++) {
        let ww = w[k * v + j]; if (!ww) continue;
        const b = idx[k * v + j], A = Xs[b];
        if (split && b === split.pel) {
          const f = split.f[v], wl = ww * (1 - f);
          ww *= f;
          if (wl) { px += wl * (G[0] * x + G[1] * y + G[2] * z + G[3]); py += wl * (G[4] * x + G[5] * y + G[6] * z + G[7]); pz += wl * (G[8] * x + G[9] * y + G[10] * z + G[11]); }
          if (!ww) continue;
        }
        px += ww * (A[0] * x + A[1] * y + A[2] * z + A[3]); py += ww * (A[4] * x + A[5] * y + A[6] * z + A[7]); pz += ww * (A[8] * x + A[9] * y + A[10] * z + A[11]);
      }
      out[3 * v] = px; out[3 * v + 1] = py; out[3 * v + 2] = pz;
    }
    return out;
  }
  function regionStats(A, B, regions) {
    const out = {};
    for (const [name, ids] of Object.entries(regions || {})) {
      const d = ids.map((v) => Math.hypot(A[3 * v] - B[3 * v], A[3 * v + 1] - B[3 * v + 1], A[3 * v + 2] - B[3 * v + 2])).sort((a, b) => a - b);
      const p = (q) => { if (!d.length) return 0; const r = q * (d.length - 1), lo = Math.floor(r), hi = Math.ceil(r); return d[lo] + (d[hi] - d[lo]) * (r - lo); };
      out[name] = { max_mm: d.length ? d[d.length - 1] : 0, p95_mm: p(0.95), vertices: d.length };
    }
    return out;
  }
  function heat(mm) {
    for (let i = 1; i < HEAT.length; i++) if (mm <= HEAT[i][0]) { const [a, ca] = HEAT[i - 1], [b, cb] = HEAT[i], t = (mm - a) / (b - a); return ca.map((c, j) => c + (cb[j] - c) * t); }
    return HEAT[HEAT.length - 1][1];
  }
  const MATH = { mul, rot, about, levelTurn, apply, chain, humanAngles, humanPose, machinePose, machineAngles, skinInto, regionStats, boneList,
    hipFromDoc, hipTurn, withHips, chestTurn, chestOffset };

  /* ---------------------------------------------------------------- the pane */
  async function render(main, r, live, U) {
    const { h, add, api } = U;
    const banners = h("div", { class: "spine-banners" });
    const side = h("div", { class: "spine-side" });
    const viewer = h("div", { class: "spine-viewer" });
    const readout = h("div", { class: "spine-readout small" });
    add(main, U.section("sec-pane sec-spine", U.pageHead("Spine", "the human spine and the V1 column with round 3's spring sets, under the skin"),
      h("div", { class: "spine-body" }, side, h("div", { class: "spine-right" }, banners, viewer, readout))));
    const note = (text, info) => add(banners, U.banner(text, info));
    const view = { ready: false, state: null, last: null, errors: [] };
    window.FreyjaSpineView = view;

    const [doc, bonesR] = await Promise.all([api("/api/ui/spine/model"), api("/api/ui/spine/bones")]);
    if (!live()) return;
    if (!doc.ok || !doc.body) { note("The spine model did not load: " + ((doc.body && doc.body.error) || doc.status)); return; }
    const Dm = doc.body, M = Dm.model, SK = Dm.skin, DF = Dm.diff;
    for (const [k, s] of Object.entries(Dm.stale || {})) {
      if (s.moved.length) note(Dm.paths[k] + " is stale: " + s.moved.join(", ") + " moved since it was built (run fy skeleton " + (k === "diff" ? "spine-diff" : "spine-model") + ").");
      if (s.absent.length) note(Dm.paths[k] + ": " + s.absent.length + " input" + (s.absent.length === 1 ? " is" : "s are") + " absent here and cannot be checked (" + s.absent.slice(0, 3).join(", ") + (s.absent.length > 3 ? " …" : "") + ").", true);
    }
    if (!SK) note("No spine skin (data/skeleton/spine_skin.json): run fy skeleton spine-model. The skin is not drawn.");
    if (!DF) note("No pose table (data/skeleton/spine_diff.json): run fy skeleton spine-diff. The load cases and the region numbers are missing.", true);
    const BN = bonesR.ok && bonesR.body ? bonesR.body : { bones: [], missing: ["(the bones did not load)"] };
    if (BN.missing.length) note("Fitted bones not found here (gitignored, regenerate as data/skeleton/ATTRIBUTION.md says): " + BN.missing.join(", ") + ". Those bones are not drawn.", true);
    let S, THREE;
    try { [S, THREE] = await Promise.all([loadSolver(), loadThree()]); } catch (e) { if (live()) note(e.message + ": the spine cannot be drawn."); return; }
    if (!live()) return;

    /* -- state and controls */
    const lim = M.human.limits_deg, tw = M.machine.twist.range_each_way_deg;
    const sol = M.machine.solver;
    const HP = DF && DF.hips ? DF.hips : null;
    const st = { fe: 0, lb: 0, ar: 0, loads: null, poseName: "upright", show: "both", skin: true, bones: true, heat: false, cam: "back", springs: sol.default, hips: HP ? HP.settings.default : "off" };
    const split = HP ? { pel: boneList(M).indexOf(M.base), f: new Float64Array(Dm.body.vertices.length / 3) } : null;
    if (HP) HP.skin.pelvis_fraction.vertices.forEach((v, i) => { split.f[v] = HP.skin.pelvis_fraction.fraction[i]; });
    const START = { fe: 0, lb: 0, ar: 0, loads: null, poseName: "upright", cam: "back" }; // what reset puts back; the display choices stay
    view.state = st;
    const poses = DF ? DF.poses : [];
    const sel = h("select", { class: "spine-pose", "aria-label": "Load case" }, h("option", { value: "" }, "none: the drive alone"),
      poses.map((p, i) => h("option", { value: String(i) }, p.name)));
    const slider = (key, label, lo, hi) => {
      const inp = h("input", { type: "range", min: lo, max: hi, step: 0.1, value: 0, "aria-label": label, "data-axis": key });
      const num = h("span", { class: "mono spine-val" }, "0.0");
      inp.addEventListener("input", () => { st[key] = +inp.value; st.loads = null; st.poseName = null; sel.value = ""; update(); });
      return { key, inp, num, row: h("label", { class: "spine-slider" }, h("span", null, label), inp, num) };
    };
    const sliders = [slider("fe", "Forward (+) / back (−), deg", -Math.ceil(lim.ext.sum_of_ranges), Math.ceil(lim.flex.sum_of_ranges)),
      slider("lb", "Side: right (+) / left (−), deg", -Math.ceil(lim.lb.sum_of_ranges), Math.ceil(lim.lb.sum_of_ranges)),
      slider("ar", "Twist: left (+) / right (−), deg", -tw, tw)];
    // a hold with the hips on: its total trunk flexion is its own lean (the hips section's holds_lean_deg), not memo 130's spine total
    const poseFe = (p) => (st.hips !== "off" && HP && p.loads && HP.holds_lean_deg[p.name] !== undefined ? HP.holds_lean_deg[p.name] : p.total_deg.fe);
    sel.addEventListener("change", () => {
      const p = poses[+sel.value];
      if (!p) { st.loads = null; st.poseName = null; } else { st.fe = poseFe(p); st.lb = p.total_deg.lb; st.ar = p.total_deg.ar; st.loads = p.loads; st.poseName = p.name; }
      update();
    });
    const radio = (name, opts, key) => h("div", { class: "spine-seg", role: "radiogroup", "aria-label": name, "data-key": key }, opts.map(([v, t, title]) => {
      const b = h("button", { type: "button", "data-v": v, "aria-pressed": String(st[key] === v), title: title || null }, t);
      b.addEventListener("click", () => { st[key] = v; if (key === "hips") rePose(); update(); });
      return b;
    }));
    const toggle = (key, label) => { const c = h("input", { type: "checkbox", "data-toggle": key }); c.checked = st[key]; c.addEventListener("change", () => { st[key] = c.checked; update(); }); return h("label", { class: "spine-toggle" }, c, " " + label); };
    const SHORT = { off: "None", stock: "Stock", couple: "Balanced", ring: "Ring" };
    const resetBtn = h("button", { type: "button", class: "spine-reset", "data-action": "reset", title: "The pose upright and the camera behind (key 0); what is shown stays" }, "Reset pose (0)");
    resetBtn.addEventListener("click", () => reset());
    const sideBtn = h("button", { type: "button", class: "spine-reset", "data-action": "reset-side", title: "The pose upright and the camera at her right side (key 9); what is shown stays" }, "Upright, side view (9)");
    sideBtn.addEventListener("click", () => reset("side"));
    const HSHORT = { off: "Off", rhythm: "Human rhythm", chest: "Matches chest" };
    add(side, h("h3", null, "Pose"), sliders.map((s) => s.row), h("label", { class: "spine-slider" }, h("span", null, "Load case"), sel), h("div", { class: "spine-resets" }, resetBtn, sideBtn),
      HP ? [h("h3", null, "Hips"), radio("Hips", HP.settings.order.map((k) => [k, HSHORT[k] || k, HP.settings.labels[k]]), "hips")] : null,
      h("h3", null, "Machine springs"), radio("Springs", sol.order.map((k) => [k, SHORT[k] || k, sol.sets[k].label]), "springs"),
      h("h3", null, "Show"), radio("Variant", [["human", "Human"], ["machine", "Machine"], ["both", "Both"]], "show"),
      toggle("skin", "Skin"), toggle("bones", "Bones"), toggle("heat", "Skin difference (heat map)"),
      h("h3", null, "View"), radio("Camera", [["back", "Back"], ["side", "Side"], ["front", "Front"], ["three", "¾"]], "cam"),
      h("div", { class: "spine-legend small" }, h("span", null, "machine − human: "), HEAT.map(([mm, c]) => h("span", { class: "spine-chip", style: "background:rgb(" + c.map((x) => Math.round(255 * x)).join(",") + ");color:" + (c[0] + c[1] + c[2] < 1.5 ? "#fff" : "#222") }, mm + " mm"))),
      h("p", { class: "muted small spine-keys" }, "Keys: 0 upright, camera behind; 9 upright, camera at her right side (not in a form field)."),
      h("p", { class: "muted small" }, "Display and measurement only: nothing here is in freyja.xml or a load."));

    /* -- the scene */
    const W = Math.max(400, viewer.clientWidth || 900), H = Math.max(400, viewer.clientHeight || 720);
    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setSize(W, H); renderer.setPixelRatio(1);
    add(viewer, renderer.domElement);
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0xf4f4f1);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a80, 0.9));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-800, 1600, 600); scene.add(sun);
    const back = new THREE.DirectionalLight(0xffffff, 0.8); back.position.set(-1500, 900, -600); scene.add(back);
    const camera = new THREE.PerspectiveCamera(28, W / H, 10, 20000);
    const rest = Float64Array.from(Dm.body.vertices), nV = rest.length / 3;
    const bones = boneList(M);
    const target = new THREE.Vector3(60, 1130, 0); // the trunk, from the thighs to the head, bent or not
    let orbit = { az: Math.PI, el: 0.05, dist: 2800 };
    const CAMS = { back: Math.PI, side: Math.PI / 2, front: 0, three: Math.PI * 0.75 };
    function placeCamera() {
      camera.position.set(target.x + orbit.dist * Math.cos(orbit.el) * Math.cos(orbit.az), target.y + orbit.dist * Math.sin(orbit.el), target.z + orbit.dist * Math.cos(orbit.el) * Math.sin(orbit.az));
      camera.lookAt(target);
    }
    // the camera azimuth: 0 = in front of the person (+x), pi/2 = at her right (+z), pi = behind her
    function skinMesh(colour) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(rest.length), 3));
      g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(rest.length).fill(1), 3));
      g.setIndex(Dm.body.triangles);
      const m = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.75, transparent: true, opacity: 0.5, depthWrite: false, side: THREE.DoubleSide });
      const mesh = new THREE.Mesh(g, m); mesh.renderOrder = 2; scene.add(mesh);
      return mesh;
    }
    const skinH = SK ? skinMesh(0xe0b48f) : null, skinM = SK ? skinMesh(0x9fb8d8) : null;
    const boneMeshes = { human: [], machine: [] };
    const boneMat = { human: new THREE.MeshStandardMaterial({ color: 0xe9dcc3, roughness: 0.6 }),
      machine: new THREE.MeshStandardMaterial({ color: 0x257de0, roughness: 0.5, transparent: true, opacity: 0.45, depthWrite: false }) };
    for (const b of BN.bones) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(Float32Array.from(b.vertices), 3)); g.setIndex(b.triangles); g.computeVertexNormals();
      for (const v of ["human", "machine"]) { const m = new THREE.Mesh(g, boneMat[v]); m.matrixAutoUpdate = false; m.userData = { rides: b.rides, kind: b.kind }; scene.add(m); boneMeshes[v].push(m); }
    }
    const marker = [];
    const MK = DF && DF.housing && DF.housing.marker;
    if (MK) {
      const u = new THREE.Vector3(...MK.u).normalize(), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), u);
      const mat = new THREE.MeshStandardMaterial({ color: 0x2a9d3a, roughness: 0.4, transparent: true, opacity: 0.8 });
      for (const p of MK.parts) {
        const g = new THREE.CylinderGeometry(p.r_out, p.r_out, p.s1 - p.s0, 48, 1, false);
        const m = new THREE.Mesh(g, mat);
        const base = new THREE.Matrix4().compose(new THREE.Vector3(...MK.O).addScaledVector(u, (p.s0 + p.s1) / 2), q, new THREE.Vector3(1, 1, 1));
        m.matrixAutoUpdate = false; m.userData = { base, rides: p.piece === "upper" ? MK.upper : MK.lower, part: p.name }; scene.add(m); marker.push(m);
      }
    }
    const m4 = (X) => new THREE.Matrix4().set(...X);

    /* -- orbit */
    let drag = null;
    renderer.domElement.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY, orbit.az, orbit.el]; renderer.domElement.setPointerCapture(e.pointerId); });
    renderer.domElement.addEventListener("pointermove", (e) => { if (!drag) return; orbit.az = drag[2] + (e.clientX - drag[0]) * 0.01; orbit.el = Math.max(-1.2, Math.min(1.2, drag[3] + (e.clientY - drag[1]) * 0.01)); draw(); });
    renderer.domElement.addEventListener("pointerup", () => { drag = null; });
    renderer.domElement.addEventListener("wheel", (e) => { e.preventDefault(); orbit.dist = Math.max(400, Math.min(6000, orbit.dist * (e.deltaY > 0 ? 1.1 : 0.9))); draw(); }, { passive: false });

    let lastCam = null;
    function draw() { placeCamera(); renderer.render(scene, camera); }
    function update() {
      for (const s of sliders) { s.inp.value = st[s.key]; s.num.textContent = (+st[s.key]).toFixed(1); }
      for (const b of side.querySelectorAll(".spine-seg button")) b.setAttribute("aria-pressed", String(st[b.parentNode.dataset.key] === b.dataset.v));
      if (st.cam !== lastCam) { orbit = { az: CAMS[st.cam], el: st.cam === "three" ? 0.25 : 0.05, dist: 2800 }; lastCam = st.cam; }
      const total = { fe: st.fe, lb: st.lb, ar: st.ar };
      // the hips: the forward slider is the total trunk flexion; the hip takes the rhythm's share and each spine the rest
      const hipsOn = !!(HP && st.hips !== "off"), sagittal = !st.lb && !st.ar;
      const hip = hipsOn && sagittal ? hipFromDoc(HP.rhythm, st.fe) : 0;
      const spineTotal = { fe: st.fe - hip, lb: st.lb, ar: st.ar };
      const hum = humanAngles(M, spineTotal), mach = machineAngles(M, S, spineTotal, st.loads, st.springs);
      const sp = hipsOn ? split : null, Xh0 = HP ? hipTurn(HP.axis, hip) : I4();
      const Xh = hum.angles ? withHips(humanPose(M, hum.angles), Xh0) : null, Xm0 = mach.angles ? machinePose(M, mach.angles) : null;
      let extra = 0, Xm = Xm0 ? withHips(Xm0, Xh0) : null;
      const showH = st.show !== "machine" && Xh, showM = st.show !== "human" && Xm;
      let Vh = null, Vm = null, chest = null;
      if (SK) {
        if (Xh) Vh = skinInto(skinH.geometry.attributes.position.array, rest, SK, Xh, bones, sp);
        if (Xm && Vh && hipsOn && st.hips === "chest" && sagittal) {
          const tmp = new Float64Array(rest.length); // stepped as spine_hips.py does: until a step is below 1e-6 deg, at most 8 steps
          for (let i = 0; i < 8; i++) {
            const step = chestTurn(skinInto(tmp, rest, SK, Xm, bones, sp), Vh, HP.skin.thorax_vertices);
            extra += step; Xm = withHips(Xm0, hipTurn(HP.axis, hip + extra));
            if (Math.abs(step) < 1e-6) break;
          }
        }
        if (Xm) Vm = skinInto(skinM.geometry.attributes.position.array, rest, SK, Xm, bones, sp);
        if (Vh && Vm && HP) chest = { turn_deg: chestTurn(Vm, Vh, HP.skin.thorax_vertices), offset_mm: chestOffset(Vm, Vh, HP.skin.thorax_vertices) };
        for (const m of [skinH, skinM]) { m.geometry.attributes.position.needsUpdate = true; m.geometry.computeVertexNormals(); }
        const col = skinM.geometry.attributes.color.array;
        if (st.heat && Vh && Vm) for (let v = 0; v < nV; v++) { const c = heat(Math.hypot(Vm[3 * v] - Vh[3 * v], Vm[3 * v + 1] - Vh[3 * v + 1], Vm[3 * v + 2] - Vh[3 * v + 2])); col[3 * v] = c[0]; col[3 * v + 1] = c[1]; col[3 * v + 2] = c[2]; }
        else col.fill(1);
        skinM.geometry.attributes.color.needsUpdate = true;
        skinM.material.vertexColors = !!(st.heat && Vh && Vm); skinM.material.color.set(st.heat && Vh && Vm ? 0xffffff : 0x9fb8d8); skinM.material.needsUpdate = true;
        skinM.material.opacity = st.heat ? (st.bones ? 0.8 : 1.0) : (st.show === "both" ? 0.35 : 0.55);
        skinH.material.opacity = st.show === "both" ? 0.3 : 0.55;
        for (const m of [skinH, skinM]) { const solid = m.material.opacity >= 1; m.material.transparent = !solid; m.material.depthWrite = solid; m.renderOrder = solid ? 0 : 2; }
        skinH.visible = !!(st.skin && showH && !(st.heat && st.show === "both"));
        skinM.visible = !!(st.skin && showM) || !!(st.skin && st.heat && Vh && Vm);
      }
      boneMat.machine.opacity = st.show === "both" ? 0.45 : 1.0; boneMat.machine.transparent = st.show === "both"; boneMat.machine.depthWrite = st.show !== "both"; boneMat.machine.needsUpdate = true;
      for (const [v, X, on] of [["human", Xh, showH], ["machine", Xm, showM]]) for (const m of boneMeshes[v]) { m.visible = !!(st.bones && on); if (X) m.matrix.copy(m4(X[m.userData.rides])); }
      for (const m of marker) { m.visible = !!(st.bones && showM); if (Xm) m.matrix.copy(m4(Xm[m.userData.rides]).multiply(m.userData.base)); }
      draw();
      const stats = DF && Vh && Vm ? regionStats(Vm, Vh, DF.regions_vertices) : null;
      const hips = { setting: st.hips, on: hipsOn, sagittal, trunk_deg: st.fe, hip_deg: hip, extra_hip_deg: extra, machine_hip_deg: hip + extra,
        spine_total_deg: spineTotal.fe, machine_spine_deg: mach.angles ? M.levels.reduce((a, L) => a + mach.angles[L.name].fe, 0) : null, chest,
        extrapolated: hipsOn && sagittal && (st.fe > HP.rhythm.measured_to_deg.forward + 1e-9 || st.fe < HP.rhythm.measured_to_deg.backward - 1e-9) };
      view.last = { total, hips, springs: st.springs, human: hum, machine: mach, stats, Xh, Xm, Vh: Vh ? Array.from(Vh) : null, Vm: Vm ? Array.from(Vm) : null, drawn: { skinH: !!(skinH && skinH.visible), skinM: !!(skinM && skinM.visible), bones: boneMeshes.human.length } };
      readout.replaceChildren(...summary(hum, mach, stats, hips));
      for (const s of sliders) if (s.key === "fe") s.row.firstChild.textContent = hipsOn ? "Trunk flexion against the thighs (+) / back (−), deg" : "Forward (+) / back (−), deg";
    }
    function summary(hum, mach, stats, hips) {
      const out = [];
      const pr = (x) => (x === null || x === undefined ? "–" : x.toFixed(1));
      out.push(h("p", null, "Machine springs: " + sol.sets[st.springs].label + "."));
      if (hips.on && !hips.sagittal) out.push(h("p", { class: "spine-warn" }, "Hips: forward and back bends only; with a side bend or a twist the hip stays at 0 and the spine takes it all."));
      if (hips.on && hips.sagittal) {
        out.push(h("p", { "data-hips": hips.setting }, "Hips (" + HP.settings.labels[hips.setting] + "): trunk " + pr(hips.trunk_deg) + " deg = hip " + pr(hips.hip_deg) + " + spine " + pr(hips.spine_total_deg) + " deg (human" + (hips.machine_spine_deg !== null && Math.abs(hips.machine_spine_deg - hips.spine_total_deg) > 0.05 ? "; the machine's spine " + pr(hips.machine_spine_deg) : "; the machine's spine the same") + ")."
          + (hips.setting === "chest" ? " The machine's pelvis takes " + (hips.extra_hip_deg >= 0 ? "an extra " : "") + pr(hips.extra_hip_deg) + " deg (hip " + pr(hips.machine_hip_deg) + " deg) to turn its chest as the human's" + (hips.chest ? "; the chests' centres are then " + pr(hips.chest.offset_mm) + " mm apart." : ".") : "")
          + (hips.setting === "rhythm" && hips.chest ? " The machine's chest is turned " + pr(-hips.chest.turn_deg) + " deg further forward than the human's, its centre " + pr(hips.chest.offset_mm) + " mm away." : "")));
        if (hips.extrapolated) out.push(h("p", { class: "spine-warn" }, "Past what the rhythm's source measured (" + pr(HP.rhythm.measured_to_deg.backward) + " to " + pr(HP.rhythm.measured_to_deg.forward) + " deg): the rhythm is extrapolated."));
      }
      if (hum.refused) out.push(h("p", { class: "spine-bad" }, hum.refused + ". The human is not drawn."));
      if (mach.refused) out.push(h("p", { class: "spine-bad" }, mach.refused + ". The machine is not drawn."));
      if (mach.info) for (const [ax, word] of [["fe", "forward/back"], ["lb", "side"]]) {
        const i = mach.info[ax];
        if (!i.reachable) out.push(h("p", { class: "spine-warn" }, "The machine cannot reach the " + word + " bend asked for (" + pr(ax === "fe" ? hips.spine_total_deg : st.lb) + " deg" + (ax === "fe" && hips.on && hips.sagittal ? " of spine" : "") + "): its stops end it at " + pr(i.reach_deg) + " deg. It is shown at that limit."));
      }
      if (stats) {
        const b = stats.back, over = b.max_mm > DISPLAY_MM;
        out.push(h("p", { class: over ? "spine-warn" : "" }, "Skin, machine against human: back max " + pr(b.max_mm) + " mm (p95 " + pr(b.p95_mm) + "), waist max " + pr(stats.waist.max_mm) + ", front max " + pr(stats.front.max_mm) + " mm" + (over ? ": over the 3 mm display threshold on the back." : ".")));
      }
      const hrow = hips.on && HP && st.poseName ? HP.poses.find((p) => p.name === st.poseName) : null;
      if (hrow) {
        const r = hrow.settings[hips.setting], b = r.bodies[st.springs], surf = Math.max(b.surface.machine_to_human.back.max_mm, b.surface.human_to_machine.back.max_mm);
        out.push(h("p", { class: "muted" }, "Pose table, hips (spine_diff.json): " + hrow.name + ", hip " + pr(b.hip_deg) + " deg, back max " + pr(b.skin.back.max_mm) + " mm (surface " + pr(surf) + "), side silhouette gap " + pr(b.silhouette.side.gap_mm) + " mm, chests " + pr(b.chest.offset_mm) + " mm apart."));
      }
      const row = !hips.on && DF && st.poseName ? DF.poses.find((p) => p.name === st.poseName) : null;
      const blk = row && (st.springs === sol.default ? row : (row.springs || {})[st.springs]);
      if (blk) out.push(h("p", { class: "muted" }, "Pose table (" + DF.poses.length + " poses, spine_diff.json): " + row.name + ", back max " + pr(blk.difference.skin.back.max_mm) + " mm, chest top " + pr(blk.difference.chest_top_mm) + " mm, spinous step at T8/9 " + pr(blk.machine.spinous_step_t8_t9_mm) + " mm."));
      const lv = M.levels.map((L) => L.name);
      const angle = (a, L, ax) => (a && a.angles ? a.angles[L][ax].toFixed(2) : "–");
      out.push(h("table", { class: "spine-angles" }, h("thead", null, h("tr", null, h("th", null, "level"), ["fe", "lb", "ar"].map((ax) => [h("th", null, "human " + ax), h("th", null, "machine " + ax)]))),
        h("tbody", null, lv.map((L) => h("tr", { "data-level": L }, h("td", { class: "mono" }, L), ["fe", "lb", "ar"].map((ax) => [h("td", { class: "mono" }, angle(hum, L, ax)), h("td", { class: "mono" }, angle(mach, L, ax))]))))));
      return out;
    }
    view.set = (total, loads, name) => { st.fe = +(total.fe || 0); st.lb = +(total.lb || 0); st.ar = +(total.ar || 0); st.loads = loads || null; st.poseName = name || null; sel.value = name ? String(poses.findIndex((p) => p.name === name)) : ""; update(); };
    view.show = (o) => { Object.assign(st, o); update(); };
    function reset(cam) { Object.assign(st, START, cam ? { cam } : {}); sel.value = ""; lastCam = null; update(); }
    function rePose() { const p = st.poseName ? poses.find((x) => x.name === st.poseName) : null; if (p && p.loads) st.fe = poseFe(p); }
    view.reset = reset;
    view.camera = () => ({ az: orbit.az, el: orbit.el, dist: orbit.dist });
    const typing = (el) => el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable);
    const onKey = (ev) => { // a page key that removes itself once the pane is gone
      if (!live()) { document.removeEventListener("keydown", onKey); return; }
      if ((ev.key !== "0" && ev.key !== "9") || ev.ctrlKey || ev.metaKey || ev.altKey || ev.defaultPrevented || typing(ev.target)) return;
      ev.preventDefault(); reset(ev.key === "9" ? "side" : null);
    };
    document.addEventListener("keydown", onKey);
    view.canvas = renderer.domElement;
    update();
    view.ready = true;
  }

  window.FreyjaSpine = { render, MATH };
})();
