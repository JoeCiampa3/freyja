---
schema: actuator-spec/v1
id: cubemars-ak80-8-kv60
manufacturer: CubeMars
model: AK80-8
version: null
variant: null
kv_in_name: 60
full_name: AK80-8 KV60
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak80-8-kv60-robotic-actuator.html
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
  rated_power_w: 230
  rated_torque_nm: 10
  rated_current_a: 6.9
  rated_speed_rpm: 243
  peak_torque_nm: 25
  peak_current_a: 21
  no_load_speed_rpm: 360
mechanical:
  gearbox_type: planetary
  reduction_ratio: 8
  backlash_arcmin: 22.8
  back_drive_torque_nm: 0.75
  bearing_dynamic_load_n: 2000
  bearing_static_load_n: 2520
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 60
  kt_nm_per_a: 0.199
  ke_v_per_krpm: 19.8
  km_nm_per_sqrt_w: 0.3
  resistance_ll_mohm: 430
  inductance_ll_uh: 214
  rotor_inertia_gcm2: 1232.6191
  mechanical_time_constant_ms: 0.66
  electrical_time_constant_ms: 0.5
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 14
  outer_encoder:
    type: magnetic
    part: null
    resolution_bits: 15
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
  mass_g: 575
  outer_diameter_mm: 98
  length_mm: 43.9
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 35
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 50
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- Backlash published as 0.38° (converted to 22.8 arcmin).
- Published max torque density 35 N·m/kg disagrees with peak torque ÷ mass = 43.5 N·m/kg.
---

# CubeMars AK80-8 KV60

**Geared actuator**: 8:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 48 V: 10 N·m rated / 25 N·m peak · 243 RPM rated / 360 RPM no-load · 6.9 A rated / 21 A peak
- 575 g · Ø98 × 43.9 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.38° (converted to 22.8 arcmin).
- Published max torque density 35 N·m/kg disagrees with peak torque ÷ mass = 43.5 N·m/kg.
