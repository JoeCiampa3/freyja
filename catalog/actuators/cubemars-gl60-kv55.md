---
schema: actuator-spec/v1
id: cubemars-gl60-kv55
manufacturer: CubeMars
model: GL60
version: null
variant: null
kv_in_name: 55
full_name: GL60 KV55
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
  rated_power_w: null
  rated_torque_nm: 0.6
  rated_current_a: 2.93
  rated_speed_rpm: 840
  peak_torque_nm: 1.75
  peak_current_a: 8.9
  no_load_speed_rpm: 1140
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
  kv_rpm_per_v: 47.5
  kt_nm_per_a: 0.205
  ke_v_per_krpm: 20.05
  km_nm_per_sqrt_w: 0.18713854
  resistance_ll_mohm: 1200
  inductance_ll_uh: 900
  rotor_inertia_gcm2: 355
  mechanical_time_constant_ms: 1.01
  electrical_time_constant_ms: 0.75
  cogging_torque_mnm: null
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
  mass_g: 226
  outer_diameter_mm: 69
  length_mm: 22.3
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 7.74
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields: []
notes:
- The model name says KV55, but the published KV is 47.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- This winding is listed on the GL60 product page but not in the overview table. The URL points to the GL60 KV25 page.
- Dimensions are assumed to match the GL60 KV25. Rated power and cogging torque are not published.
---

# CubeMars GL60 KV55

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 24 V: 0.6 N·m rated / 1.75 N·m peak · 840 RPM rated / 1140 RPM no-load · 2.93 A rated / 8.9 A peak
- 226 g · Ø69 × 22.3 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- The model name says KV55, but the published KV is 47.5 rpm/V. The published value is stored in motor.kv_rpm_per_v.
- This winding is listed on the GL60 product page but not in the overview table. The URL points to the GL60 KV25 page.
- Dimensions are assumed to match the GL60 KV25. Rated power and cogging torque are not published.
