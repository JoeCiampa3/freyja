---
schema: actuator-spec/v1
id: cubemars-ro100-kv55-standard
manufacturer: CubeMars
model: RO100
version: null
variant: Standard (with Hall)
kv_in_name: 55
full_name: RO100 KV55
series: RO
series_name: RO Series Frameless Outrunner Torque Motor
category: frameless_outrunner
frameless: true
product_url: https://www.cubemars.com/product/ro100-kv55-standard-with-hall-frameless-torque-motor.html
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
  rated_power_w: 838
  rated_torque_nm: 4
  rated_current_a: 20
  rated_speed_rpm: 2000
  peak_torque_nm: 12
  peak_current_a: 62
  no_load_speed_rpm: 2550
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
  kv_rpm_per_v: 55
  kt_nm_per_a: 0.2
  ke_v_per_krpm: 18.67
  km_nm_per_sqrt_w: 0.53
  resistance_ll_mohm: 143
  inductance_ll_uh: 137
  rotor_inertia_gcm2: 8700
  mechanical_time_constant_ms: 1.73
  electrical_time_constant_ms: 0.96
  cogging_torque_mnm: 90.257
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
  mass_g: 710
  outer_diameter_mm: 113.5
  length_mm: 36.2
  hollow_bore_mm: null
  rotor_mass_g: 324
  stator_mass_g: 356
  max_torque_density_nm_per_kg: 16.9
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra:
  sensor_wires: 30 AWG silicone, 100±5 mm, tinned 5±2 mm
  phase_lead_out: enamelled wire straight out, 100±5 mm, tinned 5±2 mm
  three_phase_wire_mm: 4.5
suspect_fields: []
notes:
- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
- Rotor (324 g) + stator (356 g) = 680 g, below the 710 g total; the difference is presumably the Hall board and wiring.
- Cogging torque 90.257 mN·m is from the electrical table. The mechanical table lists 55 N·mm (= 55 mN·m).
---

# CubeMars RO100 KV55 — Standard (with Hall)

**FRAMELESS OUTRUNNER torque motor**: rotor + stator only, with the rotor outside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them. Hall sensors and a temperature sensor are included.

**Quick reference**

- 48 V: 4 N·m rated / 12 N·m peak · 2000 RPM rated / 2550 RPM no-load · 20 A rated / 62 A peak
- 710 g · Ø113.5 × 36.2 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Electrical parameters are published only in the Lite table. The overview table shows they are identical for Standard and Lite; Standard and Lite differ in outer dimensions, rotor mass and inertia, and sensors.
- Hall sensors and a temperature sensor are included (the sensor part number is not published).
- Rotor (324 g) + stator (356 g) = 680 g, below the 710 g total; the difference is presumably the Hall board and wiring.
- Cogging torque 90.257 mN·m is from the electrical table. The mechanical table lists 55 N·mm (= 55 mN·m).
