---
schema: actuator-spec/v1
id: cubemars-ro50-kv108-lite
manufacturer: CubeMars
model: RO50
version: null
variant: Lite (no Hall)
kv_in_name: 108
full_name: RO50 KV108
series: RO
series_name: RO Series Frameless Outrunner Torque Motor
category: frameless_outrunner
frameless: true
product_url: https://www.cubemars.com/product/ro50-kv108-lite-without-hall-frameless-torque-motor.html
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
  rated_power_w: 66
  rated_torque_nm: 0.3
  rated_current_a: 3.4
  rated_speed_rpm: 2100
  peak_torque_nm: 0.9
  peak_current_a: 9.3
  no_load_speed_rpm: 2600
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
  kv_rpm_per_v: 108
  kt_nm_per_a: 0.088
  ke_v_per_krpm: 9.2
  km_nm_per_sqrt_w: 0.087
  resistance_ll_mohm: 1035
  inductance_ll_uh: 460
  rotor_inertia_gcm2: 327.21
  mechanical_time_constant_ms: 2.4
  electrical_time_constant_ms: 0.44
  cogging_torque_mnm: 11.431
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
  mass_g: 105
  outer_diameter_mm: 61.7
  length_mm: 14.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 8.57
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Only a Lite (no Hall) version is listed.
---

# CubeMars RO50 KV108 — Lite (no Hall)

**FRAMELESS OUTRUNNER torque motor**: rotor + stator only, with the rotor outside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them. No Hall or temperature sensors.

**Quick reference**

- 24 V: 0.3 N·m rated / 0.9 N·m peak · 2100 RPM rated / 2600 RPM no-load · 3.4 A rated / 9.3 A peak
- 105 g · Ø61.7 × 14.5 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Only a Lite (no Hall) version is listed.
