---
schema: actuator-spec/v1
id: cubemars-ak10-9-v2-kv60
manufacturer: CubeMars
model: AK10-9
version: V2.0
variant: null
kv_in_name: 60
full_name: AK10-9 V2.0 KV60
series: AK
series_name: AK Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/ak10-9-v2-0-kv60-robotic-actuator.html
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
- voltage_v: 24
  rated_power_w: null
  rated_torque_nm: 18
  rated_current_a: 10.6
  rated_speed_rpm: 109
  peak_torque_nm: 48
  peak_current_a: 29.8
  no_load_speed_rpm: 160
- voltage_v: 48
  rated_power_w: 430
  rated_torque_nm: 18
  rated_current_a: 10.6
  rated_speed_rpm: 228
  peak_torque_nm: 48
  peak_current_a: 29.8
  no_load_speed_rpm: 320
mechanical:
  gearbox_type: planetary
  reduction_ratio: 9
  backlash_arcmin: 19.8
  back_drive_torque_nm: 0.8
  bearing_dynamic_load_n: 2000
  bearing_static_load_n: 2520
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 60
  kt_nm_per_a: 0.198
  ke_v_per_krpm: 17.2
  km_nm_per_sqrt_w: 0.45
  resistance_ll_mohm: 195
  inductance_ll_uh: 181
  rotor_inertia_gcm2: 1002
  mechanical_time_constant_ms: 0.5
  electrical_time_constant_ms: 0.93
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
  mass_g: 960
  outer_diameter_mm: 98
  length_mm: 61.7
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 50
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 65
price_usd:
  value: 698.9
  currency: USD
  source: https://www.cubemars.com/product/ak10-9-v2-0-kv60-robotic-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03); the page has a driver board YES / NO selector and shows one price without saying which option it is; RobotShop (robotshop.com, US store) lists it at 902.76 USD (29 % above)
extra: {}
suspect_fields: []
notes:
- Backlash published as 0.33° (converted to 19.8 arcmin).
- Rated power 430 W is a single overview value; it matches the 48 V point (18 N·m × 228 RPM).
---

# CubeMars AK10-9 V2.0 KV60

**Geared actuator**: 9:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 24 V: 18 N·m rated / 48 N·m peak · 109 RPM rated / 160 RPM no-load · 10.6 A rated / 29.8 A peak
- 48 V: 18 N·m rated / 48 N·m peak · 228 RPM rated / 320 RPM no-load · 10.6 A rated / 29.8 A peak
- 960 g · Ø98 × 61.7 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Backlash published as 0.33° (converted to 19.8 arcmin).
- Rated power 430 W is a single overview value; it matches the 48 V point (18 N·m × 228 RPM).
