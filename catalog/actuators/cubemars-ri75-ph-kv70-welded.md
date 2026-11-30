---
schema: actuator-spec/v1
id: cubemars-ri75-ph-kv70-welded
manufacturer: CubeMars
model: RI75-PH
version: null
variant: Welded Model
kv_in_name: 70
full_name: RI75-PH KV70
series: RI-PH
series_name: RI Potting Series (potted frameless inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri75-ph-kv70-potting-frameless-torque-motor-welded-model.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: null
  rated_torque_nm: null
  rated_current_a: null
  rated_speed_rpm: null
  peak_torque_nm: null
  peak_current_a: null
  no_load_speed_rpm: 1602
- voltage_v: 48
  rated_power_w: 297
  rated_torque_nm: 1.2
  rated_current_a: 7.28
  rated_speed_rpm: 2365
  peak_torque_nm: 3.8
  peak_current_a: 24.2
  no_load_speed_rpm: 3360
mechanical:
  gearbox_type: none
  reduction_ratio: 1
  backlash_arcmin: null
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: null
  winding: delta
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 70
  kt_nm_per_a: 0.143
  ke_v_per_krpm: 15
  km_nm_per_sqrt_w: 0.203
  resistance_ll_mohm: 453
  inductance_ll_uh: 485
  rotor_inertia_gcm2: 416
  mechanical_time_constant_ms: 1.0
  electrical_time_constant_ms: 1.3
  cogging_torque_mnm: 17.193
  insulation_class: H
  insulation_withstand: 500VDC
  insulation_resistance: 100MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: false
  temperature_sensor:
    present: null
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 348
  outer_diameter_mm: 70
  length_mm: 34
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 15
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 85
  noise_db_at_65cm: null
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- 'Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.015 ''V/kRPM'', τm 0.001 ''ms'', τe 0.0013 ''ms'').'
- Resistance 453 mΩ and inductance 485 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 495 mΩ and 673 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- 'Potted stator. Variant ''Welded Model'': leads are welded (no connector).'
- The model is named '75' but the published outer diameter is 70 mm.
- Published max torque density 15 N·m/kg disagrees with peak torque ÷ mass = 10.9 N·m/kg.
---

# CubeMars RI75-PH KV70 — Welded Model

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: ? N·m rated / ? N·m peak · ? RPM rated / 1602 RPM no-load · ? A rated / ? A peak
- 48 V: 1.2 N·m rated / 3.8 N·m peak · 2365 RPM rated / 3360 RPM no-load · 7.28 A rated / 24.2 A peak
- 348 g · Ø70 × 34 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.015 'V/kRPM', τm 0.001 'ms', τe 0.0013 'ms').
- Resistance 453 mΩ and inductance 485 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 495 mΩ and 673 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- Potted stator. Variant 'Welded Model': leads are welded (no connector).
- The model is named '75' but the published outer diameter is 70 mm.
- Published max torque density 15 N·m/kg disagrees with peak torque ÷ mass = 10.9 N·m/kg.
