---
schema: actuator-spec/v1
id: cubemars-ake80-8-kv30
manufacturer: CubeMars
model: AKE80-8
version: null
variant: null
kv_in_name: 30
full_name: AKE80-8 KV30
series: AKE
series_name: AKE Series Quasi Direct Drive Motor
category: quasi_direct_drive
frameless: false
product_url: https://www.cubemars.com/product/ake80-8-kv30-quasi-direct-drive-actuator.html
applications:
- exoskeleton
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: true
  encoder_count: null
nominal_voltage_v: 48
ratings:
- voltage_v: 48
  rated_power_w: 188
  rated_torque_nm: 12
  rated_current_a: 4.8
  rated_speed_rpm: 150
  peak_torque_nm: 30
  peak_current_a: 12
  no_load_speed_rpm: 195
mechanical:
  gearbox_type: planetary
  reduction_ratio: 8
  backlash_arcmin: 9
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 30
  kt_nm_per_a: 0.32
  ke_v_per_krpm: 33
  km_nm_per_sqrt_w: 0.34
  resistance_ll_mohm: 870
  inductance_ll_uh: 990
  rotor_inertia_gcm2: 1471.75
  mechanical_time_constant_ms: 2.3
  electrical_time_constant_ms: 1.13
  cogging_torque_mnm: null
  insulation_class: F
  insulation_withstand: 500V
  insulation_resistance: 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: null
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 570
  outer_diameter_mm: 87
  length_mm: 32
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 52
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- No encoder is listed.
---

# CubeMars AKE80-8 KV30

**Quasi-direct-drive motor**: housed motor with a 8:1 planetary stage, no integrated driver, encoders not specified.

**Quick reference**

- 48 V: 12 N·m rated / 30 N·m peak · 150 RPM rated / 195 RPM no-load · 4.8 A rated / 12 A peak
- 570 g · Ø87 × 32 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- No encoder is listed.
