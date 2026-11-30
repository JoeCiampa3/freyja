---
schema: actuator-spec/v1
id: cubemars-gl100-kv10
manufacturer: CubeMars
model: GL100
version: null
variant: null
kv_in_name: 10
full_name: GL100 KV10
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl100-kv10-gimbal-motor.html
applications:
- gimbal
- radar
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: false
  encoder_count: null
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 41
  rated_torque_nm: 3
  rated_current_a: 2.9
  rated_speed_rpm: 130
  peak_torque_nm: 7.7
  peak_current_a: 7.8
  no_load_speed_rpm: 223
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
  pole_pairs: 20
  slots: null
  kv_rpm_per_v: 9.3
  kt_nm_per_a: 1.03
  ke_v_per_krpm: 102.4
  km_nm_per_sqrt_w: 0.63272397
  resistance_ll_mohm: 2650
  inductance_ll_uh: 2350
  rotor_inertia_gcm2: 2310
  mechanical_time_constant_ms: 0.58
  electrical_time_constant_ms: 0.89
  cogging_torque_mnm: 87.245
  insulation_class: H
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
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
  mass_g: 698
  outer_diameter_mm: 106.8
  length_mm: 34.2
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 11.03
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV10, but the published KV is 9.3 rpm/V. The published value is stored in motor.kv_rpm_per_v.
---

# CubeMars GL100 KV10

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 24 V: 3 N·m rated / 7.7 N·m peak · 130 RPM rated / 223 RPM no-load · 2.9 A rated / 7.8 A peak
- 698 g · Ø106.8 × 34.2 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV10, but the published KV is 9.3 rpm/V. The published value is stored in motor.kv_rpm_per_v.
