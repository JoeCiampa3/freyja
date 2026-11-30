---
schema: actuator-spec/v1
id: cubemars-ak40-10-v3-kv170
manufacturer: CubeMars
model: AK40-10
version: V3.0
variant: null
kv_in_name: 170
full_name: AK40-10 V3.0 KV170
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak40-10-v3-0-kv170-robotic-actuator.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: true
  driver: true
  gearbox: true
  encoder_count: 2
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 50
  rated_torque_nm: 1.3
  rated_current_a: 2.7
  rated_speed_rpm: 370
  peak_torque_nm: 4.1
  peak_current_a: 7.3
  no_load_speed_rpm: 435
mechanical:
  gearbox_type: planetary
  reduction_ratio: 10
  backlash_arcmin: 18
  back_drive_torque_nm: 0.06
  bearing_dynamic_load_n: 2810
  bearing_static_load_n: 2760
motor:
  phases: 3
  drive_method: FOC
  winding: null
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 170
  kt_nm_per_a: 0.056
  ke_v_per_krpm: 5.88
  km_nm_per_sqrt_w: 0.0568
  resistance_ll_mohm: 978
  inductance_ll_uh: 465
  rotor_inertia_gcm2: 97.35
  mechanical_time_constant_ms: null
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: MT6835
    resolution_bits: 16
  outer_encoder:
    type: magnetic
    part: MT6835
    resolution_bits: 16
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication:
  - CAN
  can_connector: XT30PW (2+2)-M
  uart_connector: A1257WR-S-3P
  power_connector: XT30PW (2+2)-M
physical:
  mass_g: 190
  outer_diameter_mm: 53
  length_mm: 40.2
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 20.5
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 50
extra: {}
suspect_fields: []
notes:
- Rated power is published as 'Maximum continuous power' (50 W).
- CAN and power share one XT30PW (2+2)-M connector.
---

# CubeMars AK40-10 V3.0 KV170

**Geared actuator**: 10:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 24 V: 1.3 N·m rated / 4.1 N·m peak · 370 RPM rated / 435 RPM no-load · 2.7 A rated / 7.3 A peak
- 190 g · Ø53 × 40.2 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is published as 'Maximum continuous power' (50 W).
- CAN and power share one XT30PW (2+2)-M connector.
