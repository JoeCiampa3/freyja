---
schema: actuator-spec/v1
id: cubemars-aka60-6-kv80
manufacturer: CubeMars
model: AKA60-6
version: null
variant: null
kv_in_name: 80
full_name: AKA60-6 KV80
series: AKA
series_name: AKA Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/aka60-6-kv80-robotic-actuator.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: true
  driver: true
  gearbox: true
  encoder_count: 1
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: 62
  rated_torque_nm: 3
  rated_current_a: 4
  rated_speed_rpm: 200
  peak_torque_nm: 9
  peak_current_a: 11.2
  no_load_speed_rpm: 320
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 3
  rated_current_a: 4
  rated_speed_rpm: 400
  peak_torque_nm: 9
  peak_current_a: 11.2
  no_load_speed_rpm: 640
mechanical:
  gearbox_type: planetary
  reduction_ratio: 6
  backlash_arcmin: null
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: null
  winding: null
  pole_pairs: null
  slots: null
  kv_rpm_per_v: 80
  kt_nm_per_a: null
  ke_v_per_krpm: null
  km_nm_per_sqrt_w: null
  resistance_ll_mohm: null
  inductance_ll_uh: null
  rotor_inertia_gcm2: null
  mechanical_time_constant_ms: null
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: null
  insulation_withstand: null
  insulation_resistance: null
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
  mass_g: 460
  outer_diameter_mm: 80
  length_mm: 51.2
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: null
environment:
  operating_temp_min_c: null
  operating_temp_max_c: null
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Only overview-table data is available; no detailed spec was supplied.
- Rated power 62 W is a single overview value; it matches the 24 V point (3 N·m × 200 RPM).
---

# CubeMars AKA60-6 KV80

**Geared actuator**: 6:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 3 N·m rated / 9 N·m peak · 200 RPM rated / 320 RPM no-load · 4 A rated / 11.2 A peak
- 48 V: 3 N·m rated / 9 N·m peak · 400 RPM rated / 640 RPM no-load · 4 A rated / 11.2 A peak
- 460 g · Ø80 × 51.2 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Only overview-table data is available; no detailed spec was supplied.
- Rated power 62 W is a single overview value; it matches the 24 V point (3 N·m × 200 RPM).
