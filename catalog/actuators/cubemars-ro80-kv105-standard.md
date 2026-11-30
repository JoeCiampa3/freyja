---
schema: actuator-spec/v1
id: cubemars-ro80-kv105-standard
manufacturer: CubeMars
model: RO80
version: null
variant: Standard (with Hall)
kv_in_name: 105
full_name: RO80 KV105
series: RO
series_name: RO Series Frameless Outrunner Torque Motor
category: frameless_outrunner
frameless: true
product_url: https://www.cubemars.com/product/ro80-kv105-standard-with-hall-frameless-torque-motor.html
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
  rated_power_w: 490
  rated_torque_nm: 1.3
  rated_current_a: 15
  rated_speed_rpm: 3600
  peak_torque_nm: 4
  peak_current_a: 50
  no_load_speed_rpm: 5040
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
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 105
  kt_nm_per_a: 0.087
  ke_v_per_krpm: 9.07
  km_nm_per_sqrt_w: 0.25
  resistance_ll_mohm: 120
  inductance_ll_uh: 103
  rotor_inertia_gcm2: 2612
  mechanical_time_constant_ms: 2.95
  electrical_time_constant_ms: 0.86
  cogging_torque_mnm: 23.6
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
  mass_g: 352
  outer_diameter_mm: 92.6
  length_mm: 26.4
  hollow_bore_mm: null
  rotor_mass_g: 148
  stator_mass_g: 204
  max_torque_density_nm_per_kg: 11.36
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra:
  sensor_wires: 30 AWG silicone, 100±5 mm, tinned 5±2 mm
  phase_lead_out: enamelled wire straight out, 100±5 mm, tinned 5±2 mm
  three_phase_wire_mm: 3.5
suspect_fields: []
notes:
- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
---

# CubeMars RO80 KV105 — Standard (with Hall)

**FRAMELESS OUTRUNNER torque motor**: rotor + stator only, with the rotor outside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them. Hall sensors and a temperature sensor are included.

**Quick reference**

- 48 V: 1.3 N·m rated / 4 N·m peak · 3600 RPM rated / 5040 RPM no-load · 15 A rated / 50 A peak
- 352 g · Ø92.6 × 26.4 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
