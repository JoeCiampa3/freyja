---
schema: actuator-spec/v1
id: cubemars-gl60-kv25
manufacturer: CubeMars
model: GL60
version: null
variant: null
kv_in_name: 25
full_name: GL60 KV25
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl60-kv25-gimbal-motor.html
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
  rated_power_w: 20
  rated_torque_nm: 0.6
  rated_current_a: 1.35
  rated_speed_rpm: 310
  peak_torque_nm: 1.75
  peak_current_a: 4
  no_load_speed_rpm: 516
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
  kv_rpm_per_v: 21.5
  kt_nm_per_a: 0.45
  ke_v_per_krpm: 44.3
  km_nm_per_sqrt_w: 0.191880645
  resistance_ll_mohm: 5500
  inductance_ll_uh: 2720
  rotor_inertia_gcm2: 355
  mechanical_time_constant_ms: 0.96
  electrical_time_constant_ms: 0.49
  cogging_torque_mnm: 25.842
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
  mass_g: 230
  outer_diameter_mm: 69
  length_mm: 22.3
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 7.61
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV25, but the published KV is 21.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
---

# CubeMars GL60 KV25

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 24 V: 0.6 N·m rated / 1.75 N·m peak · 310 RPM rated / 516 RPM no-load · 1.35 A rated / 4 A peak
- 230 g · Ø69 × 22.3 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV25, but the published KV is 21.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
