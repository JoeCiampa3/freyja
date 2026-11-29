STATE: base c70f3eb24409 | brief architecture sha256:bd2d997fe5e8, ariadne sha256:2d80ce8d641d | snapshot sha256:492fe816e6d8 | tests 2607/2610 | dirty yes

(dirty: this memo, untracked when `fy state` ran.)

# Memo 71: shoulder fall arc (stroke room at the sternal joint), and memo 59's two SJC rows fixed

## Decision summary

These are geometry answers for adr-0025, from a proxy: the joint ball (R_B 29.33 mm) plus a clavicle capsule from the sternal pivot P to the SJC, moving against the reserved spine modules only. Each s_avail is therefore an upper bound. The basis-free sensitivity rows c = 25 mm and i = 0 are quoted. Stroke targets are s_res = 1.25 E / (0.6 F): 89.6 / 44.8 / 22.4 mm at 10 / 20 / 40 kN for the arm (430 J), and 112.5 / 56.3 / 28.1 mm for the lateral shoulder (540 J).

1. **Hand and arm, rotation about P.**
   - Reservations off: every direction reaches the 10 kN stroke, 89.6 mm, at θ = 29 to 46°. The fixed set is empty, so this is trivial.
   - Reservations on:
     - Forward 60 and 90°, sideways 60° and all three backward directions also reach 89.6 mm, at θ = 29.5 to 44°. Candidate cap 10 kN.
     - Forward 120 and 150° and sideways 90 and 120° give 0 mm. The member capsule binds on `part.spine.m2` at rest.
   - With the ball alone (member radius 0, a diagnostic), those four become:
     - forward 120° and sideways 90°: 89.6 mm (10 kN);
     - forward 150°: 62.4 mm (10 kN);
     - sideways 120°: 48.3 mm (20 kN).
2. **Lateral shoulder at γ = 0.**
   - A-A (telescoping member): 112.5 mm with reservations off (10 kN); 22.1 mm with them on, where the ball meets m2. **No cap fits with reservations on**: 22.1 < 28.1. The spine reservation alone decides A-A, at every c and i (19.2 to 23.7 mm across all rows).
   - A-B (shared element): 23.3 mm off, where the two members' sternal ends meet (2c − r_c,R − r_c,L). No cap fits. It is 46.4 mm at c = 35 (40 kN). With reservations on it is 0.2 mm (the member against m2), or 22.5 mm with the ball alone.
3. **Room for the axial element.**
   - P-A: member capsule radius 13.36 mm off and 8.68 mm on (memo 70, by address). At the insets it is 23.1 mm (i = 15) and 23.9 mm (i = 30) off, 8.7 to 9.1 mm on.
   - P-B: the sternal segment is 50 mm long (2c) against the 56.3 mm (20 kN) and 28.1 mm (40 kN) strokes. The largest capsule along it has radius 12.97 mm (thorax skin), 25.8 mm at i = 15 and 36.7 mm at i = 30.
4. **Shell seam.**
   - The literal measure (member samples medial of the shoulder plane, thorax sd − t): +0.24 mm at rest falling to −7.3 to −8.0 mm on every rotation path that moves.
   - The minimum sits on the member's lateral end, inside the moving module. Excluding samples inside the ball gives −7.0 to −7.9 mm for backward, sideways 60°, forward 60° and lateral γ ≥ 15° (the member leaves the thorax skin by up to 2.9 mm). It stays near zero (+0.2 to +0.7 mm) for forward 120 to 150°, sideways 90 to 120° and lateral γ ≤ 0. Forward 90° gives −3.0 mm off, +0.7 mm on.
   - The axial paths need no opening: A-A ≥ +0.23 mm, A-B −0.01 mm.
5. **The expected result.**
   - Confirmed: the lateral A-A path meets m2 after 22.1 mm (estimate about 23), below the 28.1 mm 40 kN stroke.
   - Refuted in part: "the rotation paths clear m2". 4 of 10 arm directions and the lateral γ ≤ 0 rotations bind at rest. The cause is that memo 70's on-state capsule is tangent to m2 by construction (rest margin 0.0445 mm at c = 25), not the ball.

**Decisions for Joe** (recommendations first):
- **G4 fails, 38 rows, by construction.** Recommend holding r_c at one radius in both states for adr-0025's rerun (Q1).
- **The on-state member is tangent to m2.** Recommend adr-0025 reads the ball-only diagnostic for the module and sizes the member with clearance to m2 (Q2).
- **P-B as proxied fits no cap at c ≤ 25 even without the spine modules.** Recommend P-A for the lateral axial stroke, and treat the lateral zone's cap as waiting on rm.v1-spine-reservation-decided (Q3).

**What would change this:** moving m2 (the spine placement), a source for c (the A-B and inset rows move with it), a member radius rule other than M4's, any real thorax hardware (every number is an upper bound), or crediting skin as a limit (the rotation paths drive the module 50 to 90 mm toward or through the posterior or anterior skin, and nothing here limits that).

## Findings

1. **G4 fails: 38 violations, all the same kind** (CLAUDE.md rule 4; the test is a strict xfail, below).
   - Every violation is c = 15 mm with i = 15 or 30 mm, on the A-A or A-B path.
   - There, M4's rule gives an off-state capsule radius of 24.27 mm (i = 15) or 23.49 mm (i = 30), larger than c. At rest the right member therefore overlaps its mirror across y = 0 (2c = 30 < 2 r_c), and s_avail (off) = 0, bound by the left capsule at rest.
   - The on-state capsule (7.90 or 8.29 mm) is thinner and moves: 0.5 to 23.4 mm.
   - The brief defines r_c per reservation state, so the moving set differs between the two states, and G4's premise (adding fixed items cannot raise s_avail) does not hold for that moving set.
   - Every one of the 38 has s_avail (off) = 0, bound by the left capsule at rest. I did not rerun with one radius for both states, so I cannot say G4 would pass that way.
2. **The on-state member is tangent to m2 at rest.** Its least oracle margin to m2 at rest is +0.0445 mm at c = 25 (+0.143 at c = 15, +0.021 at c = 35, i = 0). That is the M4 bisection's own margin: memo 70 sized it to touch m2's clearance.
   - Every path that moves the member's contact point toward m2 binds within 0.2 mm: the R paths for forward 120 and 150°, sideways 90 and 120° and lateral −15 and 0° at every c and i, and every A-B path with reservations on.
   - This is a property of the proxy, not of the module. The ball-only diagnostic (`diagnostic_ball_only` in the output, not gated) gives what the module alone has.
3. **A-B is limited by the proxies' own sternal ends.** With reservations off and the left set fixed, the right member's medial cap meets the left one's after δ = 2c − r_c,R − r_c,L: 23.25 mm at c = 25 (50 − 26.72 = 23.28 predicted), 2.5 mm at c = 15, 46.4 mm at c = 35.
   - This is the brief's report item (the lateral zone's A-B s_avail below 28 mm with reservations off). It holds for 49 lateral rows: A-B at c = 15 and 25 for every i, A-B at c = 35 for the insets and the tilted γ, and A-A at c = 15 for the insets (finding 1).
   - It does not block a task.
4. **θ exceeds 45° on 85 R paths** (the brief's report item: the small-arc assumption fails there). All are lateral or sideways, where the lever is short:
   - lateral γ = 0: ℓ = 55.4 mm, θ = 53.6° at 112.5 mm;
   - maximum 69.4° (lateral, c = 35);
   - sideways 90°: 45.5°.
   - No arm forward or backward path exceeds 37°.
5. **The backward A-A path ends where the member has telescoped to nothing.** g · f is about 0.3 for the backward family, so the 10 kN s_res would need δ ≈ 290 mm, beyond the member's 176.3 mm. I stop A-A there (the ball's centre at the pivot, s about 54 mm) and label the run limit. It is a definition of the path, not a tolerance; it is my choice and should be checked (Q4).
6. **Binding points that are not skin or a reserved component** (the brief's report item):
   - P-B's capsule at i = 30 (c = 15 and 25), reservations off, binds on the thorax slab's upper end, at (59.25, 0, 0.23): the CJC plane, a cut. With reservations on it binds on m1 at 36.35 mm, just under the 36.74 mm slab figure.
   - The P-A inset capsules with reservations off bind on the joint ball's surface. That is S's own boundary (thorax ∪ B), as in memo 70, not a cut.
   - No path's binding is anything but a reserved module or the left set.
7. **T1 changed the "corridor only" row more than memo 68 said.** At R1's x = −5.12 mm the ray meets `part.spine.corridor` at 164.33 mm, not the midline at 192.33 mm. The cap stays 10 kN.
8. **adr-0037 D3's rounding changes no candidate cap.** Where contact ended the path, no row's cap differs between the unrounded s_res and D3's rounded-up one (113 / 57 / 29 and 90 / 45 / 23 mm). Where the run limit ended it, the rounded comparison is not judged, because the run limit is the unrounded s_res.
9. **`field.Segment.in_region` recasts the whole region grid to float32 on every call** (CONVENTIONS section 9 rule 9: a path Joe uses, `fy envelope`). In this script it was 40 of 57 s of a profiled build. I did not change `tools/envelope`. The seam casts once and does the same interpolation, and a test pins it equal to `shoulder_room.Body.held` on 20,000 points. Fixing it in `field.py` is a follow-up for you.
10. **Run time.** One build takes 596 s (580 s for the second). The G6 test rebuilds once, so the full suite grows by about that on one worker: the full suite took 912 s on 12 workers at the T2+T3 commit (2582 passed, 28 skipped, 1 xfailed), against 659 s at T1, and `fy state`'s own run 916 s.
11. **Hook warning (pre-existing).** `rm.v1-upper-arm-char-file` names `work.upper-arm-characterization`, which is not a work item (memo 70 finding 10).

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G1 frames | pass | SJC (51.5975, −192.3300, −77.5670), 0.003 mm from `room.json`'s G-B1 point (tol 0.01). P(c, 0) 0.0026 mm from memo 70's nodes for c = 15, 25, 35 (tol 0.01). \|SJC − P\| = 185.79, 176.27, 166.81 mm against 185.8, 176.3, 166.8 (tol 0.1). Every f unit to 0.0 (tol 1e-12) |
| G2 rotation kinematics | pass | Over every R path's steps: \|SJC(θ) − P\| constant to 8.5e-14 mm; s(θ) equals the closed form to 8.5e-14 mm (tol 1e-9). Synthetic tests on six random geometries |
| G3 contact, synthetic | pass | A ball translated toward, and one rotated about a pivot into, a cylinder component (r 45, clearance 5) meet it at the analytic s within 1.1 mm (oracle sample 1 mm plus the 0.1 mm bisection). No cache |
| G4 order | **fail** | 38 rows with s_avail on > off, all c = 15 with an inset (finding 1). With no fixed item, A-A and A-B report their run limit exactly (synthetic) |
| G5 memo 59 fix | pass | R1's x −5.12 mm (memo 68: −5.12, tol 0.01). Every other value of `data/falls/room.json` unchanged against the pre-fix file; inputs hash unchanged (d4e6ad415fb6) |
| G6 determinism | pass | Two builds byte-identical (sha256 904ab56d2f18 for the committed file; the two closing builds before the cap fix also matched each other, 32a5c5f1eee9). The test's fresh build equals the committed file |

**The rotation closed form (G2).**
- Definitions: r0 = SJC − P, u_c = r0 / |r0|, a = f · (−u_c), and ℓ = |r0 × f| = |r0| √(1 − a²), the rotation axis being n = (r0 × f) / ℓ.
- Then n × r0 = (|r0|² f − (r0 · f) r0) / ℓ, so f · (n × r0) = ℓ.
- The centre at θ is P + r0 cos θ + (n × r0) sin θ, which gives s(θ) = ℓ sin θ + |r0| a (1 − cos θ).
- Writing it as |r0| sin(θ − φ0) + |r0| a, with sin φ0 = a, gives the inverse θ(s) = asin(a) + asin((s − |r0| a) / |r0|).
- The greatest stroke is |r0| (1 + a), at θ = asin(a) + 90°. That exceeded no 10 kN s_res here.

## T1: memo 59's two rows, before and after

| Row (shoulder Variants, inboard of SJC, arm moves as a block) | Before (x = −34.52 mm, mesh x less the pelvis origin) | After (x = −5.12 mm, R1's chain) |
|---|---|---|
| spine modules in the thorax | `part.spine.m1` at 146.23 mm, clearance 5, room 141.23, 10 kN, 0.20 kg released | `part.spine.m2` at 58.36 mm, clearance 5, room 53.36, 40 kN, 0 kg released |
| modules elsewhere, corridor only | the midline at 192.33 mm, room 192.33, 10 kN | `part.spine.corridor` at 164.33 mm, room 164.33, 10 kN |

The fix shares `conformed_sjc` from `analysis/shoulder_room.py` by import (commit 798c7b7). This closes memo 68 finding 3. Memo 59 drafted nothing on these rows, and adr-0044 holds every reading (a) as an upper bound, so nothing that was applied moves.

## Paths at c = 25, i = 0

The candidate cap is the lowest cap whose s_res fits within s_avail; "–" means none fits. a is the axial component (compression positive) and ℓ the lever about P. n.l. means not loaded (g · f < 0.1).

| Direction | a | ℓ mm | R off | R on | A-A off | A-A on | A-B off | A-B on |
|---|---|---|---|---|---|---|---|---|
| forward 60° | −0.07 | 175.8 | 89.6, 10 kN, 31.3° | 89.6, 10 kN, 31.3° | n.l. | n.l. | n.l. | n.l. |
| forward 90° | −0.21 | 172.2 | 89.6, 10, 33.9° | 89.6, 10, 33.9° | n.l. | n.l. | n.l. | n.l. |
| forward 120° | −0.30 | 168.1 | 89.6, 10, 36.5° | 0.1, –, m2 (member) [ball only 89.6] | n.l. | n.l. | n.l. | n.l. |
| forward 150° | −0.31 | 167.8 | 89.6, 10, 36.7° | 0, –, m2 (member) at rest [ball only 62.4, m2] | n.l. | n.l. | n.l. | n.l. |
| sideways 60° | 0.94 | 61.4 | 89.6, 10, 44.2° | 89.6, 10, 44.2° | 89.6, 10 | 21.9, –, m2 (ball) | 20.1, –, left member | 0.2, –, m2 (member) [ball only 19.5] |
| sideways 90° | 0.95 | 55.4 | 89.6, 10, 45.5° | 0, –, m2 (member) at rest [ball only 89.6] | 89.6, 10 | 22.1, –, m2 (ball) | 23.3, 40, left member | 0.2, –, m2 (member) [ball only 22.5] |
| sideways 120° | 0.71 | 124.7 | 89.6, 10, 33.5° | 0, –, m2 (member) at rest [ball only 48.3, 20 kN] | 89.6, 10 | 16.4, –, m2 (ball) | 20.1, –, left member | 0.2, –, m2 (member) [ball only 19.5] |
| backward 30° | 0.31 | 167.8 | 89.6, 10, 29.5° | 89.6, 10, 29.5° | 54.0, 20, member length | 7.1, –, m2 (ball) | n.l. | n.l. |
| backward 45° | 0.31 | 167.3 | 89.6, 10, 29.5° | 89.6, 10, 29.5° | 55.4, 20, member length | 7.3, –, m2 (ball) | n.l. | n.l. |
| backward 57.3° | 0.30 | 167.9 | 89.6, 10, 29.5° | 89.6, 10, 29.5° | 53.7, 20, member length | 7.1, –, m2 (ball) | n.l. | n.l. |
| lateral −15° | 0.86 | 90.8 | 112.5, 10, 46.4° | 0, –, m2 (member) at rest [ball only 42.6] | 112.5, 10 | 20.0, –, m2 (ball) | 22.5, –, left member | 0.2, – [ball only 21.7] |
| **lateral 0°** | 0.95 | 55.4 | 112.5, 10, 53.6° | 0, –, m2 (member) at rest [ball only 112.5] | 112.5, 10 | **22.1, –, m2 (ball)** | **23.3, –, left member** | 0.2, – [ball only 22.5] |
| lateral 15° | 0.98 | 37.9 | 112.5, 10, 57.8° | 112.5, 10, 57.8° | 112.5, 10 | 22.8, –, m2 (ball) | 22.5, –, left member | 0.2, – [ball only 21.7] |
| lateral 30° | 0.94 | 61.4 | 112.5, 10, 52.2° | 112.5, 10, 52.2° | 112.5, 10 | 21.9, –, m2 (ball) | 20.1, –, left member | 0.2, – [ball only 19.5] |
| lateral 45° | 0.83 | 97.2 | 112.5, 10, 45.2° | 112.5, 10, 45.2° | 112.5, 10 | 19.5, –, m2 (ball) | 16.4, –, left member | 0.1, – [ball only 15.9] |

The arm's sideways A-A with reservations on reaches 21.9 and 22.1 mm, just under the 22.4 mm (40 kN) stroke.

## Room for the axial element (lateral s_res: 56.25 mm at 20 kN, 28.13 mm at 40 kN)

| c | i | P-A member capsule r off / on (binds) | node ball off / on | P-B length 2c | P-B capsule r off / on (binds) |
|---|---|---|---|---|---|
| 15 | 0 | 13.75 (thorax skin) / 7.90 (m2), by address | 13.75 / 13.75 | 30 | 12.97 / 12.97 (thorax skin) |
| 15 | 15 | 24.27 (joint ball) / 7.90 (m2) | 26.61 / 26.61 | 30 | 25.83 / 25.83 (thorax skin) |
| 15 | 30 | 23.49 (joint ball) / 8.29 (m2) | 36.74 / 36.35 | 30 | 36.74 (slab end) / 36.35 (m1) |
| 25 | 0 | 13.36 (thorax skin) / 8.68 (m2), by address | 13.36 / 13.36 | 50 | 12.97 / 12.97 (thorax skin) |
| 25 | 15 | 23.10 (thorax skin) / 8.68 (m2) | 25.83 / 25.83 | 50 | 25.83 / 25.83 (thorax skin) |
| 25 | 30 | 23.88 (joint ball) / 9.07 (m2) | 36.74 / 36.35 | 50 | 36.74 (slab end) / 36.35 (m1) |
| 35 | 0 | 11.80 (thorax skin) / 9.46 (m2), by address | 11.80 / 11.80 | 70 | 11.80 / 11.80 (thorax skin) |
| 35 | 15 | 20.76 (thorax skin) / 9.46 (m2) | 23.10 / 23.10 | 70 | 22.71 / 22.71 (thorax skin) |
| 35 | 30 | 23.88 (joint ball) / 9.85 (m2) | 34.01 / 34.01 | 70 | 34.01 / 34.01 (thorax skin) |

- The i = 0 P-A radii are memo 70's (`data/shoulder/room.json#/m4/rows/<k>/<state>/capsule_radius_mm`).
- The inset rows are recomputed by M4's rule (`shoulder_room.m4_corridor`). The inset node lies 31 mm (i = 15) and 44 mm (i = 30) inside the thorax skin at c = 25, against memo 70's notch node with its 13.4 mm ball.
- The on-state member radius barely grows with the inset (8.7 to 9.1 mm), because m2 binds it, not the skin.

## Per-zone tables, every c, i, direction and state

Each cell reads: s_avail mm / candidate cap kN, what binds, then θ for R.
- "lim" means the path reached its run limit; "@rest" that it binds at s = 0.
- m2·c is m2 against the capsule, m2·b m2 against the ball; Lc and Lb are the left capsule and ball.
- [B n] is the ball-only diagnostic's s_avail.

### hand_arm

| direction | c | i | a | ℓ | R off | R on | A-A off | A-A on | A-B off | A-B on |
|---|---|---|---|---|---|---|---|---|---|---|
| forw 60 | 15 | 0 | -0.07 | 185 | 89.6/10 lim 29° | 89.6/10 lim 29° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 15 | 15 | 0.00 | 183 | 89.6/10 lim 29° | 89.6/10 lim 29° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 15 | 30 | 0.08 | 182 | 89.6/10 lim 29° | 89.6/10 lim 29° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 25 | 0 | -0.07 | 176 | 89.6/10 lim 31° | 89.6/10 lim 31° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 25 | 15 | 0.00 | 174 | 89.6/10 lim 31° | 89.6/10 lim 31° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 25 | 30 | 0.08 | 172 | 89.6/10 lim 31° | 89.6/10 lim 31° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 35 | 0 | -0.07 | 166 | 89.6/10 lim 33° | 89.6/10 lim 33° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 35 | 15 | 0.00 | 164 | 89.6/10 lim 33° | 89.6/10 lim 33° | n.l. | n.l. | n.l. | n.l. |
| forw 60 | 35 | 30 | 0.08 | 162 | 89.6/10 lim 33° | 89.6/10 lim 33° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 15 | 0 | -0.20 | 182 | 89.6/10 lim 32° | 89.6/10 lim 32° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 15 | 15 | -0.12 | 182 | 89.6/10 lim 31° | 89.6/10 lim 31° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 15 | 30 | -0.04 | 182 | 89.6/10 lim 30° | 89.6/10 lim 30° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 25 | 0 | -0.21 | 172 | 89.6/10 lim 34° | 89.6/10 lim 34° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 25 | 15 | -0.13 | 172 | 89.6/10 lim 33° | 89.6/10 lim 33° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 25 | 30 | -0.04 | 172 | 89.6/10 lim 32° | 89.6/10 lim 32° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 35 | 0 | -0.23 | 162 | 89.6/10 lim 37° | 89.6/10 lim 37° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 35 | 15 | -0.14 | 162 | 89.6/10 lim 35° | 89.6/10 lim 35° | n.l. | n.l. | n.l. | n.l. |
| forw 90 | 35 | 30 | -0.05 | 162 | 89.6/10 lim 34° | 89.6/10 lim 34° | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 15 | 0 | -0.28 | 178 | 89.6/10 lim 34° | 0.4/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 15 | 15 | -0.22 | 179 | 89.6/10 lim 32° | 0.9/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 15 | 30 | -0.15 | 180 | 89.6/10 lim 31° | 0.6/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 25 | 0 | -0.30 | 168 | 89.6/10 lim 36° | 0.1/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 25 | 15 | -0.23 | 169 | 89.6/10 lim 35° | 0.6/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 25 | 30 | -0.16 | 170 | 89.6/10 lim 34° | 0.4/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 35 | 0 | -0.32 | 158 | 89.6/10 lim 40° | 0.0/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 35 | 15 | -0.24 | 159 | 89.6/10 lim 38° | 0.6/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 120 | 35 | 30 | -0.17 | 160 | 89.6/10 lim 36° | 0.4/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 15 | 0 | -0.29 | 178 | 89.6/10 lim 34° | 0.2/– m2·c 0° [B 68] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 15 | 15 | -0.25 | 177 | 89.6/10 lim 33° | 0.5/– m2·c 0° [B 81] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 15 | 30 | -0.21 | 178 | 89.6/10 lim 33° | 0.3/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 25 | 0 | -0.31 | 168 | 89.6/10 lim 37° | 0.0/– m2·c 0° [B 62] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 25 | 15 | -0.27 | 167 | 89.6/10 lim 36° | 0.3/– m2·c 0° [B 74] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 25 | 30 | -0.23 | 168 | 89.6/10 lim 35° | 0.2/– m2·c 0° [B 90] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 35 | 0 | -0.32 | 158 | 89.6/10 lim 41° | 0.0/– m2·c 0° [B 57] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 35 | 15 | -0.28 | 157 | 89.6/10 lim 40° | 0.3/– m2·c 0° [B 67] | n.l. | n.l. | n.l. | n.l. |
| forw 150 | 35 | 30 | -0.24 | 158 | 89.6/10 lim 38° | 0.2/– m2·c 0° [B 85] | n.l. | n.l. | n.l. | n.l. |
| side 60 | 15 | 0 | 0.94 | 65 | 89.6/10 lim 42° | 89.6/10 lim 42° | 89.6/10 lim | 21.7/– m2·b | 2.2/– Lc·c [B 90] | 0.6/– m2·c [B 19] |
| side 60 | 15 | 15 | 0.95 | 58 | 89.6/10 lim 44° | 89.6/10 lim 44° | 0.0/– Lc·c @rest [B 90] | 22.0/– m2·b | 0.0/– Lc·c @rest [B 90] | 1.2/– m2·c [B 19] |
| side 60 | 15 | 30 | 0.95 | 54 | 89.6/10 lim 45° | 89.6/10 lim 45° | 0.0/– Lc·c @rest [B 90] | 22.4/– m2·b | 0.0/– Lc·c @rest [B 90] | 0.7/– m2·c [B 19] |
| side 60 | 25 | 0 | 0.94 | 61 | 89.6/10 lim 44° | 89.6/10 lim 44° | 89.6/10 lim | 21.9/– m2·b | 20.1/– Lc·c [B 90] | 0.2/– m2·c [B 19] |
| side 60 | 25 | 15 | 0.95 | 53 | 89.6/10 lim 46° | 89.6/10 lim 46° | 89.6/10 lim | 22.2/– m2·b | 3.2/– Lc·c [B 90] | 0.8/– m2·c [B 19] |
| side 60 | 25 | 30 | 0.96 | 49 | 89.6/10 lim 47° | 89.6/10 lim 47° | 89.6/10 lim | 22.6/40 m2·b | 1.9/– Lc·c [B 90] | 0.4/– m2·c [B 19] |
| side 60 | 35 | 0 | 0.94 | 57 | 89.6/10 lim 46° | 89.6/10 lim 46° | 89.6/10 lim | 22.0/– m2·b | 40.2/40 Lc·c [B 90] | 0.1/– m2·c [B 19] |
| side 60 | 35 | 15 | 0.95 | 49 | 89.6/10 lim 49° | 89.6/10 lim 49° | 89.6/10 lim | 22.4/– m2·b | 24.6/40 Lc·c [B 90] | 0.7/– m2·c [B 19] |
| side 60 | 35 | 30 | 0.96 | 44 | 89.6/10 lim 50° | 89.6/10 lim 50° | 89.6/10 lim | 22.8/40 m2·b | 19.2/– Lc·c [B 90] | 0.4/– m2·c [B 19] |
| side 90 | 15 | 0 | 0.95 | 55 | 89.6/10 lim 44° | 0.1/– m2·c 0° [B 90] | 89.6/10 lim | 22.1/– m2·b | 2.5/– Lc·c [B 90] | 0.7/– m2·c [B 22] |
| side 90 | 15 | 15 | 0.97 | 47 | 89.6/10 lim 47° | 0.1/– m2·c 0° [B 43] | 0.0/– Lc·c @rest [B 90] | 22.4/40 m2·b | 0.0/– Lc·c @rest [B 90] | 1.4/– m2·c [B 22] |
| side 90 | 15 | 30 | 0.97 | 41 | 89.6/10 lim 48° | 0.0/– m2·c 0° [B 26] | 0.0/– Lc·c @rest [B 90] | 22.8/40 m2·b | 0.0/– Lc·c @rest [B 90] | 0.8/– m2·c [B 22] |
| side 90 | 25 | 0 | 0.95 | 55 | 89.6/10 lim 46° | 0.0/– m2·c 0° [B 90] | 89.6/10 lim | 22.1/– m2·b | 23.2/40 Lc·c [B 90] | 0.2/– m2·c [B 22] |
| side 90 | 25 | 15 | 0.96 | 47 | 89.6/10 lim 48° | 0.1/– m2·c 0° [B 40] | 89.6/10 lim | 22.5/40 m2·b | 3.8/– Lc·c [B 90] | 0.9/– m2·c [B 22] |
| side 90 | 25 | 30 | 0.97 | 41 | 89.6/10 lim 49° | 0.0/– m2·c 0° [B 26] | 89.6/10 lim | 22.9/40 m2·b | 2.2/– Lc·c [B 90] | 0.5/– m2·c [B 22] |
| side 90 | 35 | 0 | 0.94 | 55 | 89.6/10 lim 47° | 0.0/– m2·c 0° [B 90] | 89.6/10 lim | 22.1/– m2·b | 46.4/20 Lc·c [B 90] | 0.1/– m2·c [B 22] |
| side 90 | 35 | 15 | 0.96 | 47 | 89.6/10 lim 49° | 0.1/– m2·c 0° [B 38] | 89.6/10 lim | 22.5/40 m2·b | 28.4/40 Lc·c [B 90] | 0.8/– m2·c [B 22] |
| side 90 | 35 | 30 | 0.97 | 41 | 89.6/10 lim 51° | 0.0/– m2·c 0° [B 25] | 89.6/10 lim | 22.9/40 m2·b | 22.2/– Lc·c [B 90] | 0.5/– m2·c [B 22] |
| side 120 | 15 | 0 | 0.72 | 129 | 89.6/10 lim 32° | 0.1/– m2·c 0° [B 50] | 89.6/10 lim | 16.6/– m2·b | 2.2/– Lc·c [B 90] | 0.6/– m2·c [B 19] |
| side 120 | 15 | 15 | 0.73 | 126 | 89.6/10 lim 33° | 0.3/– m2·c 0° [B 49] | 0.0/– Lc·c @rest [B 90] | 16.8/– m2·b | 0.0/– Lc·c @rest [B 90] | 1.2/– m2·c [B 19] |
| side 120 | 15 | 30 | 0.73 | 124 | 89.6/10 lim 33° | 0.1/– m2·c 0° [B 48] | 0.0/– Lc·c @rest [B 90] | 17.1/– m2·b | 0.0/– Lc·c @rest [B 90] | 0.7/– m2·c [B 19] |
| side 120 | 25 | 0 | 0.71 | 125 | 89.6/10 lim 34° | 0.0/– m2·c 0° [B 48] | 89.6/10 lim | 16.4/– m2·b | 20.1/– Lc·c [B 90] | 0.2/– m2·c [B 19] |
| side 120 | 25 | 15 | 0.72 | 121 | 89.6/10 lim 34° | 0.2/– m2·c 0° [B 48] | 89.6/10 lim | 16.7/– m2·b | 3.2/– Lc·c [B 90] | 0.8/– m2·c [B 19] |
| side 120 | 25 | 30 | 0.72 | 119 | 89.6/10 lim 35° | 0.1/– m2·c 0° [B 46] | 89.6/10 lim | 17.0/– m2·b | 1.9/– Lc·c [B 90] | 0.4/– m2·c [B 19] |
| side 120 | 35 | 0 | 0.69 | 120 | 89.6/10 lim 35° | 0.0/– m2·c 0° [B 47] | 89.6/10 lim | 16.2/– m2·b | 40.2/40 Lc·c [B 90] | 0.1/– m2·c [B 19] |
| side 120 | 35 | 15 | 0.71 | 116 | 89.6/10 lim 36° | 0.2/– m2·c 0° [B 46] | 89.6/10 lim | 16.5/– m2·b | 24.6/40 Lc·c [B 90] | 0.7/– m2·c [B 19] |
| side 120 | 35 | 30 | 0.71 | 114 | 89.6/10 lim 36° | 0.1/– m2·c 0° [B 45] | 89.6/10 lim | 16.8/– m2·b | 19.2/– Lc·c [B 90] | 0.4/– m2·c [B 19] |
| back 30 | 15 | 0 | 0.29 | 178 | 89.6/10 lim 28° | 89.6/10 lim 28° | 50.1/20 Lc·b | 6.7/– m2·b | n.l. | n.l. |
| back 30 | 15 | 15 | 0.25 | 177 | 89.6/10 lim 28° | 89.6/10 lim 28° | 0.0/– Lc·c @rest [B 47] | 5.8/– m2·b | n.l. | n.l. |
| back 30 | 15 | 30 | 0.21 | 178 | 89.6/10 lim 28° | 89.6/10 lim 28° | 0.0/– Lc·c @rest [B 39] | 5.0/– m2·b | n.l. | n.l. |
| back 30 | 25 | 0 | 0.31 | 168 | 89.6/10 lim 29° | 89.6/10 lim 29° | 54.0/20 lim | 7.1/– m2·b | n.l. | n.l. |
| back 30 | 25 | 15 | 0.27 | 167 | 89.6/10 lim 30° | 89.6/10 lim 30° | 45.8/20 Lc·b | 6.2/– m2·b | n.l. | n.l. |
| back 30 | 25 | 30 | 0.23 | 168 | 89.6/10 lim 30° | 89.6/10 lim 30° | 38.3/40 Lc·b | 5.3/– m2·b | n.l. | n.l. |
| back 30 | 35 | 0 | 0.32 | 158 | 89.6/10 lim 31° | 89.6/10 lim 31° | 54.0/20 lim | 7.5/– m2·b | n.l. | n.l. |
| back 30 | 35 | 15 | 0.28 | 157 | 89.6/10 lim 32° | 89.6/10 lim 32° | 46.5/20 lim | 6.6/– m2·b | n.l. | n.l. |
| back 30 | 35 | 30 | 0.24 | 158 | 89.6/10 lim 32° | 89.6/10 lim 32° | 39.0/40 lim | 5.6/– m2·b | n.l. | n.l. |
| back 45 | 15 | 0 | 0.30 | 177 | 89.6/10 lim 28° | 89.6/10 lim 28° | 51.3/20 Lc·b | 6.9/– m2·b | n.l. | n.l. |
| back 45 | 15 | 15 | 0.24 | 178 | 89.6/10 lim 28° | 89.6/10 lim 28° | 0.0/– Lc·c @rest [B 45] | 5.6/– m2·b | n.l. | n.l. |
| back 45 | 15 | 30 | 0.19 | 179 | 89.6/10 lim 29° | 89.6/10 lim 29° | 0.0/– Lc·c @rest [B 34] | 4.3/– m2·b | n.l. | n.l. |
| back 45 | 25 | 0 | 0.31 | 167 | 89.6/10 lim 30° | 89.6/10 lim 30° | 55.4/20 lim | 7.3/– m2·b | n.l. | n.l. |
| back 45 | 25 | 15 | 0.26 | 168 | 89.6/10 lim 30° | 89.6/10 lim 30° | 44.1/40 Lc·b | 6.0/– m2·b | n.l. | n.l. |
| back 45 | 25 | 30 | 0.20 | 169 | 89.6/10 lim 30° | 89.6/10 lim 30° | 33.5/40 Lc·b | 4.7/– m2·b | n.l. | n.l. |
| back 45 | 35 | 0 | 0.33 | 157 | 89.6/10 lim 31° | 89.6/10 lim 31° | 55.4/20 lim | 7.7/– m2·b | n.l. | n.l. |
| back 45 | 35 | 15 | 0.27 | 158 | 89.6/10 lim 32° | 89.6/10 lim 32° | 44.8/40 lim | 6.3/– m2·b | n.l. | n.l. |
| back 45 | 35 | 30 | 0.21 | 159 | 89.6/10 lim 32° | 89.6/10 lim 32° | 34.2/40 lim | 4.9/– m2·b | n.l. | n.l. |
| back 57.3 | 15 | 0 | 0.29 | 178 | 89.6/10 lim 28° | 89.6/10 lim 28° | 49.7/20 Lc·b | 6.6/– m2·b | n.l. | n.l. |
| back 57.3 | 15 | 15 | 0.22 | 179 | 89.6/10 lim 28° | 89.6/10 lim 28° | 0.0/– Lc·c @rest [B 41] | 5.1/– m2·b | n.l. | n.l. |
| back 57.3 | 15 | 30 | 0.16 | 180 | 89.6/10 lim 29° | 89.6/10 lim 29° | 0.0/– Lc·c @rest [B 28] | 3.6/– m2·b | n.l. | n.l. |
| back 57.3 | 25 | 0 | 0.30 | 168 | 89.6/10 lim 29° | 89.6/10 lim 29° | 53.7/20 lim | 7.1/– m2·b | n.l. | n.l. |
| back 57.3 | 25 | 15 | 0.24 | 169 | 89.6/10 lim 30° | 89.6/10 lim 30° | 40.4/40 Lc·b | 5.5/– m2·b | n.l. | n.l. |
| back 57.3 | 25 | 30 | 0.16 | 170 | 89.6/10 lim 30° | 89.6/10 lim 30° | 27.9/40 Lc·b | 3.9/– m2·b | n.l. | n.l. |
| back 57.3 | 35 | 0 | 0.32 | 158 | 89.6/10 lim 31° | 89.6/10 lim 31° | 53.7/20 lim | 7.5/– m2·b | n.l. | n.l. |
| back 57.3 | 35 | 15 | 0.25 | 159 | 89.6/10 lim 32° | 89.6/10 lim 32° | 41.0/40 lim | 5.8/– m2·b | n.l. | n.l. |
| back 57.3 | 35 | 30 | 0.17 | 160 | 89.6/10 lim 32° | 89.6/10 lim 32° | 28.4/40 lim | 4.1/– m2·b | n.l. | n.l. |

### shoulder_lateral

| direction | c | i | a | ℓ | R off | R on | A-A off | A-A on | A-B off | A-B on |
|---|---|---|---|---|---|---|---|---|---|---|
| late -15 | 15 | 0 | 0.87 | 93 | 112.5/10 lim 45° | 0.1/– m2·c 0° [B 44] | 112.5/10 lim | 20.1/– m2·b | 2.4/– Lc·c [B 112] | 0.7/– m2·c [B 22] |
| late -15 | 15 | 15 | 0.88 | 88 | 112.5/10 lim 46° | 0.2/– m2·c 0° [B 40] | 0.0/– Lc·c @rest [B 112] | 20.3/– m2·b | 0.0/– Lc·c @rest [B 112] | 1.4/– m2·c [B 22] |
| late -15 | 15 | 30 | 0.88 | 86 | 112.5/10 lim 47° | 0.1/– m2·c 0° [B 37] | 0.0/– Lc·c @rest [B 112] | 20.7/– m2·b | 0.0/– Lc·c @rest [B 112] | 0.8/– m2·c [B 22] |
| late -15 | 25 | 0 | 0.86 | 91 | 112.5/10 lim 46° | 0.0/– m2·c 0° [B 43] | 112.5/10 lim | 20.0/– m2·b | 22.5/– Lc·c [B 112] | 0.2/– m2·c [B 22] |
| late -15 | 25 | 15 | 0.87 | 86 | 112.5/10 lim 48° | 0.1/– m2·c 0° [B 40] | 112.5/10 lim | 20.3/– m2·b | 3.6/– Lc·c [B 112] | 0.9/– m2·c [B 22] |
| late -15 | 25 | 30 | 0.88 | 83 | 112.5/10 lim 48° | 0.0/– m2·c 0° [B 37] | 112.5/10 lim | 20.7/– m2·b | 2.1/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late -15 | 35 | 0 | 0.85 | 88 | 112.5/10 lim 48° | 0.0/– m2·c 0° [B 41] | 112.5/10 lim | 19.9/– m2·b | 44.8/40 Lc·c [B 112] | 0.1/– m2·c [B 22] |
| late -15 | 35 | 15 | 0.86 | 83 | 112.5/10 lim 49° | 0.1/– m2·c 0° [B 39] | 112.5/10 lim | 20.2/– m2·b | 27.5/– Lc·c [B 112] | 0.8/– m2·c [B 22] |
| late -15 | 35 | 30 | 0.87 | 80 | 112.5/10 lim 50° | 0.1/– m2·c 0° [B 36] | 112.5/10 lim | 20.6/– m2·b | 21.4/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late 0 | 15 | 0 | 0.95 | 55 | 112.5/10 lim 52° | 0.1/– m2·c 0° [B 112] | 112.5/10 lim | 22.1/– m2·b | 2.5/– Lc·c [B 112] | 0.7/– m2·c [B 22] |
| late 0 | 15 | 15 | 0.97 | 47 | 112.5/10 lim 55° | 0.1/– m2·c 0° [B 43] | 0.0/– Lc·c @rest [B 112] | 22.4/– m2·b | 0.0/– Lc·c @rest [B 112] | 1.4/– m2·c [B 22] |
| late 0 | 15 | 30 | 0.97 | 41 | 112.5/10 lim 56° | 0.0/– m2·c 0° [B 26] | 0.0/– Lc·c @rest [B 112] | 22.8/– m2·b | 0.0/– Lc·c @rest [B 112] | 0.8/– m2·c [B 22] |
| late 0 | 25 | 0 | 0.95 | 55 | 112.5/10 lim 54° | 0.0/– m2·c 0° [B 112] | 112.5/10 lim | 22.1/– m2·b | 23.2/– Lc·c [B 112] | 0.2/– m2·c [B 22] |
| late 0 | 25 | 15 | 0.96 | 47 | 112.5/10 lim 56° | 0.1/– m2·c 0° [B 40] | 112.5/10 lim | 22.5/– m2·b | 3.8/– Lc·c [B 112] | 0.9/– m2·c [B 22] |
| late 0 | 25 | 30 | 0.97 | 41 | 112.5/10 lim 58° | 0.0/– m2·c 0° [B 26] | 112.5/10 lim | 22.9/– m2·b | 2.2/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late 0 | 35 | 0 | 0.94 | 55 | 112.5/10 lim 55° | 0.0/– m2·c 0° [B 112] | 112.5/10 lim | 22.1/– m2·b | 46.4/40 Lc·c [B 112] | 0.1/– m2·c [B 22] |
| late 0 | 35 | 15 | 0.96 | 47 | 112.5/10 lim 58° | 0.1/– m2·c 0° [B 38] | 112.5/10 lim | 22.5/– m2·b | 28.4/40 Lc·c [B 112] | 0.8/– m2·c [B 22] |
| late 0 | 35 | 30 | 0.97 | 41 | 112.5/10 lim 59° | 0.0/– m2·c 0° [B 25] | 112.5/10 lim | 22.9/– m2·b | 22.2/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late 15 | 15 | 0 | 0.98 | 38 | 112.5/10 lim 56° | 112.5/10 lim 56° | 112.5/10 lim | 22.7/– m2·b | 2.4/– Lc·c [B 112] | 0.7/– m2·c [B 22] |
| late 15 | 15 | 15 | 0.99 | 24 | 112.5/10 lim 60° | 112.5/10 lim 60° | 0.0/– Lc·c @rest [B 112] | 23.0/– m2·b | 0.0/– Lc·c @rest [B 112] | 1.4/– m2·c [B 22] |
| late 15 | 15 | 30 | 1.00 | 10 | 112.5/10 lim 64° | 112.5/10 lim 64° | 0.0/– Lc·c @rest [B 112] | 23.4/– m2·b | 0.0/– Lc·c @rest [B 112] | 0.8/– m2·c [B 22] |
| late 15 | 25 | 0 | 0.98 | 38 | 112.5/10 lim 58° | 112.5/10 lim 58° | 112.5/10 lim | 22.8/– m2·b | 22.5/– Lc·c [B 112] | 0.2/– m2·c [B 22] |
| late 15 | 25 | 15 | 0.99 | 23 | 112.5/10 lim 62° | 112.5/10 lim 62° | 112.5/10 lim | 23.1/– m2·b | 3.6/– Lc·c [B 112] | 0.9/– m2·c [B 22] |
| late 15 | 25 | 30 | 1.00 | 9 | 112.5/10 lim 67° | 112.5/10 lim 67° | 112.5/10 lim | 23.5/– m2·b | 2.1/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late 15 | 35 | 0 | 0.97 | 38 | 112.5/10 lim 60° | 112.5/10 lim 60° | 112.5/10 lim | 22.8/– m2·b | 44.8/40 Lc·c [B 112] | 0.1/– m2·c [B 22] |
| late 15 | 35 | 15 | 0.99 | 23 | 112.5/10 lim 64° | 112.5/10 lim 64° | 112.5/10 lim | 23.2/– m2·b | 27.5/– Lc·c [B 112] | 0.8/– m2·c [B 22] |
| late 15 | 35 | 30 | 1.00 | 8 | 112.5/10 lim 69° | 112.5/10 lim 69° | 112.5/10 lim | 23.7/– m2·b | 21.4/– Lc·c [B 112] | 0.5/– m2·c [B 22] |
| late 30 | 15 | 0 | 0.94 | 65 | 112.5/10 lim 50° | 112.5/10 lim 50° | 112.5/10 lim | 21.7/– m2·b | 2.2/– Lc·c [B 112] | 0.6/– m2·c [B 19] |
| late 30 | 15 | 15 | 0.95 | 58 | 112.5/10 lim 52° | 112.5/10 lim 52° | 0.0/– Lc·c @rest [B 112] | 22.0/– m2·b | 0.0/– Lc·c @rest [B 112] | 1.2/– m2·c [B 19] |
| late 30 | 15 | 30 | 0.95 | 54 | 112.5/10 lim 53° | 112.5/10 lim 53° | 0.0/– Lc·c @rest [B 112] | 22.4/– m2·b | 0.0/– Lc·c @rest [B 112] | 0.7/– m2·c [B 19] |
| late 30 | 25 | 0 | 0.94 | 61 | 112.5/10 lim 52° | 112.5/10 lim 52° | 112.5/10 lim | 21.9/– m2·b | 20.1/– Lc·c [B 112] | 0.2/– m2·c [B 19] |
| late 30 | 25 | 15 | 0.95 | 53 | 112.5/10 lim 54° | 112.5/10 lim 54° | 112.5/10 lim | 22.2/– m2·b | 3.2/– Lc·c [B 112] | 0.8/– m2·c [B 19] |
| late 30 | 25 | 30 | 0.96 | 49 | 112.5/10 lim 56° | 112.5/10 lim 56° | 112.5/10 lim | 22.6/– m2·b | 1.9/– Lc·c [B 112] | 0.4/– m2·c [B 19] |
| late 30 | 35 | 0 | 0.94 | 57 | 112.5/10 lim 55° | 112.5/10 lim 55° | 112.5/10 lim | 22.0/– m2·b | 40.2/40 Lc·c [B 112] | 0.1/– m2·c [B 19] |
| late 30 | 35 | 15 | 0.95 | 49 | 112.5/10 lim 57° | 112.5/10 lim 57° | 112.5/10 lim | 22.4/– m2·b | 24.6/– Lc·c [B 112] | 0.7/– m2·c [B 19] |
| late 30 | 35 | 30 | 0.96 | 44 | 112.5/10 lim 59° | 112.5/10 lim 59° | 112.5/10 lim | 22.8/– m2·b | 19.2/– Lc·c [B 112] | 0.4/– m2·c [B 19] |
| late 45 | 15 | 0 | 0.83 | 104 | 112.5/10 lim 43° | 112.5/10 lim 43° | 112.5/10 lim | 19.2/– m2·b | 1.8/– Lc·c [B 112] | 0.4/– m2·c [B 16] |
| late 45 | 15 | 15 | 0.84 | 99 | 112.5/10 lim 44° | 112.5/10 lim 44° | 0.0/– Lc·c @rest [B 112] | 19.5/– m2·b | 0.0/– Lc·c @rest [B 112] | 1.0/– m2·c [B 16] |
| late 45 | 15 | 30 | 0.85 | 97 | 112.5/10 lim 45° | 112.5/10 lim 45° | 0.0/– Lc·c @rest [B 112] | 19.8/– m2·b | 0.0/– Lc·c @rest [B 112] | 0.5/– m2·c [B 16] |
| late 45 | 25 | 0 | 0.83 | 97 | 112.5/10 lim 45° | 112.5/10 lim 45° | 112.5/10 lim | 19.5/– m2·b | 16.4/– Lc·c [B 112] | 0.1/– m2·c [B 16] |
| late 45 | 25 | 15 | 0.85 | 92 | 112.5/10 lim 46° | 112.5/10 lim 46° | 112.5/10 lim | 19.7/– m2·b | 2.7/– Lc·c [B 112] | 0.6/– m2·c [B 16] |
| late 45 | 25 | 30 | 0.85 | 90 | 112.5/10 lim 47° | 112.5/10 lim 47° | 112.5/10 lim | 20.1/– m2·b | 1.5/– Lc·c [B 112] | 0.4/– m2·c [B 16] |
| late 45 | 35 | 0 | 0.84 | 91 | 112.5/10 lim 48° | 112.5/10 lim 48° | 112.5/10 lim | 19.7/– m2·b | 32.8/40 Lc·c [B 112] | 0.0/– m2·c [B 16] |
| late 45 | 35 | 15 | 0.85 | 86 | 112.5/10 lim 49° | 112.5/10 lim 49° | 112.5/10 lim | 20.0/– m2·b | 20.1/– Lc·c [B 112] | 0.5/– m2·c [B 16] |
| late 45 | 35 | 30 | 0.86 | 83 | 112.5/10 lim 50° | 112.5/10 lim 50° | 112.5/10 lim | 20.4/– m2·b | 15.6/– Lc·c [B 112] | 0.4/– m2·c [B 16] |

The plots are `data/shoulder/map/fall_arc_hand_arm.png` and `data/shoulder/map/fall_arc_shoulder_lateral.png` (gitignored): s_avail against c, a panel per direction, a line per path and state, with i = 0 solid and the insets fainter, and the s_res lines.

## Tolerances and choices

From the brief and the inputs file (`data/shoulder/inputs/fall_arc.yaml`):
- the steps (0.25°, 0.5 mm) and the 0.1 mm bisection on s;
- η = 0.6, the 1.25 factor and the cap series;
- the c and i rows, the four direction families and the g · f < 0.1 not-loaded rule;
- G1 0.01 and 0.1 mm, G2 1e-9 mm, the 45° flag.

Mine, each set before the closing build and none moved after it:
- **The left set's clearance is 0.** It is the proxy itself, and no record gives it a clearance.
- **The R path's fixed set has no left set,** as the brief says ("always, for the axial paths"). The member's medial end is a sphere about P, so a rotation does not move it toward the left set.
- **A-A ends at the member's length** (finding 5).
- **The R path would end at its greatest stroke |r0| (1 + a)** where the 10 kN s_res is beyond reach. That never happened.
- **The exact cull.** An item is not evaluated when its capsule lower bound (core-segment distance less both radii and the clearance) is non-negative. The sampled margin cannot be negative then, and a test checks 200 random placements.
- **The margin is the oracle's definition, evaluated with samples moved rigidly.** A test pins it to `occupancy.component_margins` to 1e-9 at rest and at two rotations, through the same rigid pose. Re-sampling at a new orientation rolls the rings and moves the margin by up to 0.034 mm, so the rigid motion is used throughout.
- **Candidate caps compare s_avail with the unrounded s_res;** D3's rounded value is reported beside it (finding 8). A path that reaches its run limit takes that s_res exactly (G2's closed form holds to 1e-13).
- **The seam's samples** are the capsule's points with y > −192.33 mm (`trunk_bodies.json#/shoulder/plane/lateral_mm`) held by the thorax region (sd and region as `shoulder_room.Body`).
- **The ball-only diagnostic** is not in the brief. It runs only where the member binds; the left set is reduced to its ball alike. It is labelled and not gated.
- **The seam figures "outside the ball"** in the decision summary are memo arithmetic at c = 25, i = 0, from the committed paths, not a gated output.

## My mistakes

1. **Rule 10.** T2 and T3 are coupled (G4 and G6 are computed from the paths), so they are one commit. I should have said so and proposed it before building; I am saying it here instead.
2. **Two early defects, caught before the commit.**
   - The first partial build reported 20 kN on paths that reached the 10 kN run limit: s(θ*) came out 1e-13 below the s_res, and s_avail was rounded before the comparison. The fix (exact s at the run limit) was written before its test, against rule 1. The test came after, and passes.
   - The backward A-A path first ran past the pivot (δ = 184 > 176 mm, a member of negative length). I bounded it (finding 5).
3. **Two of my own tests were wrong first.** The synthetic rotation contact (G3) never reached the cylinder. The margin-equivalence test compared re-sampled shapes and differed by 0.034 mm. Both were fixed in the tests; the code was unchanged.
4. **A caution, not a rule breach.** This memo's c = 25 table is transcribed by hand from the output; the per-zone tables were generated from it by an uncommitted scratch script. I corrected two transcription slips in the first table before committing (sideways A-A on had been written as 40 kN). Where they disagree, `data/shoulder/fall_arc.json` holds.

## Open, not this session's work

- `field.Segment.in_region`'s per-call cast (finding 9).
- R5 (the model-versus-envelope SJC reconciliation) and R6 (relabelling the arm and thorax regions in the hanging pose), from memo 70.
- Memo 67 finding 4 and memo 66 finding 5.

## Questions for Joe

1. **G4 (finding 1).** The brief ties r_c to the reservation state, which breaks G4's premise at c = 15 with an inset. Options:
   - (a) hold r_c at the on-state radius in both states (a member that fits beside m2 in either; recommended);
   - (b) accept G4 as failing by construction and keep the per-state rule;
   - (c) take the larger r_c only where it does not overlap its mirror.
   The test is a strict xfail (owner you, review 2026-12-13) until you rule.
2. **The member radius (finding 2).** M4's capsule is the largest that fits, so with reservations on it touches m2 at rest and cannot move toward it at all. Should adr-0025 size the member with a stated clearance to m2 at rest? Or should it read the ball-only diagnostic as the module's room, with the member as a separate requirement?
3. **P-B (finding 3).** As proxied, the shared element is limited by the two members meeting at the sternum: 23.3 mm at c = 25, below the 40 kN stroke even without the spine modules. It reaches 46.4 mm only at c = 35. Drop P-B, or keep it pending a source for c?
4. **The backward A-A end (finding 5).** Is "the member telescoped to nothing" the right end of that path, or should it stop earlier, for example where the ball meets the pivot hardware?
5. **A source for c,** still needed. The A-B and inset rows depend on it most.
