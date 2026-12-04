---
schema: actuator-spec/v1
id: cubemars-akh70-48-v1-kv41
manufacturer: CubeMars
model: AKH70-48
version: V1.0
variant: null
kv_in_name: 41
full_name: AKH70-48 V1.0 KV41
series: AKH
series_name: AKH Series Hollow Shaft Planetary Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/akh70-48-v-1-0-kv41-hollow-shaft-planetary-actuator.html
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
  rated_power_w: 217
  rated_torque_nm: 74
  rated_current_a: 6
  rated_speed_rpm: 28
  peak_torque_nm: 222
  peak_current_a: 18
  no_load_speed_rpm: 35
mechanical:
  gearbox_type: planetary
  reduction_ratio: 48
  backlash_arcmin: 12
  back_drive_torque_nm: 2.22
  bearing_dynamic_load_n: 5680
  bearing_static_load_n: 8680
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: 36
  kv_rpm_per_v: 41
  kt_nm_per_a: 0.23
  ke_v_per_krpm: 2.4
  km_nm_per_sqrt_w: 0.31
  resistance_ll_mohm: 560
  inductance_ll_uh: 600
  rotor_inertia_gcm2: 1170
  mechanical_time_constant_ms: 2.28
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: F
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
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
  mass_g: 1396
  outer_diameter_mm: 90
  length_mm: 80.5
  hollow_bore_mm: 7
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 159
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 65
price_usd:
  value: 698.9
  currency: USD
  source: https://www.cubemars.com/product/akh70-48-v-1-0-kv41-hollow-shaft-planetary-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit with its driver board (the packing list) (read 2026-12-03); RobotShop not checked
extra: {}
suspect_fields:
- motor.ke_v_per_krpm
notes:
- Peak current 18 A is from the detailed spec; the overview table lists 21 A.
- Length 80.5 mm and 7 mm hollow-shaft bore are user-supplied measurements; the overview table lists φ90×81.5 mm.
- CAN and power share one XT30PW (2+2)-M connector (2 power pins + 2 CAN pins); the same part is listed for both.
- Published KE 2.4 V/krpm does not match KV 41 rpm/V (1000/KV ≈ 24.4 V/krpm). It is probably a typo for ≈24.
---

# CubeMars AKH70-48 V1.0 KV41

**Geared actuator**: 48:1 planetary, integrated driver, 2 encoders.

**Quick reference**

- 48 V: 74 N·m rated / 222 N·m peak · 28 RPM rated / 35 RPM no-load · 6 A rated / 18 A peak
- 1396 g · Ø90 × 80.5 mm, 7 mm bore

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Peak current 18 A is from the detailed spec; the overview table lists 21 A.
- Length 80.5 mm and 7 mm hollow-shaft bore are user-supplied measurements; the overview table lists φ90×81.5 mm.
- CAN and power share one XT30PW (2+2)-M connector (2 power pins + 2 CAN pins); the same part is listed for both.
- Published KE 2.4 V/krpm does not match KV 41 rpm/V (1000/KV ≈ 24.4 V/krpm). It is probably a typo for ≈24.
