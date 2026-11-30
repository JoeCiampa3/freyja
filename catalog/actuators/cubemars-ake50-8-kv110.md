---
schema: actuator-spec/v1
id: cubemars-ake50-8-kv110
manufacturer: CubeMars
model: AKE50-8
version: null
variant: null
kv_in_name: 110
full_name: AKE50-8 KV110
series: AKE
series_name: AKE Series Quasi Direct Drive Motor
category: quasi_direct_drive
frameless: false
product_url: https://www.cubemars.com/product/ake50-8-kv110-quasi-direct-drive-actuator.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: true
  driver: null
  gearbox: true
  encoder_count: null
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 65
  rated_torque_nm: 2.5
  rated_current_a: 3
  rated_speed_rpm: 240
  peak_torque_nm: 7.5
  peak_current_a: 9
  no_load_speed_rpm: 320
mechanical:
  gearbox_type: planetary
  reduction_ratio: 8
  backlash_arcmin: 9
  back_drive_torque_nm: 0.09
  bearing_dynamic_load_n: 1100
  bearing_static_load_n: 840
motor:
  phases: 3
  drive_method: null
  winding: null
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 110
  kt_nm_per_a: 0.104
  ke_v_per_krpm: 7
  km_nm_per_sqrt_w: 0.097
  resistance_ll_mohm: 792
  inductance_ll_uh: 560
  rotor_inertia_gcm2: 153.81
  mechanical_time_constant_ms: null
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: F
  insulation_withstand: 500V
  insulation_resistance: 500V 10MΩ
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
  mass_g: 190
  outer_diameter_mm: 61.2
  length_mm: 22.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 39.5
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 65
extra: {}
suspect_fields: []
notes:
- The overview table leaves driver board and encoder blank. Other AKE models list no driver and no encoder, so this one probably has neither.
- Rated power is published as 'Max continuous power' (65 W).
---

# CubeMars AKE50-8 KV110

**Quasi-direct-drive motor**: housed motor with a 8:1 planetary stage, driver not specified, encoders not specified.

**Quick reference**

- 24 V: 2.5 N·m rated / 7.5 N·m peak · 240 RPM rated / 320 RPM no-load · 3 A rated / 9 A peak
- 190 g · Ø61.2 × 22.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The overview table leaves driver board and encoder blank. Other AKE models list no driver and no encoder, so this one probably has neither.
- Rated power is published as 'Max continuous power' (65 W).
