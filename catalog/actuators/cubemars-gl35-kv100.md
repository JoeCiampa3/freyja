---
schema: actuator-spec/v1
id: cubemars-gl35-kv100
manufacturer: CubeMars
model: GL35
version: null
variant: null
kv_in_name: 100
full_name: GL35 KV100
series: GL
series_name: GL Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl35-kv100-gimbal-motor.html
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
  rated_power_w: 13
  rated_torque_nm: 0.15
  rated_current_a: 1.3
  rated_speed_rpm: 815
  peak_torque_nm: 0.46
  peak_current_a: 4
  no_load_speed_rpm: 1320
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
  kv_rpm_per_v: 82.5
  kt_nm_per_a: 0.115
  ke_v_per_krpm: 11.54
  km_nm_per_sqrt_w: 0.060610322
  resistance_ll_mohm: 3600
  inductance_ll_uh: 2100
  rotor_inertia_gcm2: 61
  mechanical_time_constant_ms: 1.66
  electrical_time_constant_ms: 0.58
  cogging_torque_mnm: 9.876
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
  mass_g: 90
  outer_diameter_mm: 41.8
  length_mm: 21
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 5.11
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV100, but the published KV is 82.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- 'Resistance 3600 mΩ is from the detailed spec. The overview table lists 23600 mΩ, which is likely a typo: L/R = 2100 µH / 3600 mΩ = 0.58 ms matches the published τe.'
---

# CubeMars GL35 KV100

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 16 V: 0.15 N·m rated / 0.46 N·m peak · 815 RPM rated / 1320 RPM no-load · 1.3 A rated / 4 A peak
- 90 g · Ø41.8 × 21 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV100, but the published KV is 82.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- Resistance 3600 mΩ is from the detailed spec. The overview table lists 23600 mΩ, which is likely a typo: L/R = 2100 µH / 3600 mΩ = 0.58 ms matches the published τe.
