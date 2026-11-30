---
schema: actuator-spec/v1
id: cubemars-ak70-10-kv100
manufacturer: CubeMars
model: AK70-10
version: null
variant: null
kv_in_name: 100
full_name: AK70-10 KV100
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak70-10-kv100-robotic-actuator.html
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
  rated_power_w: null
  rated_torque_nm: 8.3
  rated_current_a: 7.2
  rated_speed_rpm: 148
  peak_torque_nm: 24.8
  peak_current_a: 23.2
  no_load_speed_rpm: 240
- voltage_v: 48
  rated_power_w: 230
  rated_torque_nm: 8.3
  rated_current_a: 7.2
  rated_speed_rpm: 310
  peak_torque_nm: 24.8
  peak_current_a: 23.2
  no_load_speed_rpm: 480
mechanical:
  gearbox_type: planetary
  reduction_ratio: 10
  backlash_arcmin: 12.0
  back_drive_torque_nm: 0.48
  bearing_dynamic_load_n: 2000
  bearing_static_load_n: 2520
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 100
  kt_nm_per_a: 0.123
  ke_v_per_krpm: 11.2
  km_nm_per_sqrt_w: 0.24
  resistance_ll_mohm: 272
  inductance_ll_uh: 113
  rotor_inertia_gcm2: 753.4788
  mechanical_time_constant_ms: 0.74
  electrical_time_constant_ms: 0.42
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
  mass_g: 621
  outer_diameter_mm: 89
  length_mm: 50.25
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 47.6
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 58
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- Backlash published as 0.2° (converted to 12 arcmin).
- Rated power 230 W is a single overview value; it is closest to the 48 V point.
- Published max torque density 47.6 N·m/kg disagrees with peak torque ÷ mass = 39.9 N·m/kg.
---

# CubeMars AK70-10 KV100

**Geared actuator**: 10:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 8.3 N·m rated / 24.8 N·m peak · 148 RPM rated / 240 RPM no-load · 7.2 A rated / 23.2 A peak
- 48 V: 8.3 N·m rated / 24.8 N·m peak · 310 RPM rated / 480 RPM no-load · 7.2 A rated / 23.2 A peak
- 621 g · Ø89 × 50.25 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.2° (converted to 12 arcmin).
- Rated power 230 W is a single overview value; it is closest to the 48 V point.
- Published max torque density 47.6 N·m/kg disagrees with peak torque ÷ mass = 39.9 N·m/kg.
