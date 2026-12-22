"""Host side: builds plan.json in Fusion through its MCP server, part by part, and checks each part's volume against the offline build.

    python cad/spine_bench_opus/run_fusion.py --out DIR [--plan plan_v2.json] [--no-save] [--only NAME ...]

Needs Fusion running with its MCP server on this machine. Opens a new document; touches no other. Resumes nothing: rerun it for a fresh document.
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from cad import transport                                                # noqa: E402

transport.ADDIN = HERE                                                   # the Fusion-side module is this folder's fusion_build.py
transport.TIMEOUT_S = 900
CUSTOM_BATCH, BOUGHT_BATCH = 1, 20
VIEWS = {"iso": ([600, 350, 600], [40, 20, 0]), "side": ([60, 20, 900], [60, 20, 0]), "back": ([-900, 40, 60], [0, 20, 0]), "top": ([60, 900, 1], [60, 0, 0])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--only", nargs="+", help="build just these parts, never saved: for testing a fix")
    ap.add_argument("--plan", default="plan.json", choices=["plan.json", "plan_v2.json"])
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads((HERE / a.plan).read_text(encoding="utf-8"))
    want = {r["name"]: r["volume_mm3"] for r in json.loads((HERE / a.plan.replace("plan", "volumes")).read_text(encoding="utf-8"))}
    if a.only:
        plan["parts"] = [p for p in plan["parts"] if p["name"] in a.only]
    s = transport.Session().open()
    tag, name = a.plan.replace("plan", "opus").removesuffix(".json"), plan.get("name", "Freyja L45 Bench (Opus)")
    call = lambda verb, **k: transport.call(verb, {**k, "name": name}, session=s, module="fusion_build")                # noqa: E731
    print(call("new_document", layout_inputs=plan["layout_inputs"]))
    own, bought = [p["name"] for p in plan["parts"] if not p.get("bought")], [p["name"] for p in plan["parts"] if p.get("bought")]
    jobs = [own[i:i + CUSTOM_BATCH] for i in range(0, len(own), CUSTOM_BATCH)] + [bought[i:i + BOUGHT_BATCH] for i in range(0, len(bought), BOUGHT_BATCH)]
    rows, t0 = [], time.time()
    for j in jobs:
        for r in call("build_parts", plan_path=(HERE / a.plan).as_posix(), names=j)["rows"]:
            w = want[r["name"]]
            r["offline_mm3"] = w
            r["ok"] = "error" not in r and r.get("bodies") == 1 and abs(r["volume_mm3"] - w) <= max(5.0, 0.01 * w)
            rows.append(r)
            if not r["ok"] or r["native"]:
                print("ok " if r["ok"] else "BAD", r["name"], {k: v for k, v in r.items() if k not in ("name", "native", "ok")}, flush=True)
        (out / f"{tag}_fusion_result.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    end = call("finish", ranges=plan["ranges_deg"])
    print(end)
    for k, (eye, at) in VIEWS.items():
        print(call("picture", path=(out / f"{tag}_{k}.png").as_posix(), eye=eye, target=at))
    print(call("export", path=(out / f"{tag}_l45_bench.f3d").as_posix()))
    if not a.no_save and not a.only:
        print(call("save", description="Opus's own L4/5 bench rig, built from cad/spine_bench_opus/" + a.plan))
    print(f"{sum(r['ok'] for r in rows)} of {len(rows)} parts match the offline build, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
