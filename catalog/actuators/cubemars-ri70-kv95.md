---
schema: actuator-spec/v1
id: cubemars-ri70-kv95
manufacturer: CubeMars
model: RI70
version: null
variant: null
kv_in_name: 95
full_name: RI70 KV95
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri70-kv95-frameless-inrunner-torque-motor.html
applications:
- cobot arm
- exoskeleton
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: 125
  rated_torque_nm: 0.94
  rated_current_a: 7.1
  rated_speed_rpm: 1270
  peak_torque_nm: 2.68
  peak_current_a: 21
  no_load_speed_rpm: 1956
- voltage_v: 36
  rated_power_w: null
  rated_torque_nm: 0.94
  rated_current_a: 7.1
  rated_speed_rpm: 1990
  peak_torque_nm: 2.68
  peak_current_a: 21
  no_load_speed_rpm: 2934
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 0.94
  rated_current_a: 7.1
  rated_speed_rpm: 2710
  peak_torque_nm: 2.68
  peak_current_a: 21
  no_load_speed_rpm: 3912
mechanical:
  gearbox_type: none
  reduction_ratio: 1
  backlash_arcmin: null
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 14
  slots: null
  kv_rpm_per_v: 95
  kt_nm_per_a: 0.13
  ke_v_per_krpm: 11.69
  km_nm_per_sqrt_w: 0.2011
  resistance_ll_mohm: 418
  inductance_ll_uh: 622.7
  rotor_inertia_gcm2: 92.15
  mechanical_time_constant_ms: 0.23
  electrical_time_constant_ms: 1.49
  cogging_torque_mnm: 24.158
  insulation_class: C
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: false
  temperature_sensor:
    present: null
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 270.4
  outer_diameter_mm: 76
  length_mm: 24
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 9.91
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
---

# CubeMars RI70 KV95

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 0.94 N·m rated / 2.68 N·m peak · 1270 RPM rated / 1956 RPM no-load · 7.1 A rated / 21 A peak
- 36 V: 0.94 N·m rated / 2.68 N·m peak · 1990 RPM rated / 2934 RPM no-load · 7.1 A rated / 21 A peak
- 48 V: 0.94 N·m rated / 2.68 N·m peak · 2710 RPM rated / 3912 RPM no-load · 7.1 A rated / 21 A peak
- 270.4 g · Ø76 × 24 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
