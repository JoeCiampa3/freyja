# Resume note: dg-011-cfrp-method

State: finished, `phase: j2-awaiting-joe`. Three Athena rounds (the cap). Nothing is running.

- Read first: `docs/memos/memo140-cfrp-method.md`, then `report.md`, then `package/0019-amendment-cfrp-draft.md`.
- Rerun everything: `python experiments/dg-011-cfrp-method/package/scripts/run_all.py` (about 1 minute), then
  `python -m pytest experiments/dg-011-cfrp-method/tests/test_cfrp_method.py` (about 3 minutes; it reruns the scripts).
  Needs the repo's `requirements.txt` in a venv.
- If Joe reopens it: the open items are in the draft's Consequences (blind forged compression test, fatigue past 1e6 cycles,
  holes in compression at another size, a shear or two-axis case, corner and bearing coupons, hand-layup scatter).
- Direct downloads of the sources are blocked in the cloud; every number is `fetch-summary`. A PC job to pull the raw files is
  question 4 of the report.
