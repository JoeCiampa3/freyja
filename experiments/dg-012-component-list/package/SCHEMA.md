# dg-012 package data schema (shared by every helper; `scripts/score.py` enforces it)

All lengths mm, volumes litres, masses kg, torques N m at the stated shaft, speeds rad/s. One side for a bilateral segment.
Segment ids are Harmonia's: seg.thorax, seg.abdomen, seg.pelvis, seg.thigh, seg.shank, seg.foot, seg.upper_arm, seg.forearm,
seg.hand, seg.head_neck. The shoulder joint's own parts go in `seg.thorax` with `zone: shoulder` (Harmonia has no shoulder segment).

## `data/components/<segment>.yaml`: a list of rows

    - id: thorax.frame                 # unique, <segment-short>.<slug>
      segment: seg.thorax
      part: "Ribcage and sternum at bone size"
      count: 1                         # per side in a bilateral segment
      shape: {type: cylinder, diameter: 107.5, length: 43.5}
             # or {type: box, size: [x, y, z]} | {type: tube, od: , id: , length: } | {type: ring, od:, id:, width:} | {type: volume}
      volume_l: 0.98                   # required unless the shape gives it (cylinder, box, tube, ring are computed by the scorer)
      mass_kg: 2.5
      range:                           # optional. Use it wherever the size depends on the arrangement (Joe, 2026-12-22: bones above all)
        - {assumes: "CFRP tube housing the actuator", volume_l: 0.02, mass_kg: 0.15}
        - {assumes: "solid aluminium beam beside the actuator", volume_l: 0.11, mass_kg: 0.30}
      located_by: "axis: jnt.hip"      # "axis: <joint>" | "neighbour: <row id>" | "free" | "skeleton" (place fixed by the fitted bones)
      source: "bodyplan/allowances.yaml#seg.thorax/frame"   # a repo path (with address), a URL, or scripts/<name>.py -> data/derived/<file>#<key>
      source_kind: repo                # repo | maker | fetch-summary | derived | estimate | none
      status: settled                  # settled | estimated | unknown
      blocker: ""                      # required when status is unknown: exactly what blocks a size
      depends_unreviewed: []           # any of [memo137, memo139]
      case: []                         # optional: only present in these cases, e.g. [neck-moves], [battery-700]
      option_of: ""                    # optional: the shortlist option id this row belongs to (rows of alternatives are not summed together)
      obtain: buy-single               # buy-single | in-house | moq | custom-outsourced | unknown | n/a (n/a: not a thing to obtain, e.g. empty room)
      in_harmonia: "yes"               # "yes" | "no" | "volume-only" | "stand-in"
      note: ""

Rules. `maker` means the number was read by you from the maker's own page or PDF text; `fetch-summary` means it came through a summarising
fetch (WebFetch): say so, the ticket demands it. `derived` must name a script in `scripts/` and a file under `data/derived/` that holds
the number. `settled` needs Joe's decision on record (an accepted record, or a dated "Joe chose" in a repo file) AND a sourced size.
Nothing from a proposed record (0010, 0003, 0014, 0016, 0041, 0057, 0027) is `settled`.

## `data/shortlists/<joint>.yaml`

    joint: jnt.hip.axis1               # one file per driven axis or per group driven as one
    segment_hosts: [seg.pelvis, seg.thigh]
    load_basis:
      record: "decisions/0010 (proposed, branch ...)"   # and its status, checked
      rows: "data/load_basis/<helper>.yaml#jnt.hip.axis1"   # margins.py reads the key after #
      note: "1.4 m/s only (0050); ..."
    concept: ""                        # for shoulder/elbow/neck: which surviving concept this file sizes. One file per concept.
    options:                           # at most three
      - id: hip1.ake90-cable3
        motor: {name: "CubeMars AKE90-8 KV35", catalog: catalog/actuators/cubemars-ake90-8-kv35.md, count: 1}
        drivetrain: {type: cable, ratio: 2.6, efficiency: 0.95, parts: "..."}   # type: direct | screw | cable | belt | gear | mixed
        margins:                       # utilization u = factor x demand / capability, pass at u <= 1 (adr-0009 D4). Every one from a script.
          envelope: {u: 1.12, script: scripts/margins.py, derived: "data/derived/margins/<this file's stem>.json#hip1.ake90-cable3/envelope/u"}
          recurring_peak: {...}
          tail: {...}
          thermal: {...}
          life: {u: null, why: "no life rating in the catalog entry"}
        set:                           # the five things; each a list of component row ids (rows carry option_of: this id) or "none needed: why"
          motor: [thigh.hip2-motor]
          drivetrain: [...]
          driver: [...]
          mount: [...]
          bearings: [...]
        passes: false
        miss: "envelope 1.12: 12 % over on 0.3 % of strides at 1.4 m/s"
        lever: "what would close it"
        obtain: buy-single

## `data/load_basis/<helper>.yaml` (merged by margins.py; keys unique across files)
One entry per joint axis: the torque/speed rows used, each with its source (record, file, script), the walking speed, and whether a
per-sample trial set exists in `data/trials/` (then margins.py runs the envelope row on samples) or only peak rows (then only the
peak, tail and, where an RMS exists, thermal rows can close; adr-0009 D1).

## Frozen (ticket): T_rep = T_cont for every geared unit (no repeated-peak credit); no CubeMars number beyond its data sheet;
1.4 m/s is the only sizing walk (0050); spine loads 0049; ceiling 0053; no outsourced custom parts.

### load basis entry

    jnt.knee:
      class: balance                   # balance | task (adr-0009 D4 classes)
      cases:
        - name: walk-1p4
          recurrence: recurring        # recurring | rare (rare enters only the tail row)
          continuous: true
          trials: data/trials/knee_1p4.npz    # arrays torque[n_trials, n_samples], speed[...] at the JOINT (N m, rad/s), NaN padded; scalar dt (s)
          source: "..."
        - name: stairs-literature
          recurrence: recurring
          rows: [{torque: 103, speed: 0.0, note: "..."}]   # single peaks: one one-sample trial each
          rms_torque: null             # give one only if the source does
          source: "..."

A pose-dependent chain (screw and crank, slider-crank, turned hip axes) cannot use a constant ratio: write your own mapping script in
`scripts/`, save the mapped trials per case as npz in ACTUATOR-output coordinates (total over all units on the shaft; margins.py divides by
`motor.count`), and give `drivetrain: {type: ..., premapped: {<case name>: data/trials/<file>.npz}}`. State eta and where it was applied.
Run `python scripts/margins.py --only <your shortlist file stem>`; it writes `data/derived/margins/<stem>.json`.
