STATE: base be5c7284fe37 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3860/3932 | dirty no (cloud, 2 workers; full fy test on the merge of main with PR 119: 221 files, 3860 passed, 0 failed, 72 skipped, 5 xfailed, 4097 s)

# Memo 117c: record 0049 accepted; 1.4 m/s is v1's fastest design walk, and what still leans on 1.6 m/s

Joe, project thread, 2026-12-13 18:23Z, after memo 117b: "For the four decisions I will go with your recs", and: keep the 1.6 m/s gait
work but retire it from the design envelope, keeping 1.4 m/s as the max for the foreseeable future, because 1.4 is plenty for normal indoor
walking and 1.6 constrains the body for little benefit. Cloud, Opus. Branch `claude/project-thread-nbsigc` (PR 120).

## Decision summary

- **Locked.** Record 0049 (the spine load basis) is accepted with memo 117's four recommendations: the 1 kg payload poses count, the
  combined extreme poses are a check only, bends and holds are recurring, and 0049 is the basis (record 0005 keeps only the walking-mode
  choice). The governing rows do not move: flexion **142.7**, side bend **65.6**, twist **16.9** N m, all from bending.
- **Walking at 1.4 m/s** is now the sizing walk in record 0049: flexion 84.5 / 85.8 / 41.4 N m p95 (counter_rotate / first_harmonic /
  hold_pitch), side bend 21.0 / 30.6 / 18.9, twist 0.59 / 2.39 / 0.59. The 1.6 m/s rows stay in the record and in `spine_gait.json` as a
  reference.
- **What 1.6 m/s cost the legs** (the dataset's scaled sagittal p95, A_filtered): hip 78.9 against 66.7 N m at 1.4 (-15 %), knee 80.4 against
  67.1 (-17 %), ankle 133.7 against 127.4 (-5 %). The knee and hip gain most.
- **Recorded as given up** in `docs/levers.md` (Pulled, 2026-12-13): brisk walking above 1.4 m/s.
- **Decision for Joe:** when to make the rest of the repo follow (below). Recommendation: one small Hephaestus brief after the loose-ends PR
  (119) merges, because it touches the same envelope code; the four research PRs pick it up when they are reviewed.

## What still leans on 1.6 m/s

Changed here: record 0049 only. Not changed, each needs a follow-up:

| Where | What it says | Follow-up |
|---|---|---|
| `sim/runs/ENVELOPE.md`, `sim/scripts/gait.py`, `sim/scripts/runs_report.py` | 1.4 and 1.6 m/s are both sizing speeds; only 0.5 is labelled "acceptance speed, not for sizing" | Label 1.6 "reference, not for sizing" like 0.5 and regenerate ENVELOPE.md (after PR 119) |
| `thread/records/lc.walk-1p6.yaml` (proposed) | "Level walking at 1.6 m/s, the faster condition above the design speed" | Mark it a reference case or retire it in the same brief |
| `decisions/0019-structural-method.md` (accepted), leg stiffness | "the 95th percentile walking load at the 1.6 m/s sizing speed" | A rule change in an accepted record: needs a new record (CONVENTIONS section 8), or Joe's amendment |
| record 0010, hip architecture (PR 103, proposed) | demand from 1.4 and 1.6 m/s strides | Re-read at 1.4 m/s when reviewed |
| records 0003 and 0014, knee (PR 102, proposed) | 1.4 and 1.6 m/s as two recurring cases; the 1.6 excess is named | Re-read at 1.4 m/s; the knee gains most |
| record 0016, ankle (PR 104, proposed) | the 1.6 m/s push-off governs (134 N m p95, 458 W) | Re-read at 1.4 m/s |
| record 0005, trunk modes (PR 100, proposed) | sizing row at 1.6 m/s | Superseded on loads by 0049; Joe plans to discard the PR |
| diagnostics (`gait_diag.py`, `gait_force_report.py`, `retarget_report.py`) | default speeds 1.4 and 1.6 | None needed: they are reports |

No gait run changes: the spec keeps all three speeds, so the 1.6 m/s rows stay computed.

## Detail

Record 0049's edits: status accepted; D1(a) walking at 1.4 m/s with the reason; D3 walking column at 1.4 m/s (469 subject-strides) and the
1.6 m/s row as reference; D3's speeds (side 1.43, twist 1.37 rad/s at 1.4) and T12/L1 walking 54.5; D4's hold_pitch figure 41.4 N m at
1.4 (44.2 at 1.6); consequences: bending over walking 70 % on flexion, 2.1 to 3.1 times on side bend, and the 1.5-factored walking demand
127 N m (162 at 1.6); a rejected option for sizing at 1.6 m/s.
