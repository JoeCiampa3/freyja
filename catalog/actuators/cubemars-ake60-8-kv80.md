---
schema: actuator-spec/v1
id: cubemars-ake60-8-kv80
manufacturer: CubeMars
model: AKE60-8
version: null
variant: null
kv_in_name: 80
full_name: AKE60-8 KV80
series: AKE
series_name: AKE Series Quasi Direct Drive Motor
category: quasi_direct_drive
frameless: false
product_url: https://www.cubemars.com/product/ake60-8-kv80-quasi-direct-drive-actuator.html
applications:
- exoskeleton
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: true
  encoder_count: null
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 95
  rated_torque_nm: 5
  rated_current_a: 4.8
  rated_speed_rpm: 180
  peak_torque_nm: 12.5
  peak_current_a: 12
  no_load_speed_rpm: 240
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
  pole_pairs: 14
  slots: null
  kv_rpm_per_v: 80
  kt_nm_per_a: 0.13
  ke_v_per_krpm: 12.5
  km_nm_per_sqrt_w: 0.15
  resistance_ll_mohm: 577
  inductance_ll_uh: 704
  rotor_inertia_gcm2: 647.39
  mechanical_time_constant_ms: 1.2
  electrical_time_constant_ms: 1.7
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
  mass_g: 260
  outer_diameter_mm: 69
  length_mm: 25
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 46
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- No encoder is listed.
---

# CubeMars AKE60-8 KV80

**Quasi-direct-drive motor**: housed motor with a 8:1 planetary stage, no integrated driver, encoders not specified.

**Quick reference**

- 24 V: 5 N·m rated / 12.5 N·m peak · 180 RPM rated / 240 RPM no-load · 4.8 A rated / 12 A peak
- 260 g · Ø69 × 25 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- No encoder is listed.
