# Audit 1: baseline

Base: origin/main at 2cf91696686a. Previous audit: none (this is the baseline). Nightly log: absent.
Auditor: Heimdall (Sonnet 5.5), from docs/agents/heimdall-prompt.md.

## Summary

- Baseline audit, 10 findings, none high. The repo is in better shape than the criteria assume: no absolute path or build timestamp in a tracked artifact, no `active` record created by Code (20 active, all from Joe's T7 seed commit), no secret, no CRLF file, no xfail without a reason, catalog entries carry sources, 0 errors from `fy roadmap validate` and `fy thread validate`.
- Biggest gap is the generated-JSON contract of CONVENTIONS section 4: 8 files in `data/envelope/` lack `generated_by`, `inputs`, or both (findings 1 and 2).
- `CLAUDE.md` says the tracer cannot follow 3 files; `docs/STATE.md` lists 5 (finding 5). Nightly timing figures lag the newest full run by 9% (finding 7).
- `sim/benchmarks/walk_reference.json` is the one stale record and its check is SKIP (finding 6).
- The roadmap has 13 `done-out-of-order` warnings, all behind one node, `rm.v1-upper-arm-characterized` (finding 3).
- Criterion 4 not reached. The validators were run with the sibling checkout's `.venv` interpreter because the audit checkout has none; `git status` stayed clean.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `data/envelope/corridor_result.json`, `hip_registration.json`, `reservations_result.json`, `trunk_offsets.json` | Have `generated_by`, no `inputs` key (CONVENTIONS 4), so staleness cannot be a hash mismatch. See Detail 1. | medium | Hephaestus brief |
| 2 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | First two have neither `generated_by` nor `inputs`; last two have `inputs` only. README names their generators. See Detail 2. | medium | Hephaestus brief |
| 3 | 2 | `roadmap/nodes/rm.v1-thread-viewer-*.md` | `fy roadmap validate`: 0 errors, 13 warnings, all `done-out-of-order` against `rm.v1-upper-arm-characterized`. See Detail 3. | medium | Joe |
| 4 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | The row names `bench/`; `git ls-files bench` is empty and the directory does not exist. | low | no action |
| 5 | 3 | `CLAUDE.md:17` | Says the tracer cannot follow "3 files"; `docs/STATE.md` says "untraceable, run every time: 5 files". See Detail 5. | medium | Hephaestus brief |
| 6 | 3 | `sim/benchmarks/walk_reference.json` | `snapshot_sha256` 492fe816e6d8, current a5b1487ee863; `docs/STATE.md` lists it as the 1 stale record and `check.sim.walk_reference` is SKIP. | medium | Joe |
| 7 | 3 | `CLAUDE.md:19` | Full-run figure 2951 s (4 workers) from memo 88; memo 92 measured 3204.5 s, 184 files, 4 workers (+8.6%). See Detail 7. | low | Hephaestus brief |
| 8 | 1 | `data/envelope/reference_densities.json` (`note`) | Note says "edition and page are blank until Joe fills them" but the file holds `"edition": "5"`, `"page": "71"`. | low | Hephaestus brief |
| 9 | 5 | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `sim/scripts/retarget_report.py`, `sim/scripts/validation/sprint1/*.py` (3), `tools/run_viewer.py` | Module stem is named in no tracked file outside `docs/memos/` and `docs/briefs/`. See Detail 9. | low | Joe |
| 10 | 5 | `analysis/arm_speed_sources.py:39` | `DEG = math.pi / 180.0` beside `tools/cad/units.py:18` `RAD_PER_DEG`, which CONVENTIONS calls the one unit-conversion module. | low | Hephaestus brief |

## Since the previous audit

None: this is the baseline.

## Detail

1. Reproduce: run a Python loop over `git ls-files 'data/*.json'`, json-load each, and print the files whose top-level dict lacks `generated_by` or `inputs`. Output for these four: `generated_by` present, `inputs` absent. The writers are in `tools/envelope/cli.py`, lines 165, 186, 250 and 297 (each sets `generated_by` only). Other envelope products carry both (`arm_bodies.json`, `trunk_bodies.json`, `trunk.py:160`). CONVENTIONS section 4: JSON "carries top-level `generated_by` and `inputs` keys". Severity is medium, not high, because the staleness of these four is not guarded by a hash. No wrong number was shown.

2. Same loop. `v2_prediction.json` and `leg_R_trial.json` have neither key. `v2_check.json` and `sculpt_attribution.json` have `inputs` and no `generated_by`. `data/envelope/README.md` lines 28-29 name their generators (`analysis/makehuman_v2_check.py`, `analysis/makehuman_attribution.py`, `fy envelope build` and `gates`). `data/envelope/body_density.json`, `reference_densities.json`, `dumas2015_table1_female.json`, `data/makehuman/mhm_sources.json` and `ruler_measures.json` also lack both keys, but CONVENTIONS lists them as authored or transcribed, so they are not filed. I did not check whether `ruler_measures.json` is written by a script.

3. Reproduce: `python tools/fy roadmap validate | grep -c done-out-of-order` prints 13. Every line ends `blocker rm.v1-upper-arm-characterized is not`. Nodes marked done while the blocker is open: the `rm.v1-thread-viewer-*` family. The warnings are not errors, so the roadmap workflow passes. They hide any real out-of-order case that appears later.

5. `CLAUDE.md:17`: "A no-op still runs the 3 files the tracer cannot follow". `docs/STATE.md`: `untraceable, run every time: 5 files: tests/test_landmark_picker.py, tests/test_roadmap_viewer.py, tests/test_roadmap_viewer_ui.py, tests/test_testkit_untraceable.py, tests/test_thread_validate.py`. The 12 s no-op projection in `CLAUDE.md` (memo 90) is therefore probably low; I cannot say by how much.

7. Memo 91 measured a literal `--all` at about 51 min wall (183 files, 4 workers), within the "about 50 minutes" in CLAUDE.md. Memo 92 line 175 says its 3204.5 s run was changed-mode, not a literal `--all`, so it did not update CLAUDE.md. Memo 98 measured 5498.4 s at 2 workers in a cloud container (197 files), a different machine. The figures at `CLAUDE.md:17-18` are still labelled "projected ... not yet measured". Low: no result is affected.

9. Reproduce: for each tracked `.py` under `tools/`, `analysis/`, `sim/scripts/`, `sim/controllers/`, `checks/`, search all tracked text files for the stem with `\b` boundaries, excluding `docs/memos/` and `docs/briefs/`. Seven files return no hit. `docs/briefs/architecture/thread-viewer-brief1.md:493` already lists `sim/archive/` and `tools/run_viewer.py` as Joe's to classify or untrack. `sim/scripts/validation/sprint1/static_grav_check.py` is named only in `docs/memos/memo77-assets/unmarked-files.md`. I did not run any of them, so I cannot say whether they still work.

## Not reached

- Criterion 4 (test-time regressions from the nightly run): `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed to the repo. No finding filed.
- No build was run (`fy thread build`, `fy roadmap build`, `fy state`, `fy test`). Drift in criterion 3 was judged from banner hashes and from `docs/STATE.md`, not from a rebuild. I did not diff every generated file against its generator. I did not search `git log -p` for hand edits to generated files.
- `fy roadmap validate` and `fy thread validate` ran with the interpreter of the sibling checkout `../freyja/.venv`, because the audit checkout has no `.venv`, and wrote nothing (`git status --porcelain` stayed empty). `fy thread validate` printed 36 records, 2 work items, errors 0.
- Provenance of numbers in `decisions/*.md` and `thread/records/*.yaml` was only sampled (empty `source:` lines, `source_needed`, banner keys). The catalog was checked for a URL or source key per file, with no gaps. I did not check typed copies of a value that exists elsewhere (CONVENTIONS section 1), beyond one search for angle-conversion constants.
- The 14 failing tests in `docs/STATE.md` are listed in memo 98 as failing on main and are not re-reported.
- `docs/agents/heimdall-prompt.md` and `tools/ui/agentsview.py` (the Agents tab parser) are not on `origin/main`; the charter and memo 98 say they arrive in Part B. Not filed. The audit's table format follows the prompt as given to this run.
