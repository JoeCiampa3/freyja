---
schema: actuator-spec/v1
id: cubemars-ak80-6-kv100
manufacturer: CubeMars
model: AK80-6
version: null
variant: null
kv_in_name: 100
full_name: AK80-6 KV100
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak80-6-kv100-robotic-actuator.html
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
- voltage_v: 48
  rated_power_w: 340
  rated_torque_nm: 6
  rated_current_a: 9.7
  rated_speed_rpm: 603
  peak_torque_nm: 12
  peak_current_a: 20
  no_load_speed_rpm: 800
mechanical:
  gearbox_type: planetary
  reduction_ratio: 6
  backlash_arcmin: 13.2
  back_drive_torque_nm: 0.36
  bearing_dynamic_load_n: 2760
  bearing_static_load_n: 2810
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 100
  kt_nm_per_a: 0.105
  ke_v_per_krpm: 10.5
  km_nm_per_sqrt_w: 0.25
  resistance_ll_mohm: 170
  inductance_ll_uh: 57
  rotor_inertia_gcm2: 607
  mechanical_time_constant_ms: 0.94
  electrical_time_constant_ms: 0.34
  cogging_torque_mnm: null
  insulation_class: H
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 14
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: false
    part: null
interfaces:
  communication:
  - CAN
  - UART
  can_connector: A1257WR-S-4P
  uart_connector: A1257WR-S-3P
  power_connector: XT30PW-M
physical:
  mass_g: 485
  outer_diameter_mm: 98
  length_mm: 38.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 24
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 55
extra: {}
suspect_fields: []
notes:
- Backlash published as 0.22° (converted to 13.2 arcmin).
- No temperature sensor (published as 'None').
---

# CubeMars AK80-6 KV100

**Geared actuator**: 6:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 48 V: 6 N·m rated / 12 N·m peak · 603 RPM rated / 800 RPM no-load · 9.7 A rated / 20 A peak
- 485 g · Ø98 × 38.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.22° (converted to 13.2 arcmin).
- No temperature sensor (published as 'None').
