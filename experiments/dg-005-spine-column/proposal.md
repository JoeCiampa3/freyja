# dg-005-spine-column: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-005-spine-column.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill
criterion and the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

Every number here is a P1 back-of-envelope figure from the pinned inputs (`inputs/`), to be replaced by the package's scripts in P2. Loads:
`inputs/0049-spine-load-basis.md` and `inputs/spine_articulation.json` (PR 120 at 9763a195). Geometry: `data/skeleton/spine_column.json`.

## What P1 found before any script

Three first-order results shape the plan. Each becomes a claim in P2.

1. **The disc does not see the 143 N m.** The moment a disc carries is its own elastic moment, k x angle, because the tendons carry the load.
   A disc stays closed when that elastic moment is under N x a / 4 (N the total squeeze, a the disc's half-depth; a/6 for a thin confined
   pad). With N = 1.5 kN and a = 14 mm that is 5 N m. So the pre-tension question in the ticket (A1) has a different answer from the one the
   doc expects: lift-off is set by how stiff the disc is, not by the governing load.
2. **A single solid rubber disc cannot be soft in tilt and stiff in squeeze.** For an unbonded solid pad the two stiffnesses are tied:
   k_tilt = k_squeeze x a^2 / 4. A lumbar disc that stays closed at 10 degrees must be pre-squeezed by a x angle = 2.4 mm. Under the
   governing tendon force (2.9 kN on top of about 1.5 kN) it then squashes about three times further. Five lumbar discs give roughly 9 mm of
   column shortening, which lets the trunk nod about 10 degrees at a 50 mm lever. The doc's 2 to 3 degree nod estimate counts cable stretch
   only. At the four junction levels (2 degrees each way) the same sum gives 0.4 mm per disc, which is workable.
3. **Under load the stops set the shape, not the discs.** Through-cables and a tendon at a fixed lever put the same moment on every level.
   The load does not: at a 90 degree lean the moment is 143 N m at L5/S1, 101 at the model's thoracolumbar joint and about 65 at T9/10. The
   mismatch (tens of N m) is about ten times what a closed disc can resist (about 5 N m), so levels run to their stops in sequence. A
   tendon whose lever tapers with the load profile (about 25 mm at T9/10 to 55 mm at L5/S1) removes most of the mismatch in a lean. Upright
   reaching (34.9 N m at L5/S1, 31.3 at the thoracolumbar joint, nearly uniform) then carries a residual of about ±12 N m.

## Scoring vector (ticket: proposed in P1, never collapsed)

The ticket's seven entries, as written, plus four that P1 shows are needed. A candidate is a cable pattern, a disc set, a pre-tension, a set
of stop angles and a twist drive.

| id | entry | unit | source of the limit |
|---|---|---|---|
| s1 | each level's stiffness share error against its in-vivo range share, per axis | % | ticket: ±25 % `[design]` |
| s2 | margin to disc lift-off at record 0049's governing single-axis moments, splints off | ratio | ticket: >= 1.0 |
| s3 | largest disc edge strain at full in-vivo range | % | sourced in P2 for the elastomer |
| s4 | largest cable bend at a tube exit against the cable's rated bend radius | ratio | maker's minimum, sourced in P2 |
| s5 | part count and distinct-part count | count | none |
| s6 | column mass | kg | none |
| s7 | fits inside the fitted vertebra outlines and the body envelope | yes/no, mm | memo 115's column, frozen envelope |
| s8 | column shortening under the governing tendon force, and the trunk nod it allows | mm, deg | added; compare the doc's 2 to 3 deg |
| s9 | largest level moment mismatch under load against what the passive joint can resist | ratio | added |
| s10 | tension lost along a tendon to friction at the tube exits, full range | % | added |
| s11 | largest stress in a printed vertebra (body, tube bore, stop face, anchor) | MPa | sourced in P2 for printed filament |

## Approaches

### A1. Audit the doc's claims (ticket part A)

- **Idea.** One script per claim group, first order, each number traced to a source or tagged `[design]`. Verdict per claim: holds, wrong
  (with the corrected number) or untested (with the test).
- **Scorer.** The ticket's A scorer: a governing number and its source per claim.
- **Kill.** None: every claim gets a verdict.
- **Cost.** About 90 minutes, mostly sourcing (elastomer limits, cable bend and creep data, universal joint ratings).

### A2 (K1). The column as drawn (baseline)

- **Idea.** A solid unbonded rubber disc at every level, through spring cables, tendons at a fixed lever, front rims as the flexion stop, a
  chain of universal joints up the centre line. First moving level T9/10, with T8/9 and T7/8 as variants.
- **Expected scorer behaviour.** Passes s2 as the ticket words it (closed at the governing moments, because the tendon force itself
  squeezes the discs). Fails s8 by a wide margin in the lumbar spine and s9 everywhere under load. The centre shaft does not fit the T10 to
  T12 bodies (s7): a 16 mm joint in a body about 24 mm deep.
- **Kill.** s8 over 3 degrees of nod with every disc material tried, or s3 over the sourced limit at every thickness that fits.
- **Cost.** 60 minutes. It is the reference every other row is compared with.

### A3 (K2). Split the disc's two jobs (the candidate P1 expects to win)

- **Idea.** Keep Joe's cables, tubes, pockets and unbonded replaceable parts. At the five lumbar levels, replace the solid disc with a hard
  centre pivot (carries the squeeze, sets the nod) inside a soft rubber ring (sets the share, pre-squeezed by the pocket depth, not by the
  cables). At the four junction levels the plain disc stays, because the angles are small. Taper the back tendon's lever with the load
  profile. Flexion stop: compare front rims with a per-level check strap. Twist: compare a full-length shaft, a shaft in the canal, a short
  shaft through the junction with the lumbar facets carrying torque, and a single twist joint.
- **Expected scorer behaviour.** s8 falls to about 1 degree. s3 is met with a ring 12 to 16 mm thick sitting in pockets. s9 improves about
  three times with the taper. s5 rises (two parts per lumbar level instead of one).
- **Kill.** The ring cannot meet s3 and s1 together inside the fitted disc spaces plus pocket depth, or pivot friction under 4.4 kN is larger
  than the ring's elastic moment (then the share is set by friction).
- **Cost.** 150 minutes.

### A4 (K3). The named fallback: ball joints with per-level springs

- **Idea.** A ball joint at every level, the cables kept as connection and squeeze, per-level springs for the share.
- **Expected scorer behaviour.** Best s8 and s2 (nothing to lift off). Worst s5. The share needs springs at every level, which is the part
  count Joe wanted to avoid.
- **Kill.** None needed: it is scored to the same depth as K2 so the two can be compared, as the ticket asks when the lead concept changes.
- **Cost.** 45 minutes on top of K2 (K2's lumbar levels are this joint with a rubber ring as the spring).

### Cable patterns (scored inside K1 and K2)

Joe's three examples and one added: (P4) front, back and one each side; (P2+2) two on each side; (P6) two front, two back, one each side;
(P4+4) four corner spring cables for the squeeze plus four tendons on the axes for the drive. P1's view: a cable cannot be both the soft
spring that keeps the squeeze steady and the stiff tendon that holds a pose, so springs and tendons are separate cables. A spring in series
with a tendon at 100 N/mm and a 50 mm lever gives 250 N m/rad, which is 33 degrees of sag under 143 N m.

## Pruned in P1

| Approach | The number that killed it |
|---|---|
| Hard solid disc (stiff in squeeze, for example 10 kN/mm) | At 1.5 kN it is squeezed 0.15 mm, so its edge opens at 0.15 / 14 mm = 0.6 degrees. Beyond that it rocks on its edge, the restoring moment stops rising (N x a at most, 21 N m), and the share between levels is undefined |
| Spiral tendons for twist (doc option B) | A half-turn spiral at 28 mm radius over 260 mm has an effective lever of 9 mm: 1.8 kN for 17 N m. Friction over the half-turn at 0.1 loses 27 % of the tension top to bottom (37 % more at the motor end than the far end), so the torque is not the same at every level. Side bend and twist share a cable length, so each disturbs the other |
| A plain torsion rod up the centre | Steel 6 mm: bending strain 1.9 % at L4/5's curvature (limit about 0.7 %). Nitinol 8 mm survives the bend but winds up 29 degrees under 17 N m over 300 mm |
| A spring in series with each tendon (cables as both spring and drive) | 33 degrees of sag under the governing bend (above) |
| Per-level actuation | Frozen: one actuator per axis |
| Bonded discs (the doc's route 3) | Not pruned on numbers: Joe moved to unbonded parts. It stays as one reference row, because bonding is the only thing that lets a disc carry tension |

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

**Answered by Daedalus under Joe's standing rule of 2026-12-09** (Daedalus answers J1 himself with the reasoning recorded; no card mid-run;
relayed in the dispatch prompt for this run, memo 118).

- A1: approve. First.
- A2 (K1): approve. Second. It is the doc's concept and the ticket's subject, so it is scored in full even though P1 expects it to fail s8.
- A3 (K2): approve. Third.
- A4 (K3): approve. Fourth, to the same depth as K2. The ticket requires the fallback to be checked when the lead concept changes, and K2 changes
  the disc.
- Cable patterns P4, P2+2, P6 and P4+4: approve, scored inside K1 and K2.

Reasoning. The ticket's objective is a spec Hephaestus can build from, so the run has to end on one buildable candidate with numbers per
level, not on a list of doubts. P1's three results say the doc's column needs one structural change (the disc's two jobs split in the
lumbar spine) and one free one (the tapered lever). Both keep every frozen item and every one of Joe's decisions in the doc's table: cables
as the connection, unbonded replaceable parts in pockets, one actuator per axis, stops on the vertebrae, printed vertebrae. K2 crosses one
negotiable item (disc material, shape and hardness) and possibly a second (the twist drive); each crossing is costed in the report. The
four added score entries (s8 to s11) do not loosen any gate: s1 to s7 are scored exactly as the ticket words them.
