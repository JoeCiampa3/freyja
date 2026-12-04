---
schema: actuator-spec/v1
id: cubemars-ak80-9-v3-kv100
manufacturer: CubeMars
model: AK80-9
version: V3.0
variant: null
kv_in_name: 100
full_name: AK80-9 V3.0 KV100
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak80-9-v3-0-robotic-actuator.html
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
  rated_power_w: 368
  rated_torque_nm: 9
  rated_current_a: 12
  rated_speed_rpm: 390
  peak_torque_nm: 22
  peak_current_a: 28
  no_load_speed_rpm: 570
mechanical:
  gearbox_type: planetary
  reduction_ratio: 9
  backlash_arcmin: 15
  back_drive_torque_nm: 0.51
  bearing_dynamic_load_n: 2760
  bearing_static_load_n: 2810
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: 36
  kv_rpm_per_v: 100
  kt_nm_per_a: 0.095
  ke_v_per_krpm: 10
  km_nm_per_sqrt_w: 0.2387
  resistance_ll_mohm: 160
  inductance_ll_uh: 116
  rotor_inertia_gcm2: 1118.3238
  mechanical_time_constant_ms: 0.725
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder:
    type: magnetic
    part: null
    resolution_bits: 16
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication: null
  can_connector: null
  uart_connector: A1257WR-S-3P
  power_connector: XT30PW-M
physical:
  mass_g: 490
  outer_diameter_mm: 98
  length_mm: 38.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 44.9
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 60
price_usd:
  value: 479.9
  currency: USD
  source: https://www.cubemars.com/product/ak80-9-v3-0-robotic-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03); the page has a driver board YES / NO selector and shows one price without saying which option it is; RobotShop (robotshop.com, US store) lists it at 655.29 USD (37 % above)
extra: {}
suspect_fields: []
notes:
- CAN connector is published as '/' (no separate CAN connector listed).
---

# CubeMars AK80-9 V3.0 KV100

**Geared actuator**: 9:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 48 V: 9 N·m rated / 22 N·m peak · 390 RPM rated / 570 RPM no-load · 12 A rated / 28 A peak
- 490 g · Ø98 × 38.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- CAN connector is published as '/' (no separate CAN connector listed).
