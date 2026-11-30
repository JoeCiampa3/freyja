---
schema: actuator-spec/v1
id: cubemars-ri100-kv105
manufacturer: CubeMars
model: RI100
version: null
variant: null
kv_in_name: 105
full_name: RI100 KV105
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri100-kv105-frameless-inrunner-torque-motor.html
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
  rated_power_w: 252
  rated_torque_nm: 1.76
  rated_current_a: 13.6
  rated_speed_rpm: 1370
  peak_torque_nm: 4.95
  peak_current_a: 38.6
  no_load_speed_rpm: 2184
- voltage_v: 36
  rated_power_w: null
  rated_torque_nm: 1.76
  rated_current_a: 13.6
  rated_speed_rpm: 2100
  peak_torque_nm: 4.95
  peak_current_a: 38.6
  no_load_speed_rpm: 3276
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 1.76
  rated_current_a: 13.6
  rated_speed_rpm: 2825
  peak_torque_nm: 4.95
  peak_current_a: 38.6
  no_load_speed_rpm: 4368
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
  kv_rpm_per_v: 105
  kt_nm_per_a: 0.129
  ke_v_per_krpm: 10.47
  km_nm_per_sqrt_w: 0.3634
  resistance_ll_mohm: 126
  inductance_ll_uh: 366.7
  rotor_inertia_gcm2: 215.5
  mechanical_time_constant_ms: 0.16
  electrical_time_constant_ms: 2.91
  cogging_torque_mnm: 13.05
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
  mass_g: 500
  outer_diameter_mm: 104
  length_mm: 26
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 9.9
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
---

# CubeMars RI100 KV105

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 1.76 N·m rated / 4.95 N·m peak · 1370 RPM rated / 2184 RPM no-load · 13.6 A rated / 38.6 A peak
- 36 V: 1.76 N·m rated / 4.95 N·m peak · 2100 RPM rated / 3276 RPM no-load · 13.6 A rated / 38.6 A peak
- 48 V: 1.76 N·m rated / 4.95 N·m peak · 2825 RPM rated / 4368 RPM no-load · 13.6 A rated / 38.6 A peak
- 500 g · Ø104 × 26 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
