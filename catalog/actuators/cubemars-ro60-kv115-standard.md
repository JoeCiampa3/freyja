---
schema: actuator-spec/v1
id: cubemars-ro60-kv115-standard
manufacturer: CubeMars
model: RO60
version: null
variant: Standard (with Hall)
kv_in_name: 115
full_name: RO60 KV115
series: RO
series_name: RO Series Frameless Outrunner Torque Motor
category: frameless_outrunner
frameless: true
product_url: https://www.cubemars.com/product/ro60-kv115-standard-with-hall-frameless-torque-motor.html
applications:
- cobot arm
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 48
ratings:
- voltage_v: 48
  rated_power_w: 352
  rated_torque_nm: 0.8
  rated_current_a: 8.5
  rated_speed_rpm: 4200
  peak_torque_nm: 2.4
  peak_current_a: 40
  no_load_speed_rpm: 5520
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
  kv_rpm_per_v: 115
  kt_nm_per_a: 0.094
  ke_v_per_krpm: 8.28
  km_nm_per_sqrt_w: 0.17
  resistance_ll_mohm: 300
  inductance_ll_uh: 395
  rotor_inertia_gcm2: 1161
  mechanical_time_constant_ms: 2.86
  electrical_time_constant_ms: 1.32
  cogging_torque_mnm: 4.19
  insulation_class: F
  insulation_withstand: 500V
  insulation_resistance: 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: true
  temperature_sensor:
    present: true
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 248
  outer_diameter_mm: 73.8
  length_mm: 23
  hollow_bore_mm: null
  rotor_mass_g: 105
  stator_mass_g: 143
  max_torque_density_nm_per_kg: 9.68
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra:
  sensor_wires: 30 AWG silicone, 100±5 mm, tinned 5±2 mm
  phase_lead_out: enamelled wire straight out, 100±5 mm, tinned 5±2 mm
  three_phase_wire_mm: 3
suspect_fields: []
notes:
- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
- Cogging torque 4.19 mN·m is from the electrical table. The mechanical table lists 15 N·mm (= 15 mN·m).
---

# CubeMars RO60 KV115 — Standard (with Hall)

**FRAMELESS OUTRUNNER torque motor**: rotor + stator only, with the rotor outside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them. Hall sensors and a temperature sensor are included.

**Quick reference**

- 48 V: 0.8 N·m rated / 2.4 N·m peak · 4200 RPM rated / 5520 RPM no-load · 8.5 A rated / 40 A peak
- 248 g · Ø73.8 × 23 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
- Cogging torque 4.19 mN·m is from the electrical table. The mechanical table lists 15 N·mm (= 15 mN·m).
