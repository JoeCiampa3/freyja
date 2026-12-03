---
id: adr-0035
status: accepted
date: 2026-12-03
links: [adr-0008, adr-0009, adr-0019, adr-0025]
---
## Context

This record closes rm.v1-map-method. adr-0009 D2 fixed the contract between the map and the sizing method and left the transform, the format and the location here. The map takes a case's trials on the model's hinge axes and returns trials in each actuator's own coordinates, sample by sample, with every transmission between actuator and hinge inside it and efficiency applied by the direction of power flow. Statistics come after the map; factors, candidate inertia and selection are adr-0009's.

Freyja's joints span three kinds of architecture, and more may emerge:
- direct drive on the hinge axis (the map is the identity, or a fixed ratio);
- one DOF through a pose-dependent transmission (a ballscrew on a lever, a linkage), where the ratio is a function of joint angle;
- coupled DOF (the hip differential, the lumbosacral joint, the shoulder gimbal of adr-0025), where each actuator's sample depends on the simultaneous samples of every hinge it serves.

The map is therefore not a static table. It is a generator run over authored descriptions of each joint's drive, regenerated whenever a demand, a transmission parameter or a coupling changes. This record fixes the method once; the maps themselves are generated files.

Settled in chat with Joe on 2026-12-03. State of play: `data/shoulder/demand.json` (memo 72) holds per-trial (τ, q̇) samples already on the gimbal axes, computed in closed form; no other joint has trials (adr-0009 Consequences: the gait extract holds only per-hinge peak statistics). The elbow's drive concept is open; Joe leans toward a miniature ballscrew.

Tags are as in adr-0008: [design], [source: ...], [source needed], [derived].

## Decision

**D1 One formulation.** Every map is a chain of elements from the joint's hinges to its actuators. Each element maps a state (positions, rates, torques or forces) on its input coordinates to a state on its output coordinates. Its kinematics are a function θ_out = h(θ_in; p) of the full input pose and its authored parameters p, with Jacobian J = ∂h/∂θ_in at each sample.
- Rates map as ω_out = J ω_in.
- Torques map by virtual work: ideal τ_in = Jᵀ τ_out, so for a square, invertible J, τ_out = J⁻ᵀ τ_in. Load sharing between coupled actuators is then fixed by J and needs no further rule.
- Efficiency is applied per element in the direction of power flow at each sample, as adr-0009 D2(c) states: demand on the output side is divided by η where the output drives, multiplied by η where it is driven.
- The chain is a composition of elements, so a joint's map is the product of its elements' maps, and every element's input and output trials are kept (adr-0009 D2(d)).

**D2 Extensibility.** Element kinds are types in a code registry. A new architecture is a new type, admitted with its tests (D8), and needs no change to this record. A type whose element has more outputs than inputs (actuator redundancy, antagonistic pairs beyond D5's cable pair) is admitted only with a load-sharing rule stated in a decision record, because J no longer fixes the shares.

The first types are:
- `direct`: identity;
- `fixed_ratio`: a constant ratio and efficiency (a belt, a gear stage outside the catalog unit);
- `ballscrew_lever`: a rotary hinge driven by a screw acting on a lever, ratio a function of joint angle, the screw's lead converting force to nut torque;
- `cable_pair`: a preloaded capstan pair, both side tensions kept as outputs (D5);
- `bowden`: a cable run whose wrap and bend friction enter as η (D6);
- `gimbal`: the model's anatomical hinges to the gimbal axes of adr-0025 D3, by its conventions;
- `differential`: two actuators sharing two hinges, for the hip, implemented when the hip architecture is recorded.

**D3 Authored transmission parameters.** Each element's parameters are authored inputs in its joint's drive file (D7), each `{value, unit, source}`, or an address where the value already lives (CONVENTIONS section 1). Changing a transmission, from cable to direct drive at the hip for instance, is an edit to that file and a rebuild. A selection run may override parameters in memory to sweep them (a what-if, as the thread's impact tool does). The committed drive file holds only the chosen values, never variants.

**D4 Where demand enters.** Demand enters at the hinge axes (adr-0009 D1). A demand computed directly in the coordinates of an element further down the chain, as memo 72's gimbal-axis trials are, may enter at that element's output. That's allowed only when the chain's elements upstream of that point reproduce the demand from hinge-axis states on a stated test set (D8). A demand file in another format enters through an adapter in the map tool. The demand file itself is not rewritten.

**D5 Cable preload.**
- (a) The preload P of a cable pair keeps both sides taut over every sample of every recurring case (adr-0009 D5c) as mapped: P ≥ max |τ| / (2r) over those samples, with r the capstan radius [design]. The map reports the slack-side margin.
- (b) Above that the slack side may go slack. The drive is not lost: the taut side carries the torque, and stiffness falls and backlash appears. Rare cases (stumble recovery, impacts) may slacken the pair [design]. Whether slack during a rare case costs recovery is a question of controller stiffness, measured on the bench, not paid for in preload now.
- (c) Tension in each side is P + τ/(2r) while both are taut, and |τ|/r once one is slack. Each side is a rated element in adr-0009 D4 wherever a catalog entry for the cable exists.
- (d) The cable's strength is sized by structure, not by this record: under an external torque the backdrivable actuator yields at its capability, so the taut side's tension is bounded near T_pk / r unless the joint is on a stop (adr-0019 D1).

**D6 Coupling and friction.**
- (a) *Geometric coupling* (for example, the roll cable's path length changing with q1 as it runs through the pitch bore) is computed exactly through h whenever the element's parameters describe the geometry. An element that leaves out a geometric effect states the omission and a bound on it.
- (b) *Friction* (wrap on a capstan, bends in a Bowden run) enters as η, from an authored coefficient with a stated range [source needed where unsourced]. The map is generated twice per element with friction: at the nominal coefficient and at the upper bound of its range.
- (c) *The flag rule.* A sizing row that passes at nominal and fails at the bound, or a row whose margin (1 − u) is smaller than an omitted effect's bound, is reported as **within the friction bound**. That is a finding for the bench, not a pass and not a fail. Exact modelling of such an effect is not pursued unless a row lands on that flag [design].

**D7 Files and location.**
- (a) **Drive file.** One authored file per actuated joint: `drives/<joint id>.yaml` (`drive/1`, schema `docs/schemas/drive-1.schema.json`). It holds:
  - the joint id (a `jnt.` thread record) and `sides`;
  - the demand cases, each with its trials' address and its entry point (D4);
  - the coupling element;
  - per actuator, its ordered chain of elements with their parameters, ending at a named **port**: the output the actuator's catalog ratings refer to.
  The candidate actuator is not named in the drive file. A selection record pairs a port with catalog entries. A built-up actuator (a frameless motor with its own screw or gear stage) has those stages as elements, and its port is the motor.
- (b) **Mirroring.** The right side is authored and the left is its mirror, as in CAD (CONVENTIONS section 3, CAD frame).
- (c) **Generated map.** `data/drives/<joint id>.json` (`drive-map/1`), generated by `fy drive map <joint id>`, tracked, banner keys, no timestamps. It holds, per case and trial, every element's input and output samples (t, θ, ω, τ) with Δt, both friction variants where D6(b) applies, and per element its ratio range and η range over the samples. It holds no statistic that depends on a candidate (adr-0009 D3).
- (d) **The viewer.** The drive file renders in the thread viewer as a chain: hinges, coupling, each element, port. Each node shows its type, its parameters with their sources, its ratio range and its η. Utilization appears beside each port once adr-0009 D8's generated specs exist. The trials are data behind the chain, not something Joe reads.
- (e) **One file per joint, not satellite files.** A real swap usually changes the coupling and the transmission together, so one file keeps it a single diff with no cross-file consistency to police. Catalog entries stay separate because joints share them.

**D8 Admission of a type.** A type enters the registry with tests that:
- (a) close the power balance at every sample of a fixture: Σ τ_in ω_in equals Σ τ_out ω_out to 1e-9 relative at η = 1, and by the D1 rule otherwise;
- (b) round-trip its kinematics where h is invertible, to 1e-12;
- (c) agree with a closed form or an independent computation on at least one case;
- (d) fail on a mutated copy (a sign flip, a transposed Jacobian).

A drive file is valid when its schema passes, every address resolves, and every element's type is admitted.

## Consequences

- The map leaves (rm.v1-elbow-actuator-map and its siblings) become artifact checks on `data/drives/<joint id>.json`, as the node anticipates. Their `done_when` edits are Joe's.
- The shoulder is the first drive file. Its concept is accepted and its demand exists, and it exercises the gimbal, a cable pair and a Bowden run at once. Memo 72's trials enter at the gimbal's output under D4. The gimbal element's reproduction of them from hinge-axis states is its admission test.
- The elbow map is no longer trivial if the elbow is a ballscrew. The `ballscrew_lever` type is built ahead of its concept so the break's upper-arm work does not wait on it. rm.v1-elbow-actuator-map's body ("trivially if driven on its own axis") is out of date.
- The leg maps still wait on simultaneous hinge-axis trials from the gait pipeline (adr-0009 Consequences), a separate brief, besides Stage 2 and their concept records.
- CONVENTIONS gains the `drives/` and `data/drives/` rows, the `drive/1` and `drive-map/1` schemas and `fy drive`, in the same commit as the schemas (CONVENTIONS section 9).
- A changed parameter in a drive file makes its map stale by hash. A stamped selection that consumed the map then shows stale in the rework queue, as any other address does.
- Open:
  - the friction coefficients' sources, μ for the roll pair included (adr-0025 Amendments);
  - a catalog home for cables, so D5(c)'s rows can close;
  - whether D5(a) should cover the factored envelope (n × demand) rather than the demand, after the first bench data on slack.

## Rejected options, and why each one died

- *Mapping per architecture class with a separate rule for each.* Three rule sets for one physics; virtual work covers all of them, and the classes differ only in h.
- *A fixed table of ratios per joint.* Pose-dependent and coupled transmissions have no single ratio, and adr-0009 D2(b) needs samples.
- *Transmission parameters fixed by each architecture record.* A selection that varies a capstan radius or a lever arm would need a new record per variant. Parameters are inputs, and the record fixes only the architecture.
- *Committed parameter variants.* They make two files that disagree, and the one read is a guess. Sweeps live in memory.
- *Satellite files per element, assembled by reference.* They invite inconsistency between coupling and transmission, and a swap becomes several coordinated edits.
- *Naming the candidate actuator in the drive file.* The drive is the transmission, and the candidate is a selection choice. Two selections compared against one drive would otherwise need two drive files.
- *Preload sized to the actuator's T_pk or to external spikes.* It doubles the taut-side tension the structure and cable carry at every cycle, for a benefit nobody can quantify before the bench. Slack is a loss of stiffness, not of the drive.
- *Exact friction modelling up front.* An open-ended model of a quantity whose coefficient is unsourced. The bound and the bench answer it with less work.
- *Re-chaining the simulation to hardware axes so no gimbal element is needed.* Rejected by adr-0025 D3 until a simulated task needs combined shoulder poses.
