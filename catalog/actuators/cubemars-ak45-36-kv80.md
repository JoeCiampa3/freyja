---
schema: actuator-spec/v1
id: cubemars-ak45-36-kv80
manufacturer: CubeMars
model: AK45-36
version: null
variant: null
kv_in_name: 80
full_name: AK45-36 KV80
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/AK45-36.html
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
  rated_power_w: 33
  rated_torque_nm: 8
  rated_current_a: 2
  rated_speed_rpm: 40
  peak_torque_nm: 24
  peak_current_a: 6.5
  no_load_speed_rpm: 52
mechanical:
  gearbox_type: planetary
  reduction_ratio: 36
  backlash_arcmin: 12
  back_drive_torque_nm: 0.8
  bearing_dynamic_load_n: 2810
  bearing_static_load_n: 2760
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 80
  kt_nm_per_a: 0.11
  ke_v_per_krpm: 12.5
  km_nm_per_sqrt_w: 0.15
  resistance_ll_mohm: 1800
  inductance_ll_uh: 1100
  rotor_inertia_gcm2: 181.9
  mechanical_time_constant_ms: 0.83
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: F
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
  mass_g: 340
  outer_diameter_mm: 55
  length_mm: 54
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 70.5
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 65
extra: {}
suspect_fields: []
notes:
- Resistance and inductance are published as 'coil resistance 1.8 Ω' and 'inductance 1.1 mH'. They are taken as phase-to-phase because they match the V3.0 phase-to-phase values.
---

# CubeMars AK45-36 KV80

**Geared actuator**: 36:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 8 N·m rated / 24 N·m peak · 40 RPM rated / 52 RPM no-load · 2 A rated / 6.5 A peak
- 340 g · Ø55 × 54 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Resistance and inductance are published as 'coil resistance 1.8 Ω' and 'inductance 1.1 mH'. They are taken as phase-to-phase because they match the V3.0 phase-to-phase values.
