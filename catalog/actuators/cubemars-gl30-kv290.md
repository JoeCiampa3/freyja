---
schema: actuator-spec/v1
id: cubemars-gl30-kv290
manufacturer: CubeMars
model: GL30
version: null
variant: null
kv_in_name: 290
full_name: GL30 KV290
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl30-kv290-gimbal-motor.html
applications:
- gimbal
- radar
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: false
  encoder_count: null
nominal_voltage_v: 12
ratings:
- voltage_v: 12
  rated_power_w: 16
  rated_torque_nm: 0.08
  rated_current_a: 2.13
  rated_speed_rpm: 1990
  peak_torque_nm: 0.28
  peak_current_a: 7.4
  no_load_speed_rpm: 3060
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
  pole_pairs: 7
  slots: null
  kv_rpm_per_v: 255
  kt_nm_per_a: 0.038
  ke_v_per_krpm: 3.73
  km_nm_per_sqrt_w: 0.030721179
  resistance_ll_mohm: 1530
  inductance_ll_uh: 330
  rotor_inertia_gcm2: 24.2
  mechanical_time_constant_ms: 2.56
  electrical_time_constant_ms: 0.22
  cogging_torque_mnm: 8.98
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
  mass_g: 41
  outer_diameter_mm: 34.5
  length_mm: 15.7
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 6.83
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV290, but the published KV is 255 rpm/V. The published value is stored in motor.kv_rpm_per_v.
---

# CubeMars GL30 KV290

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 12 V: 0.08 N·m rated / 0.28 N·m peak · 1990 RPM rated / 3060 RPM no-load · 2.13 A rated / 7.4 A peak
- 41 g · Ø34.5 × 15.7 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV290, but the published KV is 255 rpm/V. The published value is stored in motor.kv_rpm_per_v.
