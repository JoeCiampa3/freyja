---
schema: actuator-spec/v1
id: cubemars-ake40-6-kv90
manufacturer: CubeMars
model: AKE40-6
version: null
variant: null
kv_in_name: 90
full_name: AKE40-6 KV90
series: AKE
series_name: AKE Series Quasi Direct Drive Motor
category: quasi_direct_drive
frameless: false
product_url: https://www.cubemars.com/product/ake40-6-kv90-quasi-direct-drive-actuator.html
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
  rated_power_w: 50
  rated_torque_nm: 1.8
  rated_current_a: 2.5
  rated_speed_rpm: 260
  peak_torque_nm: 5.5
  peak_current_a: 8
  no_load_speed_rpm: 330
mechanical:
  gearbox_type: planetary
  reduction_ratio: 6
  backlash_arcmin: 9
  back_drive_torque_nm: 0.05
  bearing_dynamic_load_n: 1040
  bearing_static_load_n: 730
motor:
  phases: 3
  drive_method: null
  winding: null
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 90
  kt_nm_per_a: 0.12
  ke_v_per_krpm: 11.1
  km_nm_per_sqrt_w: 0.082
  resistance_ll_mohm: 1660
  inductance_ll_uh: 950
  rotor_inertia_gcm2: 188.78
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
  mass_g: 140
  outer_diameter_mm: 51
  length_mm: 24.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 39.3
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 65
extra: {}
suspect_fields: []
notes:
- The overview table leaves driver board and encoder blank. Other AKE models list no driver and no encoder, so this one probably has neither.
- Rated power is published as 'Max continuous power' (50 W).
---

# CubeMars AKE40-6 KV90

**Quasi-direct-drive motor**: housed motor with a 6:1 planetary stage, driver not specified, encoders not specified.

**Quick reference**

- 24 V: 1.8 N·m rated / 5.5 N·m peak · 260 RPM rated / 330 RPM no-load · 2.5 A rated / 8 A peak
- 140 g · Ø51 × 24.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The overview table leaves driver board and encoder blank. Other AKE models list no driver and no encoder, so this one probably has neither.
- Rated power is published as 'Max continuous power' (50 W).
