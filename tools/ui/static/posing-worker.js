/*
 * MuJoCo's own WebAssembly build, posing the model (workbench brief 1, T6; static/posing.js is the page's side). A module worker: it has
 * no DOM and no token, and its script is the one response the server sends with a script-src that admits 'wasm-unsafe-eval' and
 * 'unsafe-eval' (tools/ui/server.py WORKER_CSP), which MuJoCo's bindings need (embind builds them with the Function constructor). This file
 * evaluates nothing itself. Messages: {id, op: "open", xml} answers {id, ok, info}; {id, op: "pose", frames: [qpos...]} answers
 * {id, ok, poses: [{xpos, xquat, geom_xpos, geom_xmat}]}, each a Float64Array copied out of MuJoCo's memory; a failure answers {id, ok:
 * false, error}.
 */
import load from "/vendor/mujoco.js";

let mj = null;
let model = null;
let data = null;

function names(type, n) {
  const out = [];
  for (let i = 0; i < n; i++) out.push(mj.mj_id2name(model, type, i) || "");
  return out;
}

function open(xml) {
  if (data) data.delete();
  if (model) model.delete();
  model = mj.MjModel.from_xml_string(xml);
  data = new mj.MjData(model);
  mj.mj_kinematics(model, data);
  const obj = mj.mjtObj;
  const geomType = Array.from(model.geom_type), geomBody = Array.from(model.geom_bodyid);
  const size = Array.from(model.geom_size), rgba = Array.from(model.geom_rgba);
  const geomNames = names(obj.mjOBJ_GEOM.value, model.ngeom);
  return {
    nq: model.nq, nbody: model.nbody, ngeom: model.ngeom, njnt: model.njnt,
    bodies: names(obj.mjOBJ_BODY.value, model.nbody),
    parents: Array.from(model.body_parentid),
    joints: names(obj.mjOBJ_JOINT.value, model.njnt).map((name, j) => ({ name, type: model.jnt_type[j], qposadr: model.jnt_qposadr[j] })),
    qpos0: Array.from(model.qpos0),
    geoms: geomType.map((type, g) => ({ name: geomNames[g], type, body: geomBody[g], size: size.slice(3 * g, 3 * g + 3), rgba: rgba.slice(4 * g, 4 * g + 4) })),
  };
}

function pose(frames) {
  const out = [];
  for (const q of frames) {
    if (q.length !== model.nq) throw new Error("a frame has " + q.length + " qpos values; the model has nq = " + model.nq);
    const d = data.qpos;
    for (let i = 0; i < q.length; i++) d[i] = q[i];
    mj.mj_kinematics(model, data);
    out.push({ xpos: new Float64Array(data.xpos), xquat: new Float64Array(data.xquat), geom_xpos: new Float64Array(data.geom_xpos),
      geom_xmat: new Float64Array(data.geom_xmat) });
  }
  return out;
}

self.onmessage = async (ev) => {
  const { id, op } = ev.data || {};
  try {
    if (!mj) mj = await load();
    if (op === "open") self.postMessage({ id, ok: true, info: open(ev.data.xml) });
    else if (op === "pose") {
      if (!model) throw new Error("no model is open");
      const poses = pose(ev.data.frames);
      self.postMessage({ id, ok: true, poses }, poses.flatMap((p) => [p.xpos.buffer, p.xquat.buffer, p.geom_xpos.buffer, p.geom_xmat.buffer]));
    } else throw new Error("unknown op " + op);
  } catch (e) {
    self.postMessage({ id, ok: false, error: String((e && e.message) || e) });
  }
};
