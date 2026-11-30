---
schema: actuator-spec/v1
id: cubemars-ak60-6-v3-kv80
manufacturer: CubeMars
model: AK60-6
version: V3.0
variant: null
kv_in_name: 80
full_name: AK60-6 V3.0 KV80
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak60-6-v3-0-kv80-robotic-actuator.html
applications:
- legged robot
- exoskeleton
- AGV
last_updated: '2026-11-29'
integration:
  housed: true
  driver: true
  gearbox: true
  encoder_count: 1
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: 60
  rated_torque_nm: 3
  rated_current_a: 3.8
  rated_speed_rpm: 233
  peak_torque_nm: 9
  peak_current_a: 10.3
  no_load_speed_rpm: 320
- voltage_v: 48
  rated_power_w: 125
  rated_torque_nm: 3
  rated_current_a: 3.8
  rated_speed_rpm: 490
  peak_torque_nm: 9
  peak_current_a: 11.2
  no_load_speed_rpm: 640
mechanical:
  gearbox_type: planetary
  reduction_ratio: 6
  backlash_arcmin: null
  back_drive_torque_nm: 0.2
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 80
  kt_nm_per_a: 0.135
  ke_v_per_krpm: 12.5
  km_nm_per_sqrt_w: 0.15
  resistance_ll_mohm: 595
  inductance_ll_uh: 676
  rotor_inertia_gcm2: 243.5
  mechanical_time_constant_ms: 0.81
  electrical_time_constant_ms: 0.69
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 21
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 380
  outer_diameter_mm: 79
  length_mm: 43
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 23.68
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Rated power 60/125 W (24/48 V) is from the detailed spec; the overview table lists a single 74 W.
---

# CubeMars AK60-6 V3.0 KV80

**Geared actuator**: 6:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 3 N·m rated / 9 N·m peak · 233 RPM rated / 320 RPM no-load · 3.8 A rated / 10.3 A peak
- 48 V: 3 N·m rated / 9 N·m peak · 490 RPM rated / 640 RPM no-load · 3.8 A rated / 11.2 A peak
- 380 g · Ø79 × 43 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power 60/125 W (24/48 V) is from the detailed spec; the overview table lists a single 74 W.
