---
schema: actuator-spec/v1
id: cubemars-ak80-64-kv80
manufacturer: CubeMars
model: AK80-64
version: null
variant: null
kv_in_name: 80
full_name: AK80-64 KV80
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak80-64-kv80-robotic-actuator.html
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
  rated_torque_nm: 48
  rated_current_a: 7
  rated_speed_rpm: 23
  peak_torque_nm: 120
  peak_current_a: 19
  no_load_speed_rpm: 37
- voltage_v: 48
  rated_power_w: 220
  rated_torque_nm: 48
  rated_current_a: 7
  rated_speed_rpm: 48
  peak_torque_nm: 120
  peak_current_a: 19
  no_load_speed_rpm: 75
mechanical:
  gearbox_type: planetary
  reduction_ratio: 64
  backlash_arcmin: 10.8
  back_drive_torque_nm: 4.7
  bearing_dynamic_load_n: 2000
  bearing_static_load_n: 2520
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 80
  kt_nm_per_a: 0.136
  ke_v_per_krpm: 13.7
  km_nm_per_sqrt_w: 0.29
  resistance_ll_mohm: 220
  inductance_ll_uh: 133.5
  rotor_inertia_gcm2: 564.5
  mechanical_time_constant_ms: 0.67
  electrical_time_constant_ms: 0.61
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
  mass_g: 850
  outer_diameter_mm: 98
  length_mm: 61.9
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 141.2
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 60
price_usd:
  value: 889.9
  currency: USD
  source: https://www.cubemars.com/product/ak80-64-kv80-robotic-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03); the page has a driver board YES / NO selector and shows one price without saying which option it is; RobotShop not checked
extra: {}
suspect_fields: []
notes:
- Backlash published as 0.18° (converted to 10.8 arcmin).
- Rated power 220 W is a single overview value; it is closest to the 48 V point.
---

# CubeMars AK80-64 KV80

**Geared actuator**: 64:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 24 V: 48 N·m rated / 120 N·m peak · 23 RPM rated / 37 RPM no-load · 7 A rated / 19 A peak
- 48 V: 48 N·m rated / 120 N·m peak · 48 RPM rated / 75 RPM no-load · 7 A rated / 19 A peak
- 850 g · Ø98 × 61.9 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.18° (converted to 10.8 arcmin).
- Rated power 220 W is a single overview value; it is closest to the 48 V point.
