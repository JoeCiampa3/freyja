# Body plans brief 1b (draft, for Claude Code): the ribcage as a zone inside the thorax

Draft by the ribcage-fit thread (memo 108), at Joe's choice on 2026-12-10 ("Swap in + check the cage interior"). Joe or the coordinator
commits it to `docs/briefs/architecture/` and assigns the memo number; Code never edits it after that.

## Why

Memo 108 fitted a published ribcage (BodyParts3D) to Freyja's skin. The thorax's t5 inner volume is 14.42 l, but only 8.97 l of it lies
inside the ribcage (7.44 l if her upper ribs are as narrow as the lower ones suggest), and 7.35 l (6.09 l) is left inside once the frame
is 3 mm thicker than bone. Level 0 checks the whole thorax only, so it cannot see that compute, the spine modules, the neck units and the
shoulder roll units, about 6.06 l in the leading plan, compete for the 7.35 l inside the cage (82 %, or 99 % on the narrow fit), while the
5.46 l between the cage and the shell holds only 3.09 l (breast padding, fall zones, the shoulder pitch units and their sweep).

## What changes

1. A segment may declare zones in `bodyplan/policy.yaml` or a new `bodyplan/zones.yaml` (Code proposes the schema; Joe owns the file):
   for the thorax, `inside-cage` and `outside-cage`, each with its usable volume read by address from
   `data/skeleton/ribcage_fit.json` (`/fits/<rule>/volumes/thorax/cavity_t3_l` and `outside_cage_l`), the rule named once (wide by default).
2. Every tenant in the thorax (allowances, fit-out tenants, split parts) carries an optional `zone`. A tenant with no zone counts against the
   segment only, as today. Code proposes zones for the seeded tenants; Joe accepts them (they are design choices: the roll units and the
   neck units can go either side).
3. Level 0 reports each zone's fill beside the segment's and bands the plan by the worst of the segment and its zones, with the same
   clear and tight lines (75 %, 85 %).
4. The board and the Harmonia tab show the zones.

## Gates

- G1: with no zones declared, level0.json is byte-identical to main's.
- G2: with the seed's zones as proposed, the leading plan's inside-cage fill equals the hand sum in memo 108 to 0.1 %.
- G3: a tenant naming a zone the segment does not declare is a validation error.

## Out of scope

Placement (level 1, brief 2). The narrow-versus-wide choice of the fit (memo 108 decision). Any change to the fit itself.

## Stop and ask before

Changing a policy number. Assigning a zone to a tenant without listing it for Joe. Making the ribcage file a build input of `fy test`
(it is an analysis output; read it by address only).
