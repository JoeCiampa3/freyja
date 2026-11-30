---
schema: actuator-spec/v1
id: cubemars-ro40-kv140-lite
manufacturer: CubeMars
model: RO40
version: null
variant: Lite (no Hall)
kv_in_name: 140
full_name: RO40 KV140
series: RO
series_name: RO Series Frameless Outrunner Torque Motor
category: frameless_outrunner
frameless: true
product_url: https://www.cubemars.com/product/ro40-kv140-lite-without-hall-frameless-torque-motor.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 51
  rated_torque_nm: 0.2
  rated_current_a: 2.85
  rated_speed_rpm: 2450
  peak_torque_nm: 0.6
  peak_current_a: 11.6
  no_load_speed_rpm: 3400
mechanical:
  gearbox_type: none
  reduction_ratio: 1
  backlash_arcmin: null
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: null
  pole_pairs: 14
  slots: null
  kv_rpm_per_v: 141
  kt_nm_per_a: 0.068
  ke_v_per_krpm: 7
  km_nm_per_sqrt_w: 0.52
  resistance_ll_mohm: 1700
  inductance_ll_uh: 580
  rotor_inertia_gcm2: 122.11
  mechanical_time_constant_ms: 2.2
  electrical_time_constant_ms: 0.34
  cogging_torque_mnm: 5.236
  insulation_class: F
  insulation_withstand: 500V
  insulation_resistance: 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: false
  temperature_sensor:
    present: false
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 60
  outer_diameter_mm: 46.3
  length_mm: 13
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 10
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields:
- motor.km_nm_per_sqrt_w
notes:
- Only a Lite (no Hall) version is listed.
- Published Km 0.52 N·m/√W is about 10× too high. KT/√R = 0.068/√1.7 ≈ 0.052, so 0.052 is likely correct.
- The model name says KV140; the published KV is 141 rpm/V.
---

# CubeMars RO40 KV140 — Lite (no Hall)

**FRAMELESS OUTRUNNER torque motor**: rotor + stator only, with the rotor outside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them. No Hall or temperature sensors.

**Quick reference**

- 24 V: 0.2 N·m rated / 0.6 N·m peak · 2450 RPM rated / 3400 RPM no-load · 2.85 A rated / 11.6 A peak
- 60 g · Ø46.3 × 13 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Only a Lite (no Hall) version is listed.
- Published Km 0.52 N·m/√W is about 10× too high. KT/√R = 0.068/√1.7 ≈ 0.052, so 0.052 is likely correct.
- The model name says KV140; the published KV is 141 rpm/V.
