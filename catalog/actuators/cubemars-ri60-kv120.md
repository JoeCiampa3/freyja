---
schema: actuator-spec/v1
id: cubemars-ri60-kv120
manufacturer: CubeMars
model: RI60
version: null
variant: null
kv_in_name: 120
full_name: RI60 KV120
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri60-kv120-frameless-inrunner-torque-motor.html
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
  rated_power_w: 85
  rated_torque_nm: 0.57
  rated_current_a: 5.6
  rated_speed_rpm: 1440
  peak_torque_nm: 1.63
  peak_current_a: 16.8
  no_load_speed_rpm: 2532
- voltage_v: 36
  rated_power_w: null
  rated_torque_nm: 0.57
  rated_current_a: 5.6
  rated_speed_rpm: 2320
  peak_torque_nm: 1.63
  peak_current_a: 16.8
  no_load_speed_rpm: 3798
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 0.57
  rated_current_a: 5.6
  rated_speed_rpm: 3190
  peak_torque_nm: 1.63
  peak_current_a: 16.8
  no_load_speed_rpm: 5064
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
  kv_rpm_per_v: 120
  kt_nm_per_a: 0.1
  ke_v_per_krpm: 9.03
  km_nm_per_sqrt_w: 0.1054
  resistance_ll_mohm: 900
  inductance_ll_uh: 877.5
  rotor_inertia_gcm2: 33.05
  mechanical_time_constant_ms: 0.3
  electrical_time_constant_ms: 0.98
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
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
  mass_g: 155.9
  outer_diameter_mm: 60
  length_mm: 23
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 10.46
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
- Cogging torque is left blank in the published spec.
---

# CubeMars RI60 KV120

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 0.57 N·m rated / 1.63 N·m peak · 1440 RPM rated / 2532 RPM no-load · 5.6 A rated / 16.8 A peak
- 36 V: 0.57 N·m rated / 1.63 N·m peak · 2320 RPM rated / 3798 RPM no-load · 5.6 A rated / 16.8 A peak
- 48 V: 0.57 N·m rated / 1.63 N·m peak · 3190 RPM rated / 5064 RPM no-load · 5.6 A rated / 16.8 A peak
- 155.9 g · Ø60 × 23 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed).
- Cogging torque is left blank in the published spec.
