# The standing frozen list

The single source every Daedalus goal ticket references (agent team brief 1, T2 and Decision 3; brief 2 keeps it unchanged). A frozen item is a
wall: a candidate that crosses one is excluded and recorded as excluded, never traded. A ticket may add items for its goal; it never removes
one. Anything not listed here or in the ticket is negotiable, and every crossing is costed in the report. Changing this file is a stop-and-ask
(brief 2, Stop and ask before).

| Item | What is frozen | Source |
|---|---|---|
| The body envelope | The committed MakeHuman sculpt is the skin (`data/makehuman/freyja-body-v4.obj`, the baseline since adr-0065). The inner envelope is the skin offset by the depth of its body region (`data/envelope/skin_depth/`, or one thickness t where the ticket gives it) on the 2 mm signed-distance grid; neutral-pose containment uses the union of adjacent bodies at joints | `decisions/0007-envelope-extraction.md` D4 (t) and D5 (union at joints); `decisions/0065-female-skeleton-and-regional-skin.md`; `CONVENTIONS.md` section 2, `data/makehuman/` |
| The aesthetic invariants | Slim legs, the specified pelvic dimensions and a 0.68 waist-to-hip ratio. Mechanisms fit inside the form; they do not reshape it | `docs/OVERVIEW.md`, first list ("The aesthetic envelope is a hard constraint"). The sheet carries the dimensions; if the sheet and OVERVIEW disagree, that is a finding for Joe, and neither is picked |
| Accepted decisions | Every record in `decisions/` whose front matter says `status: accepted` (22 records on 2026-12-08: 0001, 0002, 0004, 0006 to 0009, 0019, 0021, 0022, 0024, 0025, 0035 to 0040, 0042, 0044 to 0046) | `decisions/*.md`, the `status:` line; read it at the goal's start, not from this count |
| The sheet and machine config | The Freyja Anthropometric Reference sheet, `sim/local_config.json`, credentials and keys: never touched | `CLAUDE.md` rule 2; `CONVENTIONS.md` section 9, rule 3 |
| Joint limits | The model's joint ranges as read from `sim/models/freyja.xml` (generated from the sheet by `fy build`) | `sim/models/freyja.xml`; `CONVENTIONS.md` section 1 ("Downstream reads the snapshot, not the sheet") |
