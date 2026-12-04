---
schema: actuator-spec/v1
id: cubemars-ak60-39-v3-kv80
manufacturer: CubeMars
model: AK60-39
version: V3.0
variant: null
kv_in_name: 80
full_name: AK60-39 V3.0 KV80
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html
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
  rated_power_w: 176
  rated_torque_nm: 24
  rated_current_a: 4.5
  rated_speed_rpm: 70
  peak_torque_nm: 72
  peak_current_a: 17
  no_load_speed_rpm: 98
mechanical:
  gearbox_type: planetary
  reduction_ratio: 39
  backlash_arcmin: 15
  back_drive_torque_nm: 1.4
  bearing_dynamic_load_n: 2000
  bearing_static_load_n: 2520
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 80
  kt_nm_per_a: 0.12
  ke_v_per_krpm: 12.5
  km_nm_per_sqrt_w: 0.15
  resistance_ll_mohm: 600
  inductance_ll_uh: 670
  rotor_inertia_gcm2: 305
  mechanical_time_constant_ms: 2.39
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: AC 500V 5mA/2s
  insulation_resistance: DC 500V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: MT6835
    resolution_bits: 21
  outer_encoder:
    type: magnetic
    part: MT6835
    resolution_bits: 21
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication:
  - CAN
  - UART
  can_connector: XT30PW-M
  uart_connector: A1257WR-S-3P
  power_connector: null
physical:
  mass_g: 750
  outer_diameter_mm: 79
  length_mm: 67
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 96
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
price_usd:
  value: 448.9
  currency: USD
  source: https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit with its driver board (the packing list) (read 2026-12-03); RobotShop not checked
extra: {}
suspect_fields: []
notes:
- CAN connector is listed as XT30PW-M and no separate power connector is listed; CAN and power probably share that connector.
- Noise value is missing from the published spec (only '65cm' is given).
---

# CubeMars AK60-39 V3.0 KV80

**Geared actuator**: 39:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 48 V: 24 N·m rated / 72 N·m peak · 70 RPM rated / 98 RPM no-load · 4.5 A rated / 17 A peak
- 750 g · Ø79 × 67 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- CAN connector is listed as XT30PW-M and no separate power connector is listed; CAN and power probably share that connector.
- Noise value is missing from the published spec (only '65cm' is given).
