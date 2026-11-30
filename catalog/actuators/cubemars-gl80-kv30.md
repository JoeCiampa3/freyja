---
schema: actuator-spec/v1
id: cubemars-gl80-kv30
manufacturer: CubeMars
model: GL80
version: null
variant: null
kv_in_name: 30
full_name: GL80 KV30
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl80-kv30-gimbal-motor.html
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
  rated_power_w: 48
  rated_torque_nm: 1
  rated_current_a: 2.8
  rated_speed_rpm: 450
  peak_torque_nm: 2.9
  peak_current_a: 8.2
  no_load_speed_rpm: 650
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
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 27
  kt_nm_per_a: 0.356
  ke_v_per_krpm: 35.27
  km_nm_per_sqrt_w: 0.265346733
  resistance_ll_mohm: 1800
  inductance_ll_uh: 1100
  rotor_inertia_gcm2: 650
  mechanical_time_constant_ms: 0.92
  electrical_time_constant_ms: 0.61
  cogging_torque_mnm: 45.253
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
  mass_g: 315
  outer_diameter_mm: 87
  length_mm: 22.3
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 9.21
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV30, but the published KV is 27 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- Mass 315 g is from the detailed spec; the overview table lists 312 g.
---

# CubeMars GL80 KV30

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 24 V: 1 N·m rated / 2.9 N·m peak · 450 RPM rated / 650 RPM no-load · 2.8 A rated / 8.2 A peak
- 315 g · Ø87 × 22.3 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV30, but the published KV is 27 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- Mass 315 g is from the detailed spec; the overview table lists 312 g.
