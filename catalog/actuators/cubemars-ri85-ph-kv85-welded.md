---
schema: actuator-spec/v1
id: cubemars-ri85-ph-kv85-welded
manufacturer: CubeMars
model: RI85-PH
version: null
variant: Welded Model
kv_in_name: 85
full_name: RI85-PH KV85
series: RI-PH
series_name: RI Potting Series (potted frameless inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri85-ph-kv85-potting-frameless-torque-motor-welded-model.html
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
  no_load_speed_rpm: 2055
- voltage_v: 48
  rated_power_w: 637
  rated_torque_nm: 2
  rated_current_a: 16
  rated_speed_rpm: 3042
  peak_torque_nm: 5
  peak_current_a: 44
  no_load_speed_rpm: 4080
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
  kv_rpm_per_v: 85
  kt_nm_per_a: 0.13
  ke_v_per_krpm: 11
  km_nm_per_sqrt_w: 0.299
  resistance_ll_mohm: 185
  inductance_ll_uh: 247
  rotor_inertia_gcm2: 652
  mechanical_time_constant_ms: 0.7
  electrical_time_constant_ms: 1.7
  cogging_torque_mnm: 16.672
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
  mass_g: 411
  outer_diameter_mm: 85
  length_mm: 31.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 11.6
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 85
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- 'Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.011 ''V/kRPM'', τm 0.0007 ''ms'', τe 0.0017 ''ms'').'
- Resistance 185 mΩ and inductance 247 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 138.5 mΩ and 239.4 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- 'Potted stator. Variant ''Welded Model'': leads are welded (no connector).'
---

# CubeMars RI85-PH KV85 — Welded Model

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: ? N·m rated / ? N·m peak · ? RPM rated / 2055 RPM no-load · ? A rated / ? A peak
- 48 V: 2 N·m rated / 5 N·m peak · 3042 RPM rated / 4080 RPM no-load · 16 A rated / 44 A peak
- 411 g · Ø85 × 31.5 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.011 'V/kRPM', τm 0.0007 'ms', τe 0.0017 'ms').
- Resistance 185 mΩ and inductance 247 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 138.5 mΩ and 239.4 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- Potted stator. Variant 'Welded Model': leads are welded (no connector).
