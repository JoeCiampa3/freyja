STATE: base 4eeddcab8d2d | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3884/3956 | dirty no

# Memo 120b: a 4× torque ceiling stands in for actuator peak, so the requirements feed actuator selection

Hephaestus, Ariadne track, follow-up to memo 120 on Joe's answers of 2026-12-14 in the thread "Define the upper arm requirements".
Written in the cloud on `origin/main` `4eeddca`, handed to Joe's clone for him to commit (his preferred route for small changes). Opus 5.5.

## Decision summary

- **The structure no longer waits on actuator selection.** Each actuator that loads the upper arm gets a torque ceiling: 4 times its
  peak demand. The arm is designed to carry that, with adr-0019's factor of 2 on top. The actuators are then chosen knowing the ceiling.
  Record: adr-0053, accepted on Joe's decisions.
- **Over the ceiling means redesign, never a software cap.** If a chosen motor's peak is above its ceiling, the upper arm's structure
  is flagged for redesign and rechecked with the real peak. Joe scrapped the software cap, which adr-0019 and adr-0036 would not have
  credited anyway.
- **The numbers:**

  | Actuator | Peak demand | Ceiling (4×) | Source of the demand |
  |---|---|---|---|
  | Shoulder pitch | 15.99 N·m | 64.0 N·m | shoulder drive map |
  | Shoulder roll | 18.30 N·m | 73.2 N·m | shoulder drive map |
  | Shoulder yaw | 6.02 N·m | 24.1 N·m | shoulder drive map |
  | Elbow | 6.34 N·m | 25.4 N·m | characterization S3 row, until an elbow map exists |

  Reference: the shoulder-lateral fall already puts 60 N·m on the shoulder interface, so these cost little structure.
- **Why 4:** across 53 catalog actuators, peak torque is 2.0 to 3.44 times rated torque, median 3.0. adr-0009 wants 1.25 times the
  demand on rated torque, so a motor that just passes has a peak near 3.75 times the demand. Joe picked 4 (card; 3 and 5 offered).
- **Also done:** the elbow selection now waits on the upper-arm requirements, and the mass record says the target moves as parts are
  placed (Joe's items 1 and 3).
- **Decisions for Joe:** none new. The 13 requirement records are still `proposed`; setting them `active` is yours.
- **What would change this:** an elbow drive map (it replaces the elbow's interim demand), or a selected motor above its ceiling.

## What changed

- `decisions/0053-actuator-torque-ceiling.md` (accepted): D1 ceiling = 4 × T_dem; D2 T_dem is the peak, not RMS, from the drive map's
  ports, or the characterization until a map exists; D3 why 4; D4 factors stack; D5 at selection, over the ceiling flags redesign and no
  software cap is credited; D6 every segment whose actuators are unselected, the upper arm first.
- `requirements/req.upper_arm.actuator_torque_ceiling.yaml` (proposed): typed value 4.0, sourced to adr-0053 D1, with the demand
  addresses cited.
- `requirements/req.upper_arm.mass_max.yaml`: statement reworded (target not frozen).
- Roadmap: `rm.v1-upper-arm-actuator-peak-req` retitled and now waits only on the requirements; `rm.v1-elbow-actuator-selected` and
  `rm.v1-shoulder-actuators-selected` wait on it and on the requirements. 229 nodes, 0 errors; the peak leaf is ready for Joe's sign-off.
- `tests/test_thread_requirements.py`: the typed-value rule now admits a typed strength value that cites a decision clause (the
  ceiling's 4), and a test pins the ceiling at 4.0.

## How "why 4" was computed

A throwaway script read every `catalog/actuators/*.md` front matter, took the largest peak torque and the largest rated or continuous
torque each entry gives, and kept the 53 entries that give both: ratio min 2.0, median 3.0, max 3.44. It is not committed; the
figure only explains a [design] number and no value is computed from it.

## Tests

- In the cloud on these files, staged, `fy test` by selection. The first pass ran 59 files: 1159 passed, 1 failed, 2797 tests in 163
  files reused, 337.3 s. The failure was `test_characterization_geometry.py::test_a_missing_input_fails_naming_the_address`. That test
  copies a subset of the repo into a temp root, and the ceiling record cites `data/drives/jnt.shoulder.json`, which the copy left out, so
  the build stopped on `requirement-source` before it reached the error the test expects. The fix adds `data/drives` to the copied
  directories, and the test's assertion is unchanged.
- The second pass ran 30 files: 556 passed and 1 skipped, with 3404 tests in 192 files reused, in 110.1 s.
- `fy state`: the STATE line above. Joe's `fy test` before his commit is the one that counts.

## Mistakes

- My first roadmap edit made the peak leaf and the elbow selection wait on each other (a cycle). `fy roadmap build` refused it; the leaf
  no longer waits on selection.
