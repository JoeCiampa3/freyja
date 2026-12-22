/*
 * The sim pane (docs/briefs/architecture/workbench-brief1.md, T8): a recorded run replayed on the model, with its traces on one cursor.
 *
 * - The runs: every run in sim/runs/ with a raw.npz, newest first, from its summary.json (scenario, outcome, duration); the ones without a
 *   raw.npz are named, not hidden. /api/ui/sim/* (tools/ui/simview.py) serves them; the server reads raw.npz with numpy only.
 * - The gait replays (body mesh brief 1, T6): each sim/gait/<record>/replay/<stem>.npz that `fy gait replay` wrote, listed below the runs and
 *   marked "gait replay: kinematics only, no contact forces"; opened, the pane says so in a banner and plays it round and round.
 * - The poses: the server sends every stride-th recorded frame (never an interpolated one) at about 60 Hz, and the pane says so ("shown at
 *   62.5 Hz from 500 Hz"). MuJoCo's own WebAssembly build (static/posing.js, in its worker) runs forward kinematics on each frame's qpos,
 *   built on the model's qpos0 with each recorded column placed by its name (sim/scripts/simrun.py's qpos_names rule). A run recorded
 *   before T7 has no qpos: its joints move and its root stays at the model's initial pose, under a banner that says so (G-B6).
 * - The view: three.js (r160, loaded on demand from its one home), z up, metres. The model's geoms (box, capsule, ellipsoid, sphere,
 *   cylinder) from geom_xpos and geom_xmat; the pane's own floor at z = 0; orbit and follow-pelvis cameras; each foot's normal force as an
 *   arrow from the floor under the foot body; each body's frame on request.
 * - The traces: torque, speed and angle of the chosen joints and the contact normal force, a strip each, all on one cursor. A trace has at
 *   most one bin per device pixel, and each bin draws its minimum and its maximum, so decimation hides no peak (G-B5); the pane states the
 *   rate shown against the rate recorded. The readout is the recorded value at the cursor's frame, fetched from the server, not interpolated.
 * - Play, pause, scrub (the slider, the traces, the arrow keys) and speed from 0.1x to 4x. A button runs `fy view <scenario>` through the
 *   action list (T3) to open the same scenario live in MuJoCo's native window.
 * render(main, route, live, kit) mounts into `main` and nothing else (G-B9). window.FreyjaSimView is the mounted view's handle, for the tests
 * and the memo's measurements.
 */
(function () {
  "use strict";
  const L = window.FreyjaLogic;
  const SPEEDS = [0.1, 0.25, 0.5, 1, 2, 4];
  const SHOW_HZ = 60; // the pose rate asked for; the server rounds it to a whole stride and says what it sent
  const CHUNK = 48; // poses asked of MuJoCo at a time
  const KEEP_POSES = 2048;
  const FORCE_M_PER_N = 0.001; // contact arrows: 1 m per 1000 N
  const KINDS = [["tau", "torque", "N m"], ["qd", "speed", "rad/s"], ["q", "angle", "rad"], ["normal_n", "contact normal force", "N"]];
  const COLOURS = ["#e07a5f", "#3d85c6", "#5fae8b", "#d9a62e", "#a07ad6", "#cf6a9e", "#4bb3c4", "#8c8c8c"];
  const DEFAULT_JOINTS = ["hip_fe_right", "knee_right"];
  const FREE = 0, BALL = 1; // mjtJoint
  const MJ = { SPHERE: 2, CAPSULE: 3, ELLIPSOID: 4, CYLINDER: 5, BOX: 6, PLANE: 0 };
  const BODY_VIEWS = [["primitives", "Primitives"], ["mesh", "Mesh"], ["both", "Both"]]; // body mesh brief 1, T4
  const BOTH_OPACITY = 0.35; // the geoms over the mesh in Both
  const SKIN_COLOUR = 0xc8b9aa; // one neutral material for the mesh

  let threeLoading = null;
  function loadThree() { // relative: the page is served at /, so this is /vendor/three.min.js
    if (window.THREE) return Promise.resolve(window.THREE);
    if (!threeLoading) threeLoading = new Promise((res, rej) => { const s = document.createElement("script"); s.src = "vendor/three.min.js"; s.onload = () => res(window.THREE); s.onerror = () => { threeLoading = null; rej(new Error("three.js did not load")); }; document.head.append(s); });
    return threeLoading;
  }
  let posing = null; // {sha, p}: one MuJoCo worker, kept across visits while the model is the same
  function poserFor(model) {
    if (posing && posing.sha === model.sha256) return posing.p;
    if (posing) posing.p.then((x) => x.close(), () => {});
    const p = window.FreyjaPosing.open(model.xml);
    posing = { sha: model.sha256, p };
    p.catch(() => { if (posing && posing.p === p) posing = null; });
    return p;
  }

  /** The model's qpos names, as sim/scripts/simrun.py's qpos_names names them. */
  function qposNames(info) {
    const out = new Array(info.nq).fill("");
    info.joints.forEach((j, idx) => {
      const n = j.name || "joint" + idx;
      const parts = j.type === FREE ? ["_x", "_y", "_z", "_qw", "_qx", "_qy", "_qz"] : j.type === BALL ? ["_qw", "_qx", "_qy", "_qz"] : [""];
      parts.forEach((s, i) => { out[j.qposadr + i] = n + s; });
    });
    return out;
  }
  const fmtHz = (x) => String(Number(Number(x).toPrecision(4)));
  const fmtS = (s) => (s === null || s === undefined ? "?" : Number(s) >= 100 ? Math.round(s) + " s" : String(Number(Number(s).toPrecision(3))) + " s");
  const fmtV = (v) => (v === null || v === undefined ? "–" : Math.abs(v) >= 1e4 || (v !== 0 && Math.abs(v) < 1e-3) ? v.toExponential(3) : v.toFixed(Math.abs(v) >= 100 ? 1 : 4));
  const whenOf = (id) => { const m = /^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})-/.exec(id); return m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : id; };

  async function render(main, r, live, U) {
    const { h, add, api } = U;
    const pref = U.pref || (() => null);
    const banners = h("div", { class: "sim-banners" });
    const list = h("nav", { class: "sim-runs", "aria-label": "Runs" });
    const viewer = h("div", { class: "sim-viewer" });
    const sec = U.section("sec-pane sec-sim", U.pageHead("Sim", "recorded runs replayed on the model"), h("div", { class: "sim-body" }, list, h("div", { class: "sim-right" }, banners, viewer)));
    add(main, sec);
    const note = (text, info) => add(banners, U.banner(text, info));

    const [runs, acts, recs] = await Promise.all([api("/api/ui/sim/runs"), api("/api/ui/actions"), api("/api/ui/sim/records")]);
    if (!live()) return;
    if (!runs.ok || !runs.body) { note("The runs did not load: " + ((runs.body && runs.body.error) || runs.status)); return; }
    const R = runs.body;
    const scenarios = new Set(((acts.body && acts.body.sets) || {}).scenario || []);
    const replays = R.replays || []; // body mesh brief 1, T6: the gait replays (fy gait replay), kinematics only
    const id = r.id || (R.runs[0] && R.runs[0].id) || (replays[0] && replays[0].id);
    add(list, R.runs.length ? h("ol", null, R.runs.map((x) => h("li", null, h("a", { href: L.routeFormat({ name: "sim", id: x.id }), "data-run": x.id, "aria-current": x.id === id ? "page" : null },
      h("b", null, x.scenario || "?"), " ", h("span", { class: x.outcome === "completed" ? "sim-ok" : "sim-bad" }, x.outcome || "?"), " ", h("span", { class: "muted" }, fmtS(x.duration_s)),
      h("span", { class: "sim-when muted small" }, whenOf(x.id)), x.same_model ? null : h("span", { class: "sim-other small", title: "recorded on a different sim/models/freyja.xml" }, "other model")))))
      : h("p", { class: "empty" }, "No run in sim/runs/ has a raw.npz."),
    R.without_raw.length ? h("details", { class: "sim-without small" }, h("summary", null, R.without_raw.length + " run" + (R.without_raw.length === 1 ? "" : "s") + " without a raw.npz"),
      h("ul", null, R.without_raw.map((n) => h("li", { class: "mono" }, n)))) : null,
    replays.length ? h("div", { class: "sim-replays" }, h("h3", { class: "small" }, "Gait replays"),
      h("ol", null, replays.map((x) => h("li", null, h("a", { href: L.routeFormat({ name: "sim", id: x.id }), "data-run": x.id, "aria-current": x.id === id ? "page" : null, title: x.gait_id || "" },
        h("b", null, x.spec || "?"), " ", h("span", null, (x.speed_mps === null || x.speed_mps === undefined ? "?" : x.speed_mps) + " m/s"), " ", h("span", { class: "muted" }, fmtS(x.duration_s)),
        h("span", { class: "sim-when muted small" }, (x.subject || "?") + " stride " + x.stride_index + ", " + x.strides + " strides"),
        h("span", { class: "sim-when small" }, x.label || "gait replay: kinematics only, no contact forces"),
        x.same_model ? null : h("span", { class: "sim-other small", title: "retargeted on a different sim/models/freyja.xml" }, "other model")))))) : null);
    // T11: the tracked result records beside the runs (fy runs digest, fy runs envelope, fy gait), opened in the app's file view
    const RC = (recs.ok && recs.body) || { digest: null, envelope: null, gait: [] };
    const fileLink = (p, text) => h("a", { href: L.routeFormat({ name: "files", path: p }), title: p }, text);
    list.prepend(h("details", { class: "sim-records small" }, h("summary", null, "Records"),  // first, folded: the run list below can be long
      !recs.ok ? h("p", { class: "sim-bad" }, "The records did not load: " + ((recs.body && recs.body.error) || recs.status))
        : !RC.digest && !RC.envelope && !RC.gait.length ? h("p", { class: "muted" }, "No digest, envelope or gait record is tracked.")
          : h("ul", null, RC.digest ? h("li", null, fileLink(RC.digest, "Run digest"), h("span", { class: "muted" }, " · latest run per scenario")) : null,
            RC.envelope ? h("li", null, fileLink(RC.envelope, "Load envelope"), h("span", { class: "muted" }, " · worst case per joint")) : null,
            RC.gait.map((g) => h("li", null, h("span", { class: "mono" }, g.id), " ", g.files.map((p, i) => [i ? " · " : "", fileLink(p, p.split("/").pop().replace(/\.md$/, ""))]))))));
    if (!id) return;
    if (!R.runs.some((x) => x.id === id) && !replays.some((x) => x.id === id)) { note("No run " + id + " with a raw.npz in sim/runs/, and no gait replay of that name."); return; }

    /* -- the run, its frames, the model and MuJoCo */
    const [doc, model, fr, skinR] = await Promise.all([api("/api/ui/sim/run?id=" + encodeURIComponent(id)), api("/api/ui/sim/model"),
      fetch("/api/ui/sim/frames?id=" + encodeURIComponent(id) + "&hz=" + SHOW_HZ).then(async (x) => ({ ok: x.ok, status: x.status, headers: x.headers, buf: x.ok ? await x.arrayBuffer() : null })),
      api("/api/ui/sim/skin")]);
    if (!live()) return;
    if (!doc.ok || !doc.body) { note("The run did not load: " + ((doc.body && doc.body.error) || doc.status)); return; }
    if (!model.ok || !model.body) { note("The model did not load: " + ((model.body && model.body.error) || model.status)); return; }
    if (!fr.ok) { note("The run's frames did not load (" + fr.status + ")."); return; }
    const D = doc.body;
    const F = new Float64Array(fr.buf);
    const stride = Number(fr.headers.get("X-Sim-Stride")), shownHz = Number(fr.headers.get("X-Sim-Shown-Hz")), recHz = Number(fr.headers.get("X-Sim-Recorded-Hz"));
    const [nShow, cols] = fr.headers.get("X-Sim-Shape").split(",").map(Number);
    const colsOf = {}; let off = 0;
    for (const part of fr.headers.get("X-Sim-Columns").split(",")) { const [k, w] = part.split(":"); colsOf[k] = { off, w: Number(w) }; off += Number(w); }
    let poser;
    try { poser = await poserFor(model.body); } catch (e) { if (live()) note("MuJoCo did not load the model: " + e.message); return; }
    if (!live()) return;
    const info = poser.info;
    const names = qposNames(info);
    const recorded = D.root_recorded ? D.qpos_names : D.joints;
    const src = colsOf[D.root_recorded ? "qpos" : "q"];
    const map = [], unknown = [];
    recorded.forEach((n, c) => { const a = names.indexOf(n); if (a >= 0) map.push([c, a]); else unknown.push(n); });
    const placed = new Set(map.map((x) => x[1]));
    const root = info.joints.findIndex((j) => j.type === FREE);
    const rootAdr = root >= 0 ? info.joints[root].qposadr : -1;
    const rootRecorded = rootAdr >= 0 && [0, 1, 2, 3, 4, 5, 6].every((i) => placed.has(rootAdr + i));
    const held = info.joints.filter((j, idx) => idx !== root && !placed.has(j.qposadr)).length;
    const loop = !!D.replay; // T6: a replay plays round and round (G-B3)
    if (D.replay) {
      const X = D.replay;
      note((X.note && X.note[0]) || (X.label || "gait replay: kinematics only, no contact forces"), true);
      note(X.spec + " at " + X.speed_mps + " m/s: " + X.subject + " stride " + X.stride_index + ", " + X.strides + " strides of " + Number(X.stride_s).toFixed(3) + " s, looped" +
        ((X.note || []).slice(1, 2).map((s) => "; " + s).join("")) + ". " + (X.attribution || ""), true);
    }
    if (!rootRecorded && rootAdr >= 0) note("The root was not recorded in this run (its raw.npz has no qpos: it was recorded before T7): the pelvis stays at the model's initial pose and only the joints move.");
    if (!D.same_model) note("This run was recorded on a different sim/models/freyja.xml (" + String(D.model_sha256 || "?").slice(0, 12) + "): it is posed on today's model, joint by joint by name.", true);
    if (unknown.length) note(unknown.length + " recorded joint" + (unknown.length === 1 ? " is" : "s are") + " not in today's model and move nothing: " + unknown.slice(0, 8).join(", ") + (unknown.length > 8 ? " …" : "") + ".", true);
    if (held) note(held + " of the model's joints " + (held === 1 ? "was" : "were") + " not recorded and hold their initial pose.", true);
    const footBody = D.feet.map((f) => info.bodies.indexOf(f));
    const pelvis = Math.max(0, info.bodies.indexOf("pelvis") >= 0 ? info.bodies.indexOf("pelvis") : root >= 0 ? 1 : 0);
    const qposAt = (i) => {
      const q = Float64Array.from(info.qpos0), row = i * cols + src.off;
      for (const [c, a] of map) q[a] = F[row + c];
      return q;
    };
    const forceAt = (i, f) => (colsOf.normal_n ? F[i * cols + colsOf.normal_n.off + f] : 0);

    /* -- the body skin (body mesh brief 1, T4): sim/models/freyja_skin.json, one bone per model body, posed by the worker's xpos and xquat */
    const SK = skinR.ok && skinR.body && skinR.body.skin ? skinR.body : null;
    const NO_SKIN = "No body skin (sim/models/freyja_skin.json): run `fy envelope skin`";
    const skinBodies = SK ? SK.skin.bodies.map((b) => info.bodies.indexOf(b.name)) : [];
    const skinMissing = SK ? SK.skin.bodies.filter((b, k) => skinBodies[k] < 0).map((b) => b.name) : [];
    const skinUsable = !!SK && !skinMissing.length;
    if (SK && skinMissing.length) note("The body skin names " + skinMissing.length + " bod" + (skinMissing.length === 1 ? "y" : "ies") + " the model does not have (" + skinMissing.slice(0, 4).join(", ") + "): run `fy envelope skin`. Only the primitives are drawn.");
    else if (SK && !SK.same_model) note("The body skin was built on another sim/models/freyja.xml (skin " + String(SK.skin_model_sha256 || "?").slice(0, 12) + ", model " + String(SK.model_sha256 || "?").slice(0, 12) + "): run `fy envelope skin` to rebuild it. The mesh is drawn as it was built.", true);

    /* -- the controls */
    const S = { i: 0, playing: false, speed: Number(pref("simSpeed")) || 1, t0: 0, i0: 0, posedI: -1, pose: null, readout: {}, readoutK: -1, camera: pref("simCamera") || "follow",
      forces: pref("simForces") !== "0", frames: pref("simFrames") === "1", body: pref("simBody") || "primitives" };
    if (!SPEEDS.includes(S.speed)) S.speed = 1;
    if (!BODY_VIEWS.some(([v]) => v === S.body) || !skinUsable) S.body = "primitives";
    const bodySel = h("select", { class: "sim-bodysel", "aria-label": "Body", title: "Primitives: the model's geoms. Mesh: the MakeHuman body skinned to the model (display only). Both: the mesh with the geoms see-through over it." },
      BODY_VIEWS.map(([v, t]) => h("option", { value: v, selected: v === S.body ? "" : null, disabled: v !== "primitives" && !skinUsable ? "" : null, title: v !== "primitives" && !skinUsable ? NO_SKIN : null }, t)));
    const playBtn = h("button", { type: "button", class: "sim-play", title: "Play or pause (space)" }, "Play");
    const scrub = h("input", { type: "range", class: "sim-scrub", min: "0", max: String(Math.max(0, nShow - 1)), step: "1", value: "0", "aria-label": "Frame" });
    const clock = h("span", { class: "sim-clock mono small" });
    const speedSel = h("select", { class: "sim-speed", "aria-label": "Speed" }, SPEEDS.map((s) => h("option", { value: String(s), selected: s === S.speed ? "" : null }, s + "x")));
    const camSel = h("select", { class: "sim-camera", "aria-label": "Camera" }, [["follow", "Follow pelvis"], ["orbit", "Orbit"]].map(([v, t]) => h("option", { value: v, selected: v === S.camera ? "" : null }, t)));
    const forcesBox = h("input", { type: "checkbox", checked: S.forces ? "" : null, disabled: D.feet.length ? null : "" });
    const framesBox = h("input", { type: "checkbox", checked: S.frames ? "" : null });
    const canView = !!D.scenario && scenarios.has(D.scenario);
    const viewBtn = h("button", { type: "button", class: "sim-view", disabled: canView ? null : "",
      title: canView ? "fy view " + D.scenario + ": the same scenario live in MuJoCo's native window" : "fy view " + (D.scenario || "?") + ": no tracked sim/scenarios/" + (D.scenario || "?") + ".yaml to open" }, "Open in MuJoCo's viewer");
    const stage = h("div", { class: "sim-stage" });
    const cv3 = h("canvas", { class: "sim-scene", tabindex: "0", role: "img", "aria-label": "The model posed at the cursor's frame. Drag to turn, shift-drag to pan, wheel to zoom." });
    add(stage, cv3);
    const rate = h("span", { class: "sim-rate small muted" }, "poses shown at " + fmtHz(shownHz) + " Hz from " + fmtHz(recHz) + " Hz (every " + (stride === 1 ? "" : ordinal(stride) + " ") + "recorded frame)");
    const trate = h("span", { class: "sim-trate small muted" });
    const kindBoxes = {};
    const kindsHere = KINDS.filter(([k]) => D.channels.some((c) => c.startsWith(k + ":")));
    const savedKinds = (pref("simKinds") || "").split(",").filter(Boolean);
    for (const [k] of kindsHere) kindBoxes[k] = h("input", { type: "checkbox", checked: !savedKinds.length || savedKinds.includes(k) ? "" : null });
    const savedJoints = (pref("simJoints") || "").split(",").filter((j) => D.joints.includes(j));
    const startJoints = savedJoints.length ? savedJoints : DEFAULT_JOINTS.filter((j) => D.joints.includes(j)).length ? DEFAULT_JOINTS.filter((j) => D.joints.includes(j)) : D.joints.slice(0, 2);
    const jointSel = h("select", { class: "sim-joints", multiple: "", size: String(Math.min(8, Math.max(3, D.joints.length))), "aria-label": "Joints to trace" },
      D.joints.map((j) => h("option", { value: j, selected: startJoints.includes(j) ? "" : null }, j)));
    const tcv = h("canvas", { class: "sim-traces", tabindex: "0", "aria-label": "Traces on one cursor: click or drag to move it" });
    const readout = h("table", { class: "sim-readout small" });
    add(viewer,
      h("div", { class: "sim-bar" }, playBtn, scrub, clock, speedSel, camSel, bodySel,
        h("label", { class: "small" }, forcesBox, " contact forces"), h("label", { class: "small" }, framesBox, " joint frames"), h("span", { class: "spring" }), viewBtn),
      stage, h("div", { class: "sim-rates" }, rate, trate),
      h("div", { class: "sim-tracebox" },
        h("div", { class: "sim-tracectl small" }, h("div", null, kindsHere.map(([k, word]) => h("label", null, kindBoxes[k], " " + word))), jointSel),
        tcv, readout));

    /* -- the scene: three.js, z up */
    let THREE = null, renderer = null, scn, camera, meshes = [], axes = [], arrows = [], orbit, place, dirty = true, skinned = null, bones = [];
    try { THREE = await loadThree(); } catch (e) { note(e.message + ": the model is not drawn; the traces and the readout still work."); }
    if (!live()) return;
    if (THREE) {
      try { renderer = new THREE.WebGLRenderer({ canvas: cv3, antialias: true }); renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setClearColor(0x14161a, 1); }
      catch (e) { renderer = null; note("WebGL is not available here, so the model is not drawn; the traces and the readout still work."); }
    }
    if (renderer) {
      scn = new THREE.Scene();
      scn.add(new THREE.HemisphereLight(0xdfe6f0, 0x2a2724, 1.6));
      const sun = new THREE.DirectionalLight(0xffffff, 2.2); sun.position.set(3, -2, 5); scn.add(sun);
      const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({ color: 0x23262b, roughness: 0.95 }));
      scn.add(floor);
      const grid = new THREE.GridHelper(60, 120, 0x4a505a, 0x343840); grid.rotation.x = Math.PI / 2; grid.position.z = 0.001; scn.add(grid);
      let skipped = 0;
      info.geoms.forEach((g, gi) => {
        const s = g.size;
        let geo = null;
        if (g.type === MJ.SPHERE) geo = new THREE.SphereGeometry(s[0], 20, 14);
        else if (g.type === MJ.CAPSULE) { geo = new THREE.CapsuleGeometry(s[0], 2 * s[1], 8, 16); geo.rotateX(Math.PI / 2); }
        else if (g.type === MJ.ELLIPSOID) { geo = new THREE.SphereGeometry(1, 24, 16); geo.scale(s[0], s[1], s[2]); }
        else if (g.type === MJ.CYLINDER) { geo = new THREE.CylinderGeometry(s[0], s[0], 2 * s[1], 20); geo.rotateX(Math.PI / 2); }
        else if (g.type === MJ.BOX) geo = new THREE.BoxGeometry(2 * s[0], 2 * s[1], 2 * s[2]);
        else { if (g.type !== MJ.PLANE) skipped++; return; }
        const c = g.rgba;
        const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: new THREE.Color(c[0], c[1], c[2]), roughness: 0.55, metalness: 0.05, transparent: c[3] < 1, opacity: c[3] }));
        mesh.matrixAutoUpdate = false;
        mesh.userData.g = gi;
        meshes.push(mesh); scn.add(mesh);
      });
      if (skipped) note(skipped + " of the model's geoms (height field or mesh) " + (skipped === 1 ? "is" : "are") + " not drawn.", true);
      if (skinUsable) { // T4: the rest mesh at q = 0, one bone per body bound at its world pose there, posed each frame from the worker's body poses
        const s = SK.skin, geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.Float32BufferAttribute(s.rest_m, 3));
        geo.setIndex(s.triangles);
        geo.setAttribute("skinIndex", new THREE.Uint16BufferAttribute(s.skin_index, 4));
        geo.setAttribute("skinWeight", new THREE.Float32BufferAttribute(s.skin_weight, 4));
        geo.computeVertexNormals();
        const skel = new THREE.Group();
        const inverses = s.bodies.map((b) => { const bone = new THREE.Bone(); bone.name = b.name; bone.position.set(b.bind_m[0], b.bind_m[1], b.bind_m[2]); bones.push(bone); skel.add(bone);
          return new THREE.Matrix4().makeTranslation(-b.bind_m[0], -b.bind_m[1], -b.bind_m[2]); });
        skinned = new THREE.SkinnedMesh(geo, new THREE.MeshStandardMaterial({ color: SKIN_COLOUR, roughness: 0.7, metalness: 0.0 }));
        skinned.frustumCulled = false; // the rest pose's bounds say nothing about where a run takes the body
        scn.add(skel); scn.add(skinned);
        skinned.bind(new THREE.Skeleton(bones, inverses), new THREE.Matrix4());
      }
      for (const m of meshes) m.userData.base = { opacity: m.material.opacity, transparent: m.material.transparent };
      for (let b = 1; b < info.nbody; b++) { const a = new THREE.AxesHelper(0.08); a.visible = S.frames; a.userData.b = b; axes.push(a); scn.add(a); }
      D.feet.forEach((f, fi) => { const a = new THREE.ArrowHelper(new THREE.Vector3(0, 0, 1), new THREE.Vector3(), 0.1, COLOURS[(fi + 3) % COLOURS.length], 0.09, 0.055); a.visible = false; a.userData.f = fi;
        // drawn over the body: the arrow rises from the floor through the foot it pushes on
        for (const part of [a.line, a.cone]) { part.material.depthTest = false; part.material.linewidth = 2; part.renderOrder = 10; }
        arrows.push(a); scn.add(a); });
      camera = new THREE.PerspectiveCamera(35, 1, 0.01, 200);
      camera.up.set(0, 0, 1);
      orbit = { target: new THREE.Vector3(0, 0, 0.8), r: 3.4, az: -Math.PI / 4, el: 0.22 };
      place = () => { const ce = Math.cos(orbit.el); camera.position.set(orbit.target.x + orbit.r * ce * Math.cos(orbit.az), orbit.target.y + orbit.r * ce * Math.sin(orbit.az), orbit.target.z + orbit.r * Math.sin(orbit.el)); camera.lookAt(orbit.target); dirty = true; };
      place();
      let drag = null;
      cv3.addEventListener("pointerdown", (ev) => { cv3.setPointerCapture(ev.pointerId); drag = { x: ev.clientX, y: ev.clientY, pan: ev.shiftKey || ev.button === 2 }; });
      cv3.addEventListener("pointermove", (ev) => {
        if (!drag) return;
        const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
        drag.x = ev.clientX; drag.y = ev.clientY;
        if (drag.pan) { const k = orbit.r * 0.0013, right = new THREE.Vector3().subVectors(camera.position, orbit.target).cross(camera.up).normalize(); orbit.target.addScaledVector(right, dx * k).addScaledVector(camera.up, dy * k); }
        else { orbit.az -= dx * 0.008; orbit.el = Math.max(-1.5, Math.min(1.5, orbit.el + dy * 0.008)); }
        place(); kick();
      });
      cv3.addEventListener("pointerup", () => { drag = null; });
      cv3.addEventListener("contextmenu", (ev) => ev.preventDefault());
      cv3.addEventListener("wheel", (ev) => { ev.preventDefault(); orbit.r = Math.max(0.3, Math.min(30, orbit.r * Math.exp(ev.deltaY * 0.001))); place(); kick(); }, { passive: false });
    } else stage.classList.add("sim-nogl");

    function applyPose(i, p) {
      const at = [p.xpos[3 * pelvis], p.xpos[3 * pelvis + 1], p.xpos[3 * pelvis + 2]];
      if (renderer) {
        for (const m of meshes) { const g = m.userData.g, x = p.geom_xmat, o = 9 * g, q = p.geom_xpos; m.matrix.set(x[o], x[o + 1], x[o + 2], q[3 * g], x[o + 3], x[o + 4], x[o + 5], q[3 * g + 1], x[o + 6], x[o + 7], x[o + 8], q[3 * g + 2], 0, 0, 0, 1); m.matrixWorldNeedsUpdate = true; }
        for (const a of axes) { const b = a.userData.b; a.position.set(p.xpos[3 * b], p.xpos[3 * b + 1], p.xpos[3 * b + 2]); a.quaternion.set(p.xquat[4 * b + 1], p.xquat[4 * b + 2], p.xquat[4 * b + 3], p.xquat[4 * b]); a.visible = S.frames; }
        bones.forEach((bone, k) => { const b = skinBodies[k]; bone.position.set(p.xpos[3 * b], p.xpos[3 * b + 1], p.xpos[3 * b + 2]); bone.quaternion.set(p.xquat[4 * b + 1], p.xquat[4 * b + 2], p.xquat[4 * b + 3], p.xquat[4 * b]); });
        for (const a of arrows) {
          const f = a.userData.f, b = footBody[f], n = forceAt(i, f);
          a.visible = S.forces && b >= 0 && n > 1;
          if (a.visible) { a.position.set(p.xpos[3 * b], p.xpos[3 * b + 1], 0.002); a.setLength(Math.max(0.08, n * FORCE_M_PER_N), 0.09, 0.055); }
        }
        if (S.camera === "follow") {
          if (S.pose) orbit.target.add(new THREE.Vector3(at[0] - S.pelvisAt[0], at[1] - S.pelvisAt[1], 0));
          else orbit.target.set(at[0], at[1], Math.max(0.5, at[2] - 0.1));
          place();
        } else if (!S.pose) { orbit.target.set(at[0], at[1], Math.max(0.5, at[2] - 0.1)); place(); }
        dirty = true;
      }
      S.pose = p; S.posedI = i; S.pelvisAt = at;
    }

    /* -- poses on demand, a chunk at a time */
    const poses = new Map();
    const inflight = new Set();
    function want(i) {
      const c0 = Math.floor(i / CHUNK) * CHUNK;
      for (const c of [c0, c0 + CHUNK]) {
        if (c >= nShow || inflight.has(c) || poses.has(c)) continue;
        inflight.add(c);
        const idx = []; for (let j = c; j < Math.min(nShow, c + CHUNK); j++) idx.push(j);
        poser.pose(idx.map(qposAt)).then((ps) => {
          inflight.delete(c);
          ps.forEach((p, n) => poses.set(idx[n], p));
          while (poses.size > KEEP_POSES) poses.delete(poses.keys().next().value);
          kick();
        }, (e) => { inflight.delete(c); if (live()) note("MuJoCo could not pose frame " + c * stride + ": " + e.message); });
      }
    }

    /* -- the traces */
    const T = { docs: new Map(), strips: [], bins: 0, key: "" };
    const chosenJoints = () => [...jointSel.selectedOptions].map((o) => o.value);
    const chosenChannels = () => kindsHere.filter(([k]) => kindBoxes[k].checked).flatMap(([k]) => (k === "normal_n" ? D.feet : chosenJoints()).map((n) => k + ":" + n));
    async function loadTraces() {
      const W = Math.max(50, Math.round(tcv.clientWidth * (window.devicePixelRatio || 1)));
      const plotW = W - Math.round(70 * (window.devicePixelRatio || 1));
      const bins = Math.max(1, Math.min(4000, plotW));
      const chs = chosenChannels();
      const key = bins + "|" + chs.join(",");
      if (key === T.key) return;
      T.key = key;
      const got = await Promise.all(chs.map((ch) => {
        const k = ch + "@" + bins;
        if (T.docs.has(k)) return T.docs.get(k);
        const p = api("/api/ui/sim/trace?id=" + encodeURIComponent(id) + "&ch=" + encodeURIComponent(ch) + "&bins=" + bins).then((x) => (x.ok ? x.body : null));
        T.docs.set(k, p);
        return p;
      }));
      if (!live() || T.key !== key) return;
      T.bins = bins;
      T.strips = kindsHere.filter(([k]) => kindBoxes[k].checked).map(([k, word, unit]) => ({ kind: k, word, unit, docs: got.filter((d) => d && d.channel.startsWith(k + ":")) })).filter((s) => s.docs.length);
      const d0 = got.find(Boolean);
      trate.textContent = d0 ? (d0.decimated ? "traces shown at " + fmtHz(d0.shown_hz) + " Hz from " + fmtHz(recHz) + " Hz: each bin draws the min and max of its " + fmtHz(D.frames / d0.bins) + " frames"
        : "traces shown at " + fmtHz(recHz) + " Hz from " + fmtHz(recHz) + " Hz: every recorded frame") : "";
      drawTraces();
      readSoon(0);
    }
    let stats = null;
    function drawTraces() {
      const dpr = window.devicePixelRatio || 1;
      const W = Math.max(50, Math.round(tcv.clientWidth * dpr)), H = Math.max(40, Math.round(tcv.clientHeight * dpr));
      if (tcv.width !== W || tcv.height !== H) { tcv.width = W; tcv.height = H; }
      const g = tcv.getContext("2d");
      const css = getComputedStyle(sec);
      const ink = css.getPropertyValue("--muted").trim() || "#888", line = css.getPropertyValue("--line").trim() || "#ccc", accent = css.getPropertyValue("--accent").trim() || "#36c";
      g.clearRect(0, 0, W, H);
      const left = Math.round(70 * dpr), plotW = W - left - Math.round(6 * dpr), n = D.frames;
      const xOf = (k) => left + (k / n) * plotW;
      const out = { strips: [] };
      const sh = T.strips.length ? Math.floor(H / T.strips.length) : H;
      g.font = Math.round(11 * dpr) + "px system-ui, sans-serif";
      T.strips.forEach((s, si) => {
        const top = si * sh + Math.round(14 * dpr), bot = (si + 1) * sh - Math.round(4 * dpr);
        let lo = Infinity, hi = -Infinity;
        for (const d of s.docs) for (let b = 0; b < d.bins; b++) { if (d.min[b] !== null) lo = Math.min(lo, d.min[b]); if (d.max[b] !== null) hi = Math.max(hi, d.max[b]); }
        if (!isFinite(lo)) { lo = -1; hi = 1; }
        if (hi - lo < 1e-12) { lo -= 1; hi += 1; }
        const pad = (hi - lo) * 0.04, y0 = lo - pad, y1 = hi + pad;
        const yOf = (v) => bot - ((v - y0) / (y1 - y0)) * (bot - top);
        g.strokeStyle = line; g.lineWidth = 1;
        g.beginPath(); g.moveTo(left, bot + 0.5); g.lineTo(left + plotW, bot + 0.5); g.stroke();
        if (y0 < 0 && y1 > 0) { g.setLineDash([3 * dpr, 3 * dpr]); g.beginPath(); g.moveTo(left, Math.round(yOf(0)) + 0.5); g.lineTo(left + plotW, Math.round(yOf(0)) + 0.5); g.stroke(); g.setLineDash([]); }
        g.fillStyle = ink;
        const title = s.word + ", " + s.unit;
        g.fillText(title, 4 * dpr, top - 2 * dpr);
        const namesAt = Math.max(left + 8 * dpr, 4 * dpr + g.measureText(title).width + 14 * dpr);
        g.fillText(fmtV(hi), 4 * dpr, top + 10 * dpr);
        g.fillText(fmtV(lo), 4 * dpr, bot - 2 * dpr);
        const strip = { kind: s.kind, decimated: s.docs.some((d) => d.decimated), bins: Math.max(...s.docs.map((d) => d.bins)), lo, hi, channels: [] };
        s.docs.forEach((d, ci) => {
          const colour = COLOURS[(s.kind === "normal_n" ? ci + 3 : ci) % COLOURS.length];
          g.fillStyle = colour;
          const lx = namesAt + ci * 140 * dpr;
          g.fillText(d.channel.split(":")[1], lx, top - 2 * dpr);
          let best = null, prevLo = null, prevHi = null;
          for (let b = 0; b < d.bins; b++) {
            const mn = d.min[b], mx = d.max[b];
            if (mn === null || mx === null) { prevLo = prevHi = null; continue; }
            // join each bin to the one before it, so the line is unbroken; a bin's own min and max are always drawn
            const a = prevHi === null ? mn : Math.min(mn, prevHi), z = prevLo === null ? mx : Math.max(mx, prevLo);
            const x = Math.round(xOf(d.k0[b])), x2 = b + 1 < d.bins ? Math.round(xOf(d.k0[b + 1])) : Math.round(xOf(n));
            const yt = Math.round(yOf(z)), yb = Math.round(yOf(a));
            g.fillRect(x, yt, Math.max(1, x2 - x), Math.max(1, yb - yt + 1));
            if (!best || mx > best.v) best = { v: mx, x, y: Math.round(yOf(mx)) };
            prevLo = mn; prevHi = mx;
          }
          strip.channels.push({ channel: d.channel, max: best ? best.v : null, maxAt: best ? [best.x, best.y] : null, colour });
        });
        out.strips.push(strip);
      });
      // the cursor
      const kx = Math.round(xOf(S.i * stride));
      g.fillStyle = accent; g.fillRect(kx, 0, Math.max(1, Math.round(dpr)), H);
      stats = out;
    }
    const kOfX = (clientX) => { const rc = tcv.getBoundingClientRect(); const left = 70, plotW = rc.width - 70 - 6; return Math.max(0, Math.min(D.frames - 1, Math.round(((clientX - rc.left - left) / plotW) * D.frames))); };
    let tdrag = false;
    tcv.addEventListener("pointerdown", (ev) => { tdrag = true; tcv.setPointerCapture(ev.pointerId); seek(Math.round(kOfX(ev.clientX) / stride)); });
    tcv.addEventListener("pointermove", (ev) => { if (tdrag) seek(Math.round(kOfX(ev.clientX) / stride)); });
    tcv.addEventListener("pointerup", () => { tdrag = false; });

    /* -- the readout: the recorded values at the cursor's frame, from the server */
    let readTimer = null, readSeq = 0;
    function readSoon(ms) { // paused: after the cursor settles; playing: every ms at most (a restart on each frame would never fire)
      if (S.playing && readTimer) return;
      clearTimeout(readTimer);
      readTimer = setTimeout(() => { readTimer = null; readNow(); }, ms);
    }
    async function readNow() {
      const k = S.i * stride, chs = chosenChannels(), seq = ++readSeq;
      const qs = chs.map((c) => "&ch=" + encodeURIComponent(c)).join("");
      const x = await api("/api/ui/sim/value?id=" + encodeURIComponent(id) + "&k=" + k + qs);
      if (!live() || seq !== readSeq || !x.ok || !x.body) return;
      S.readout = x.body.values; S.readoutK = x.body.k;
      readout.replaceChildren(h("caption", null, "recorded at frame " + x.body.k + ", t = " + x.body.t.toFixed(4) + " s"),
        h("tbody", null, chs.map((c) => { const [k_, n] = c.split(":"); const unit = (KINDS.find((y) => y[0] === k_) || [])[2]; return h("tr", null, h("th", null, n), h("td", { class: "muted" }, (KINDS.find((y) => y[0] === k_) || [, k_])[1]), h("td", { class: "mono num" }, fmtV(S.readout[c])), h("td", { class: "muted" }, unit)); })));
    }

    /* -- the cursor, play and speed */
    function seek(i) {
      S.i = Math.max(0, Math.min(nShow - 1, i | 0));
      S.i0 = S.i; S.t0 = performance.now();
      cursorMoved();
    }
    function cursorMoved() {
      scrub.value = String(S.i);
      const k = S.i * stride;
      clock.textContent = (k / recHz).toFixed(3) + " s / " + ((D.frames - 1) / recHz).toFixed(3) + " s · frame " + k;
      want(S.i);
      if (T.strips.length) drawTraces();
      readSoon(S.playing ? 250 : 60);
      kick();
    }
    function play(on) {
      if (on && S.i >= nShow - 1) S.i = 0;
      S.playing = on; S.i0 = S.i; S.t0 = performance.now();
      playBtn.textContent = on ? "Pause" : "Play";
      if (!on) readSoon(0);
      kick();
    }
    function setSpeed(s) { if (!SPEEDS.includes(s)) return; S.i0 = S.i; S.t0 = performance.now(); S.speed = s; speedSel.value = String(s); pref("simSpeed", String(s)); }
    playBtn.addEventListener("click", () => play(!S.playing));
    scrub.addEventListener("input", () => { if (S.playing) play(false); seek(Number(scrub.value)); });
    speedSel.addEventListener("change", () => setSpeed(Number(speedSel.value)));
    camSel.addEventListener("change", () => { S.camera = camSel.value; pref("simCamera", S.camera); const p = poses.get(S.posedI); if (p && S.camera === "follow") { S.pose = null; applyPose(S.posedI, p); } kick(); });
    forcesBox.addEventListener("change", () => { S.forces = forcesBox.checked; pref("simForces", S.forces ? null : "0"); repose(); });
    framesBox.addEventListener("change", () => { S.frames = framesBox.checked; pref("simFrames", S.frames ? "1" : null); repose(); });
    for (const [k] of kindsHere) kindBoxes[k].addEventListener("change", () => { pref("simKinds", kindsHere.filter(([x]) => kindBoxes[x].checked).map(([x]) => x).join(",")); loadTraces(); });
    jointSel.addEventListener("change", () => { pref("simJoints", chosenJoints().join(",")); loadTraces(); });
    viewBtn.addEventListener("click", () => { if (canView && U.act) U.act("view", D.scenario); });
    sec.addEventListener("keydown", (ev) => {
      if (ev.target.closest && ev.target.closest("select, input")) return;
      if (ev.key === " ") { ev.preventDefault(); play(!S.playing); }
      else if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") { ev.preventDefault(); if (S.playing) play(false); seek(S.i + (ev.key === "ArrowRight" ? 1 : -1) * (ev.shiftKey ? 10 : 1)); }
    });
    function repose() { const p = poses.get(S.posedI); if (p) applyPose(S.posedI, p); kick(); }
    function setBody(v) { // T4: Primitives, Mesh or Both
      if (!BODY_VIEWS.some(([x]) => x === v) || (v !== "primitives" && !skinUsable)) return;
      S.body = v; bodySel.value = v; pref("simBody", v === "primitives" ? null : v);
      for (const m of meshes) {
        m.visible = v !== "mesh";
        const both = v === "both", base = m.userData.base || { opacity: 1, transparent: false };
        m.material.transparent = both || base.transparent; m.material.opacity = both ? base.opacity * BOTH_OPACITY : base.opacity; m.material.depthWrite = !both;
        m.material.needsUpdate = true;
      }
      if (skinned) skinned.visible = v !== "primitives";
      dirty = true; kick();
    }
    bodySel.addEventListener("change", () => setBody(bodySel.value));

    /* -- the frame loop: advances the cursor while playing, poses what it shows, draws when something moved */
    let raf = 0;
    function kick() { if (!raf) raf = requestAnimationFrame(frame); }
    function frame(now) {
      raf = 0;
      if (!live() || !document.body.contains(sec)) { gone(); return; }
      if (S.playing) {
        const ahead = S.i0 + Math.floor(((now - S.t0) / 1000) * S.speed * shownHz);
        const i = loop ? ahead % nShow : Math.min(nShow - 1, ahead);
        if (i !== S.i) { S.i = i; cursorMoved(); }
        if (!loop && S.i >= nShow - 1) play(false);
      }
      want(S.i);
      const p = poses.get(S.i);
      if (p && S.posedI !== S.i) applyPose(S.i, p);
      if (renderer && dirty) {
        const W = stage.clientWidth, H = stage.clientHeight, pr = renderer.getPixelRatio();
        if (W && H) {
          if (cv3.width !== Math.round(W * pr) || cv3.height !== Math.round(H * pr)) { renderer.setSize(W, H, false); camera.aspect = W / Math.max(1, H); camera.updateProjectionMatrix(); }
          renderer.render(scn, camera);
        }
        dirty = false;
      }
      if (S.playing || inflight.size || !poses.has(S.i) || S.posedI !== S.i) raf = requestAnimationFrame(frame);
    }
    let ended = false;
    function gone() { if (ended) return; ended = true; clearTimeout(readTimer); if (ro) ro.disconnect(); if (renderer) renderer.dispose(); }
    let resizeTimer = null;
    const ro = window.ResizeObserver ? new ResizeObserver(() => { dirty = true; kick(); clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { if (live()) { loadTraces(); drawTraces(); } }, 120); }) : null;
    if (ro) { ro.observe(stage); ro.observe(tcv); }

    const view = {
      state: () => ({ ready: S.posedI >= 0, id, i: S.i, k: S.i * stride, n: nShow, stride, playing: S.playing, speed: S.speed, shownHz, recordedHz: recHz, posedI: S.posedI,
        pelvis: S.pelvisAt ? S.pelvisAt.slice() : null, readout: { ...S.readout }, readoutK: S.readoutK, rootRecorded, drawn: !!renderer,
        body: S.body, skinned: !!skinned, loop }),
      seek: (i) => { if (S.playing) play(false); seek(i); }, play: () => play(true), pause: () => play(false), speed: setSpeed,
      traceStats: () => stats,
      body: setBody,
      /** T4, G-A6: the world positions of the skin's vertices `idx` as three.js skins them at the posed frame (its CPU path, the shader's arithmetic). */
      skinVertices: (idx) => {
        if (!skinned) return null;
        skinned.parent.updateMatrixWorld(true);
        for (const b of bones) b.updateMatrixWorld(true);
        const v = new THREE.Vector3();
        return idx.map((i) => { skinned.getVertexPosition(i, v); return [v.x, v.y, v.z]; });
      },
    };
    window.FreyjaSimView = view;
    if (renderer) setBody(S.body);
    seek(0);
    loadTraces();
    return view;
  }
  function ordinal(n) { const s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }

  window.FreyjaSim = Object.freeze({ render });
})();
