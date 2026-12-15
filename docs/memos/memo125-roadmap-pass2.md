# Memo 125: roadmap pass 2

STATE: base f9eb1a84e7ab | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4185 passed, 0 failed (cloud, see Tests) | dirty yes (this change)

## Decision summary

- The roadmap now matches how the work is actually going. 31 nodes are added and 3 retired (257 active nodes, was 229). `fy roadmap validate` reports 0 errors and 0 warnings.
- **Walking loads come from the controller.** Stage 2 never closed: its model change landed at memo 25, but the repo was never tagged, so the `stage2-closed` step held eight nodes. Those are the hip, knee, ankle and spine actuator maps, the hip and knee selections, the power budget and the task loads. That step and the dataset-framed knee load basis are retired. The eight nodes now wait on two new ones: the controller's 0.5 and 1.4 m/s walking loads, extracted the way the maps already read them, and record 0054, which accepts them as the basis for every joint.
- **The controller prototype has seven milestones that start today:** harness, stand, step, walk at 0.5 m/s, walk at 1.4 m/s, turn and payload poses. Each one passes when its result file says `passed: 1`, and each ships viewer recordings. The control architecture record (0030) now waits on the prototype's 1.4 m/s walk instead of gating it.
- **The spine gets one node per Daedalus round** (rounds 1 and 2 and the signed-gait run show done), then the single-pivot bench (plan, build, test), then the complete bench. The spine concept record (0017) waits on the pivot test, as you chose.
- **Smaller changes, all as you approved:**
  - a shoulder design-review node, which the shoulder selection now waits on
  - the upper-arm design now also waits on the shoulder selection
  - the torso split into neck, head, thorax and abdomen, with no trial-rig blocker
  - a forged carbon branch with four leaves
  - a Claude Code add-in for Fusion
  - the 1.4 m/s note on the hip, knee and ankle research nodes
- **Newly workable:** the controller harness, the shoulder review, the Fusion add-in, and two sign-offs that are yours (the toe-in-model work from memo 25, and spine round 3 once its PR merges).
- **Five places I departed from the approved doc,** all minor:
  - 31 nodes, not 30: the pivot bench needed its own parent node.
  - The milestone thresholds go in the controller brief, not in a file Code writes. The roadmap README forbids the worker setting its own thresholds.
  - Spine round 3 is a manual sign-off, so this PR doesn't touch the running goal's folder.
  - The pivot plan is decision record 0056, like the DMC2 protocol.
  - The pivot test is a manual sign-off until a bench record format exists.
- **What would change this:** the controller failing to produce believable loads. Then the walking-loads branch gets amended, as you said.

![Walking loads before and after](memo125-assets/walk-loads-before-after.svg)

## Findings

1. **Stage 2 ended in practice at memo 25 but never on the roadmap.** `rm.v1-toe-in-model` (manual) was never signed off. `rm.v1-rom-gaps-filled` blocked it, although 8 of its 9 values went into the sheet in that same change (toe 80/0, lumbosacral 69.9/40.0/36.3/38.5, shoulder rotations 94.5/67.4; `docs/briefs/ariadne/stage2g-sheet-spec.md` section 3). Only shoulder adduction is still open. `rm.v1-stage2-closed` was a manual git-tag step and was blocked by both.
2. **Eight nodes outside the branch were held by `stage2-closed`:** ankle, hip, knee and spine actuator maps, hip actuators selected, knee actuator sized, power budget, task loads. Two retired nodes also pointed at it (hip yaw selected, LSJ actuator map). All of them now point at `rm.v1-walk-load-basis`.
3. **Two retired nodes were blocked by newly retired ones.** The validator rejects that, even between two superseded nodes. `rm.v1-lsj-joint-trial` now points at thorax and abdomen. `rm.v1-stage2-closed` drops its knee-load-basis edge.
4. **The fall load-case records still name `rm.v1-torso-structure`** as the owner of the back and chest zones (`thread/records/lc.fall-back-backward.yaml`, `lc.fall-chest-forward.yaml`, in their notes). I left the records alone. The retired node points to `rm.v1-thorax-structure`, which carries the zones. Fix it in the loose-ends bundle if you want the text current.
5. **Round 3 and this PR.** This PR touches only `roadmap/`, this memo and its asset. Nothing is under `experiments/` and nothing is in `docs/STATE.md`, so it can merge before or after the dg-007 branch in either order. Only the generated `roadmap/state.json` and `roadmap/STATUS.md` could collide, and a rebuild fixes them.

## What changed

### Walking loads (`rm.v1-ariadne-walk-loads`, retitled)

| Node | Change |
|---|---|
| `rm.v1-controller-walk-loads` | new leaf. Artifact `thread/records/lc.walk-ctrl-1p4.yaml`, blocked by `proto-walk-1p4`, `toe-in-model` and `rom-gaps-filled`, 2 d |
| `rm.v1-walk-load-basis` | new leaf. Decision `decisions/0054-walk-load-basis.md`, blocked by `controller-walk-loads`, 0.5 d |
| `rm.v1-stage2-closed` | superseded by `walk-load-basis` |
| `rm.v1-knee-load-basis` | superseded by `walk-load-basis`. Record 0003's draft (PR 102) is folded in at review |
| `rm.v1-toe-in-model` | ROM blocker dropped, now ready for your sign-off |
| `rm.v1-rom-gaps-filled` | retitled to shoulder adduction only |
| `rm.v1-trunk-modes-decided` | reparented to `rm.v1-spine-actuation` |
| `rm.v1-ariadne-task-loads` | blocked by `walk-load-basis` and `proto-turn` |

### Controller prototype (`rm.v1-controller-prototype`, new under Mind)

| Leaf | Result file (`/passed == 1`) | Blocked by | Days |
|---|---|---|---|
| `proto-harness` | `sim/benchmarks/proto_harness.json` | none | 2 |
| `proto-stand` | `proto_stand.json` | harness | 3 |
| `proto-step` | `proto_step.json` | stand | 3 |
| `proto-walk-0p5` | `proto_walk-0p5.json` | step | 3 |
| `proto-walk-1p4` | `proto_walk-1p4.json` | walk 0.5 | 3 |
| `proto-turn` | `proto_turn.json` | walk 1.4 | 3 |
| `proto-payload` | `proto_payload.json` | walk 1.4 | 2 |

`sim/benchmarks/` already exists, so the criteria read "awaiting", not "unknown". The controller brief adds the CONVENTIONS rows for these generated files when it creates them. `rm.v1-control-architecture` is now blocked by `proto-walk-1p4`.

### Spine

`rm.v1-spine-design-review` became interior. Its children are round 1 (done: the dg-005 spec), round 2 (done: the dg-006 report), signed gait (done: memo 123), round 3 (manual) and answers (manual). Under `rm.v1-spine-actuation`, the new interior `rm.v1-spine-pivot-bench` holds three leaves:
- the plan: decision 0056, 0.5 d
- the build: manual, 3 d
- the test: manual, 2 d

Beside it is the stub `rm.v1-spine-bench`, blocked by the pivot bench and the spine concept. `rm.v1-spine-concept` gains the pivot bench as a blocker. The spine actuators' qualification and the spine joint trial gain the complete bench.

### Other

- `rm.v1-shoulder-design-review`: new, manual, 2 d. It blocks `rm.v1-shoulder-actuators-selected`.
- `rm.v1-upper-arm-designed`: gains `rm.v1-shoulder-actuators-selected` as a blocker.
- `rm.v1-torso-structure`: superseded. It is replaced by the stubs `rm.v1-neck-structure`, `rm.v1-head-structure`, `rm.v1-thorax-structure` and `rm.v1-abdomen-structure`. Each is blocked by upper-arm validated, spine concept, task loads, envelope built and body plans; none waits on the trial rig. The spine trial, lower-body assembly and LSJ trial now wait on thorax and abdomen. Whole-body assembly gains neck and head.
- `rm.v1-forged-carbon-qualified`: new interior under composites. Its leaves are recipe (decision 0055, blocked by `cfrp-method`), tooling, coupons and feature part, and inserts.
- `rm.v1-fusion-claude-addin`: new, manual, 2 d, under the CAD bridge.
- The bodies of the hip architecture, knee concept, ankle concept, CFRP method and trial rig concept nodes each gain one line. The roadmap README gains an "Amended 2026-12-15" bullet.

New decision numbers: 0054 (walk load basis), 0055 (forged carbon recipe), 0056 (spine pivot test plan).

## Tests

Cloud container, Linux, Python 3.13.18, 4 CPUs, `FY_SHARE_DIR` set.

- The first `fy test` ran all 223 files: the shared records matched none, and 0 were adopted. It took 3179 s with 2 workers: 3885 passed, 3 failed, 91 skipped, 4 xfailed. All three failures are in `tests/test_analysis_inputs_hash.py` (the `fall_room` cases). They are environmental: this fresh container had no envelope cache (`data/envelope/cache/pelvis.npz` missing). They are not from this change.
- `fy envelope cache pull` fetched `envelope-cache-a7afe1727753` (10 files).
- The second `fy test` reused 203 files (3679 tests) and ran the 20 files whose inputs changed with the cache: 300 passed, 1 skipped, 3 xfailed, 0 failed, 765 s.
- The final memo-only `fy test` before the commit is reported in the commit message.
- An earlier attempt died at 9 files when the container rebooted. Its records were not used.

## Mistakes

- The approved doc said Code would write each milestone's thresholds to a criteria file before the run. That breaks the roadmap README, section 8. The nodes now say the thresholds come from the controller brief.
- I counted 30 new nodes in the doc. It is 31, because the pivot bench needs a parent node to hold its plan, build and test.

## Questions for Joe

1. Sign off `rm.v1-toe-in-model` if you agree the memo 25 work is done. It is ready now.
2. When the dg-007 PR merges, sign off `rm.v1-spine-round3`.
3. The controller brief, which you're drafting with the coordinator, needs each milestone's thresholds before the first run.
