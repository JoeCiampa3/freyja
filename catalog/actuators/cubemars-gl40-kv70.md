---
schema: actuator-spec/v1
id: cubemars-gl40-kv70
manufacturer: CubeMars
model: GL40
version: null
variant: null
kv_in_name: 70
full_name: GL40 KV70
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl40-kv70-gimbal-motor.html
applications:
- gimbal
- radar
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: false
  encoder_count: null
nominal_voltage_v: 16
ratings:
- voltage_v: 16
  rated_power_w: 12
  rated_torque_nm: 0.25
  rated_current_a: 1.62
  rated_speed_rpm: 430
  peak_torque_nm: 0.5
  peak_current_a: 3.3
  no_load_speed_rpm: 1015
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
  winding: star
  pole_pairs: 14
  slots: null
  kv_rpm_per_v: 63.5
  kt_nm_per_a: 0.15
  ke_v_per_krpm: 15.0
  km_nm_per_sqrt_w: 0.070710678
  resistance_ll_mohm: 4500
  inductance_ll_uh: 1800
  rotor_inertia_gcm2: 74
  mechanical_time_constant_ms: 1.48
  electrical_time_constant_ms: 0.4
  cogging_torque_mnm: 7.76
  insulation_class: H
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: null
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 107
  outer_diameter_mm: 46.5
  length_mm: 21.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 4.67
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV70, but the published KV is 63.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
---

# CubeMars GL40 KV70

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 16 V: 0.25 N·m rated / 0.5 N·m peak · 430 RPM rated / 1015 RPM no-load · 1.62 A rated / 3.3 A peak
- 107 g · Ø46.5 × 21.5 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV70, but the published KV is 63.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
