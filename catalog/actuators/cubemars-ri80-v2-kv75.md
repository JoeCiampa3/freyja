---
schema: actuator-spec/v1
id: cubemars-ri80-v2-kv75
manufacturer: CubeMars
model: RI80
version: V2.0
variant: null
kv_in_name: 75
full_name: RI80 V2.0 KV75
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri80-v2-0-kv75-frameless-inrunner-torque-motor.html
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
  rated_power_w: 172
  rated_torque_nm: 1.45
  rated_current_a: 9.4
  rated_speed_rpm: 1135
  peak_torque_nm: 4.1
  peak_current_a: 27.6
  no_load_speed_rpm: 1480
- voltage_v: 36
  rated_power_w: null
  rated_torque_nm: 1.45
  rated_current_a: 9.4
  rated_speed_rpm: 1785
  peak_torque_nm: 4.1
  peak_current_a: 27.6
  no_load_speed_rpm: 2220
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 1.45
  rated_current_a: 9.4
  rated_speed_rpm: 2430
  peak_torque_nm: 4.1
  peak_current_a: 27.6
  no_load_speed_rpm: 2960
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
  pole_pairs: 8
  slots: null
  kv_rpm_per_v: 75
  kt_nm_per_a: 0.155
  ke_v_per_krpm: 15.5
  km_nm_per_sqrt_w: 0.2698
  resistance_ll_mohm: 330
  inductance_ll_uh: 510
  rotor_inertia_gcm2: 212.49
  mechanical_time_constant_ms: 0.29
  electrical_time_constant_ms: 1.55
  cogging_torque_mnm: 49.594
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
  mass_g: 411
  outer_diameter_mm: 85
  length_mm: 27
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 9.3
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
- Peak current 27.6 A is from the detailed spec. The overview table lists 9.4 A, which equals the rated current and is probably a copy error.
---

# CubeMars RI80 V2.0 KV75

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 1.45 N·m rated / 4.1 N·m peak · 1135 RPM rated / 1480 RPM no-load · 9.4 A rated / 27.6 A peak
- 36 V: 1.45 N·m rated / 4.1 N·m peak · 1785 RPM rated / 2220 RPM no-load · 9.4 A rated / 27.6 A peak
- 48 V: 1.45 N·m rated / 4.1 N·m peak · 2430 RPM rated / 2960 RPM no-load · 9.4 A rated / 27.6 A peak
- 411 g · Ø85 × 27 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
- Peak current 27.6 A is from the detailed spec. The overview table lists 9.4 A, which equals the rated current and is probably a copy error.
