---
schema: actuator-spec/v1
id: cubemars-ak45-10-kv75
manufacturer: CubeMars
model: AK45-10
version: null
variant: null
kv_in_name: 75
full_name: AK45-10 KV75
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/AK45-10-robotic-actuatuor.html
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
  rated_power_w: 39
  rated_torque_nm: 2.5
  rated_current_a: 2.1
  rated_speed_rpm: 150
  peak_torque_nm: 7
  peak_current_a: 5
  no_load_speed_rpm: 180
mechanical:
  gearbox_type: planetary
  reduction_ratio: 10
  backlash_arcmin: 18
  back_drive_torque_nm: 0.1
  bearing_dynamic_load_n: 2810
  bearing_static_load_n: 2760
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 75
  kt_nm_per_a: 0.127
  ke_v_per_krpm: 13.33
  km_nm_per_sqrt_w: 0.0858
  resistance_ll_mohm: 2200
  inductance_ll_uh: 1330
  rotor_inertia_gcm2: 157.33
  mechanical_time_constant_ms: 0.6
  electrical_time_constant_ms: null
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
  mass_g: 260
  outer_diameter_mm: 53
  length_mm: 43
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 26.9
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 60
extra: {}
suspect_fields: []
notes:
- Rated/no-load speed 150/180 RPM is from the detailed spec; the overview table lists 120/150 RPM. The detailed values agree with KV75 × 24 V ÷ 10 = 180 RPM and with 39 W = 2.5 N·m × 150 RPM.
---

# CubeMars AK45-10 KV75

**Geared actuator**: 10:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 2.5 N·m rated / 7 N·m peak · 150 RPM rated / 180 RPM no-load · 2.1 A rated / 5 A peak
- 260 g · Ø53 × 43 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated/no-load speed 150/180 RPM is from the detailed spec; the overview table lists 120/150 RPM. The detailed values agree with KV75 × 24 V ÷ 10 = 180 RPM and with 39 W = 2.5 N·m × 150 RPM.
