# Actuator spec format: `actuator-spec/v1`

Each motor or actuator SKU is one Markdown file named `<id>.md`, for example `cubemars-akh70-48-v1-kv41.md`.

- **YAML front matter** (between the two `---` lines) holds all the data. Every file has the same keys in the same order. Parse this part.
- **Markdown body** is a short human summary: category banner, quick-reference line per voltage, and data notes. It is generated from the front matter and adds no new data.
- `_INDEX.md` lists every SKU in one table per category. Start there when choosing a motor.

## Conventions

- **Units are in the key name**: `_v`, `_a`, `_w`, `_nm`, `_rpm`, `_g`, `_mm`, `_n` (newtons), `_mohm` (mΩ), `_uh` (µH), `_gcm2` (g·cm²), `_ms`, `_arcmin`, `_c` (°C), `_db`, `_mnm` (mN·m). Values are plain numbers with no unit strings and no thousands separators.
- **`null` means not published / unknown.** `false` or `0` means confirmed absent.
- **Output side vs motor side:**
  - Everything in `ratings` (torque, speed, power) is at the **output** (after the gearbox, if there is one).
  - Everything in `motor` (KV, KT, KE, Km, R, L, rotor inertia, time constants) refers to the **motor rotor, before the reduction**, as CubeMars publishes it.
  - For geared units, approximate output-side values (ignoring gearbox efficiency) are: `KT_out ≈ KT × ratio`, `KV_out ≈ KV ÷ ratio`, reflected inertia `≈ rotor_inertia × ratio²`.
- **Electrical values are line-to-line** (phase-to-phase) unless a note says otherwise.
- **Data precedence**: the detailed product-page spec wins over the CubeMars overview table. Conflicts are recorded in `notes`.
- **Corrections**: if a published value has an obvious unit-label error that other parameters confirm (for example KE published in V/rpm but labelled V/krpm), the corrected value is stored and the original is quoted in `notes`. If a value looks wrong but the right value is not certain, the published value is kept, its path is listed in `suspect_fields`, and the reason is in `notes`. Check `suspect_fields` before using a value in calculations.

## Categories (`category`)

| value | meaning |
|---|---|
| `geared_actuator` | Housed actuator with a planetary gearbox, usually with an integrated FOC driver and encoder(s) (CubeMars AK, AKA, AKH). |
| `quasi_direct_drive` | Housed motor with a low-ratio planetary stage and no integrated driver or encoder listed (AKE). |
| `frameless_inrunner` | **Frameless** rotor + stator kit, rotor inside the stator (RI, RI-PH). No housing, shaft, bearings, encoder or driver. |
| `frameless_outrunner` | **Frameless** rotor + stator kit, rotor outside the stator (RO). No housing, shaft, bearings or driver. "Standard" variants include Hall sensors and a temperature sensor; "Lite" variants have neither. |
| `gimbal_motor` | Housed direct-drive outrunner (not frameless) with no gearbox and no driver (GL, GL II). |

`frameless: true` is set for both frameless categories, so you can filter on it directly.

## Fields

```yaml
schema: actuator-spec/v1
id:                 # file stem; unique
manufacturer:       # "CubeMars"
model:              # e.g. AK10-9
version:            # e.g. V3.0, or null for unversioned/original
variant:            # e.g. "With Connector", "Welded Model", "Standard (with Hall)", "Lite (no Hall)", or null
kv_in_name:         # KV in the product name. May differ from motor.kv_rpm_per_v (the measured, published KV).
full_name:          # model + version + KV
series:             # AK | AKA | AKH | AKE | RI | RI-PH | RO | GL | GL II
series_name:
category:           # see table above
frameless:          # bool
product_url:
applications:       # list of strings, or null
last_updated:       # date this file was generated
integration:
  housed:           # false for frameless
  driver:           # integrated motor driver board (true/false/null)
  gearbox:          # bool
  encoder_count:    # 0, 1, 2, or null
nominal_voltage_v:  # highest voltage that has a full rating
ratings:            # one entry per supported bus voltage; every entry has all 8 keys
  - voltage_v:
    rated_power_w:       # continuous
    rated_torque_nm:     # continuous, at output
    rated_current_a:     # DC bus/phase current as published ("ADC")
    rated_speed_rpm:     # at rated torque, at output
    peak_torque_nm:
    peak_current_a:
    no_load_speed_rpm:
mechanical:
  gearbox_type:     # planetary | none
  reduction_ratio:  # 1 for direct drive
  backlash_arcmin:  # converted from degrees where published in degrees
  back_drive_torque_nm:
  bearing_dynamic_load_n:   # output bearing basic dynamic load rating C
  bearing_static_load_n:    # output bearing basic static load rating C0
motor:
  phases:
  drive_method:     # FOC, or null if not stated
  winding:          # star | delta | null
  pole_pairs:
  slots:
  kv_rpm_per_v:
  kt_nm_per_a:
  ke_v_per_krpm:
  km_nm_per_sqrt_w: # motor constant
  resistance_ll_mohm:
  inductance_ll_uh:
  rotor_inertia_gcm2:
  mechanical_time_constant_ms:
  electrical_time_constant_ms:
  cogging_torque_mnm:
  insulation_class:
  insulation_withstand:   # hipot test, as published string
  insulation_resistance:  # as published string
feedback:
  inner_encoder:    # motor-side encoder: {type, part, resolution_bits} or null
  outer_encoder:    # output-side encoder: {type, part, resolution_bits} or null
  hall_sensors:
  temperature_sensor: {present, part}
interfaces:
  communication:    # e.g. [CAN, UART], or null
  can_connector:
  uart_connector:
  power_connector:  # if equal to can_connector, CAN and power share one connector (e.g. XT30PW (2+2)-M)
physical:
  mass_g:
  outer_diameter_mm:
  length_mm:
  hollow_bore_mm:   # through-bore / hollow shaft ID, if any
  rotor_mass_g:     # frameless only
  stator_mass_g:    # frameless only
  max_torque_density_nm_per_kg:  # as published
environment:
  operating_temp_min_c:
  operating_temp_max_c:
  noise_db_at_65cm:
price_usd:          # OPTIONAL (the shoulder rerun brief, T2): the vendor's or a distributor's public price for one unit
  value:            #   USD, or null where no public price exists (then source_needed: true and a note, in place of currency, source and read)
  currency:         #   USD
  source:           #   the page the price was read from
  read:             #   the date it was read, YYYY-MM-DD, quoted
extra: {}           # model-specific fields that are not in the schema
suspect_fields: []  # dotted paths of values that look wrong
notes: []           # source conflicts, conversions, assumptions
```

## Price

`price_usd` is optional, so an entry without it stays valid and the key-order rule of `tests/test_catalog_reducers.py` ignores it. Its shape is `$defs/price` of `docs/schemas/reducer-spec-1.schema.json`, the one definition for both catalogs. A concept's total price in `analysis/yaw_concepts.py` sums the parts that have one and names the parts that do not; a built-up pair counts its kit twice. Where no public price exists, write `{value: null, source_needed: true, note: ...}`, never a guess.

## Adding a new SKU

Copy any existing file, keep every key, set unknowns to `null`, and record any conflicts or conversions in `notes`. Then add a row to `_INDEX.md`.
