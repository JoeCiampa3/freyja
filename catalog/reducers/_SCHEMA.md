# Reducer spec format: `reducer-spec/v1`

One speed reducer product per YAML file, `catalog/reducers/<id>.yaml`: one size and type (a strain-wave gear unit, a planetary gearhead), with its published ratios as rows. Joe set the format on 2026-12-02 (yaw concept brief, Amendment 1, Group B). The JSON Schema is `docs/schemas/reducer-spec-1.schema.json`; `tests/test_catalog_reducers.py` validates every entry against it.

## Conventions

- **Every value is cited.** A value is `{value, source}`, where `source` names an entry of `sources` (`S1`, `S2`, ...) and the page and table. A value the vendor does not publish is `{value: null, source_needed: true}`, never a guess. A derived value cites its inputs and says how in `note`.
- **Output side** unless the key says input: torques at the output, speeds at the input (`*_input_speed_rpm`), inertia at the input.
- **Ratio** is the nominal reduction as the vendor names it; `absolute_ratio` is the exact one. The screen uses `absolute_ratio`.
- **Units are in the key name.** Backlash is in arcmin, converted from degrees or arcsec where the vendor publishes those (the note says so).
- An entry need not list every ratio the vendor sells; its `notes` say which ratios it holds and why.
- The files are YAML, not Markdown with front matter, so every value is a thread address (CONVENTIONS section 3) and a script can hash what it reads value by value.

## Fields

```yaml
schema: reducer-spec/v1
id:                    # file stem
manufacturer:
model:
type:                  # strain_wave | planetary
product_url:
sources:               # S1: {title, url, edition, pages}
outer_diameter_mm:     # the body's largest round diameter
envelope_diameter_mm:  # the largest radial extent of any part (a square flange's diagonal), for fitting in a round room
temperature_range_c:   # [min, max]
ratings:               # one row per ratio
  - ratio:
    absolute_ratio:
    stages:
    rated_torque_nm:            # continuous / rated, output
    repeated_peak_torque_nm:    # the limit for repeated peaks (adr-0009 D6's T_rep)
    momentary_peak_torque_nm:   # the momentary limit (T_mom)
    average_torque_nm:          # optional: the limit for average torque, where published
    efficiency:                 # {value (0..1), at_input_speed_rpm, at_temperature_c, source}
    max_input_speed_rpm:
    average_input_speed_rpm:
    backlash_arcmin:            # backlash or lost motion, as the note says
    input_inertia_gcm2:
    backdrive_torque_nm:
    mass_g:
    length_mm:                  # the housing's axial length, output shaft excluded unless the note says otherwise
    price_usd:                  # OPTIONAL (the shoulder rerun brief, T2), per row because a reducer's price depends on its ratio: {value, currency, source, read}
notes: []
```

`price_usd` is the vendor's or a distributor's public price for one unit, in USD: `value`, `currency` (USD), `source` (the page) and `read` (the date it was read, YYYY-MM-DD, quoted). A unit with no public price is `{value: null, source_needed: true, note: ...}`, never a guess. Its schema is `$defs/price` in `docs/schemas/reducer-spec-1.schema.json`, which `actuator-spec/v1`'s optional `price_usd` shares.

## How Group B reads it

Reducer torque is checked against `repeated_peak_torque_nm` where it is published and against `rated_torque_nm` where it is not (Joe, 2026-12-02).
