/*
 * The page's side of MuJoCo in the app (workbench brief 1, T6): window.FreyjaPosing.open(xmlText) starts the worker
 * (static/posing-worker.js, MuJoCo's WebAssembly build) and loads the model; it resolves to a poser with
 *   info:  {nq, nbody, ngeom, njnt, bodies, parents, joints: [{name, type, qposadr}], qpos0, geoms: [{name, type, body, size, rgba}]}
 *   pose(frames): for each qpos array, MuJoCo's forward kinematics: {xpos, xquat, geom_xpos, geom_xmat} (Float64Array, as MuJoCo lays them out)
 *   close(): ends the worker.
 * The page's own CSP is the app's: MuJoCo, which needs eval, runs only in the worker. A worker that fails rejects every pending call.
 */
"use strict";
(function () {
  function open(xml) {
    const w = new Worker("/static/posing-worker.js", { type: "module" });
    const pending = new Map();
    let next = 1;
    let dead = null;
    const fail = (why) => {
      dead = new Error(why);
      for (const p of pending.values()) p.reject(dead);
      pending.clear();
    };
    w.onmessage = (ev) => {
      const m = ev.data || {};
      const p = pending.get(m.id);
      if (!p) return;
      pending.delete(m.id);
      if (m.ok) p.resolve(m); else p.reject(new Error(m.error));
    };
    w.onerror = (e) => { e.preventDefault(); fail("MuJoCo's worker failed: " + (e.message || "it did not load")); };
    const call = (msg) => new Promise((resolve, reject) => {
      if (dead) { reject(dead); return; }
      const id = next++;
      pending.set(id, { resolve, reject });
      w.postMessage({ ...msg, id });
    });
    return call({ op: "open", xml }).then((m) => ({
      info: m.info,
      pose: (frames) => call({ op: "pose", frames }).then((r) => r.poses),
      close: () => { w.terminate(); fail("closed"); },
    }), (e) => { w.terminate(); throw e; });
  }
  window.FreyjaPosing = Object.freeze({ open });
})();
