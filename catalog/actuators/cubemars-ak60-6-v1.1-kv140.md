---
schema: actuator-spec/v1
id: cubemars-ak60-6-v1.1-kv140
manufacturer: CubeMars
model: AK60-6
version: V1.1
variant: null
kv_in_name: 140
full_name: AK60-6 V1.1 KV140
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak60-6-v1-1-kv140-robotic-actuator.html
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
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 130
  rated_torque_nm: 3
  rated_current_a: 6.5
  rated_speed_rpm: 420
  peak_torque_nm: 9
  peak_current_a: 22.7
  no_load_speed_rpm: 560
mechanical:
  gearbox_type: planetary
  reduction_ratio: 6
  backlash_arcmin: 33.0
  back_drive_torque_nm: 0.2
  bearing_dynamic_load_n: 3150
  bearing_static_load_n: 4500
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 14
  slots: null
  kv_rpm_per_v: 140
  kt_nm_per_a: 0.078
  ke_v_per_krpm: 7.5
  km_nm_per_sqrt_w: 0.17
  resistance_ll_mohm: 202
  inductance_ll_uh: 138
  rotor_inertia_gcm2: 243.5
  mechanical_time_constant_ms: 0.81
  electrical_time_constant_ms: 0.68
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 14
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication:
  - CAN
  - UART
  can_connector: A1257WR-S-4P
  uart_connector: A1257WR-S-3P
  power_connector: XT30PW-M
physical:
  mass_g: 368
  outer_diameter_mm: 79
  length_mm: 39.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 24.46
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 60
extra: {}
suspect_fields: []
notes:
- Backlash published as 0.55° (converted to 33 arcmin).
---

# CubeMars AK60-6 V1.1 KV140

**Geared actuator**: 6:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 3 N·m rated / 9 N·m peak · 420 RPM rated / 560 RPM no-load · 6.5 A rated / 22.7 A peak
- 368 g · Ø79 × 39.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.55° (converted to 33 arcmin).
