---
schema: actuator-spec/v1
id: cubemars-ak70-9-v3-kv60
manufacturer: CubeMars
model: AK70-9
version: V3.0
variant: null
kv_in_name: 60
full_name: AK70-9 V3.0 KV60
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak70-9-v3-0-kv60-robotic-actuator.html
applications:
- legged robot
- exoskeleton
- AGV
last_updated: '2026-11-29'
integration:
  housed: true
  driver: true
  gearbox: true
  encoder_count: 2
nominal_voltage_v: 48
ratings:
- voltage_v: 48
  rated_power_w: 231
  rated_torque_nm: 8.5
  rated_current_a: 6.25
  rated_speed_rpm: 260
  peak_torque_nm: 29.2
  peak_current_a: 23.8
  no_load_speed_rpm: 320
mechanical:
  gearbox_type: planetary
  reduction_ratio: 9
  backlash_arcmin: 18
  back_drive_torque_nm: 0.8
  bearing_dynamic_load_n: 1890
  bearing_static_load_n: 2140
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: 36
  kv_rpm_per_v: 60
  kt_nm_per_a: 0.159
  ke_v_per_krpm: 16.7
  km_nm_per_sqrt_w: 0.23
  resistance_ll_mohm: 475
  inductance_ll_uh: 408
  rotor_inertia_gcm2: 866.307
  mechanical_time_constant_ms: 1.7
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 21
  outer_encoder:
    type: magnetic
    part: null
    resolution_bits: 21
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication:
  - CAN
  - UART
  can_connector: XT30PW (2+2)-M
  uart_connector: A1257WR-S-3P
  power_connector: XT30PW (2+2)-M
physical:
  mass_g: 540
  outer_diameter_mm: 89
  length_mm: 49
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 54
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 50
extra: {}
suspect_fields: []
notes:
- CAN and power share one XT30PW (2+2)-M connector.
---

# CubeMars AK70-9 V3.0 KV60

**Geared actuator**: 9:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 48 V: 8.5 N·m rated / 29.2 N·m peak · 260 RPM rated / 320 RPM no-load · 6.25 A rated / 23.8 A peak
- 540 g · Ø89 × 49 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- CAN and power share one XT30PW (2+2)-M connector.
