# Brake spec format: `brake-spec/v1`

One power-off holding brake (one size of one product) per YAML file, `catalog/brakes/<id>.yaml`. Added for the shoulder rerun brief, Amendment 1, T7 (the yaw brake), 2026-12-03: a minimal spec, the values the yaw screen needs to judge whether a brake holds the static hold and fits a concept's box. The JSON Schema is `docs/schemas/brake-spec-1.schema.json`; `tests/test_catalog_brakes.py` validates every entry against it.

## Conventions

- **Every value is cited.** A value is `{value, source}`, where `source` names an entry of `sources` (`S1`, `S2`, ...) and the page and table. A value the vendor does not publish is `{value: null, source_needed: true}`, never a guess. A value read from one of several printed figures says which and why in `note`.
- **Power-off.** Every entry holds with its coil off: `type` is `spring_applied` or `permanent_magnet`. A brake that needs power to hold is not entered.
- **Holding torque** is the static torque at the brake's own shaft. Where the vendor prints both a nominal and a minimum guaranteed figure, the minimum is entered and the note gives the other.
- **Units are in the key name.** Inertia in g cm² (converted from kg cm² or lb in² where the vendor prints those; the note says so). Length is axial, as the note says (hub and armature included unless it says otherwise).
- `suspect_fields` lists a value that disagrees between the entry's own sources, or with the rest of the size range, kept as printed.
- The files are YAML, so every value is a thread address (CONVENTIONS section 3) and a script can hash what it reads value by value.

## Fields

```yaml
schema: brake-spec/v1
id:                    # file stem
manufacturer:
model:
type:                  # spring_applied | permanent_magnet
product_url:
sources:               # S1: {title, url, edition, pages}
holding_torque_nm:     # static, at the brake's shaft, coil off
release_voltage_v:     # nominal coil voltage
release_power_w:       # coil power at that voltage, held while released
outer_diameter_mm:     # the largest round diameter
length_mm:             # axial
mass_g:
inertia_gcm2:          # the rotating part (friction disc and hub)
max_speed_rpm:         # the vendor's maximum speed; the note gives any emergency-stop limit
bore_mm:               # OPTIONAL: the hub bore, a number or [min, max]
duty:                  # OPTIONAL: what the vendor allows it for (holding, emergency stop, dynamic)
price_usd:             # reducer-spec/v1's $defs/price: {value, currency USD, source, read} or {value: null, source_needed: true, note}
suspect_fields: []     # OPTIONAL
notes: []
```

## How the yaw screen reads it

`analysis/yaw_concepts.py` pairs every entry with every concept that passes under S-H at the basis (`data/shoulder/yaw_concepts.json#/brake`). The brake sits on the motor shaft. It holds when `holding_torque_nm` is at least the thermal factor × the static hold / N, with no efficiency credit; it fits when `outer_diameter_mm` is at most the box's diameter and `length_mm` at most the concept's unused length. The motor's speed at each basis row against `max_speed_rpm` is reported beside those two checks, not as part of them.
