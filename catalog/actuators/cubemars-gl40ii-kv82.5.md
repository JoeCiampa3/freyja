---
schema: actuator-spec/v1
id: cubemars-gl40ii-kv82.5
manufacturer: CubeMars
model: GL40 II
version: null
variant: null
kv_in_name: 82.5
full_name: GL40 II KV82.5
series: GL II
series_name: GL II Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl40-II-kv82-5-gimbal-motor.html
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
  rated_power_w: 19
  rated_torque_nm: 0.25
  rated_current_a: 1.88
  rated_speed_rpm: 697
  peak_torque_nm: 0.68
  peak_current_a: 5.22
  no_load_speed_rpm: 1388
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
  kv_rpm_per_v: 82.5
  kt_nm_per_a: 0.11
  ke_v_per_krpm: 11.5
  km_nm_per_sqrt_w: 0.06392
  resistance_ll_mohm: 3000
  inductance_ll_uh: 1320
  rotor_inertia_gcm2: 79.45
  mechanical_time_constant_ms: 2.045
  electrical_time_constant_ms: 0.44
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
  mass_g: 125
  outer_diameter_mm: 46.1
  length_mm: 33.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 60.71
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- KE was published as 0.0115 'V/krpm'. That is a unit-label error (it is V/rpm), so 11.5 V/krpm is stored.
- Published max torque density 60.71 N·m/kg disagrees with peak torque ÷ mass = 5.4 N·m/kg.
---

# CubeMars GL40 II KV82.5

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 16 V: 0.25 N·m rated / 0.68 N·m peak · 697 RPM rated / 1388 RPM no-load · 1.88 A rated / 5.22 A peak
- 125 g · Ø46.1 × 33.5 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- KE was published as 0.0115 'V/krpm'. That is a unit-label error (it is V/rpm), so 11.5 V/krpm is stored.
- Published max torque density 60.71 N·m/kg disagrees with peak torque ÷ mass = 5.4 N·m/kg.
