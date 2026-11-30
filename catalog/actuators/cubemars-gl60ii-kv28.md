---
schema: actuator-spec/v1
id: cubemars-gl60ii-kv28
manufacturer: CubeMars
model: GL60 II
version: null
variant: null
kv_in_name: 28
full_name: GL60 II KV28
series: GL II
series_name: GL II Gimbal Motor
category: gimbal_motor
frameless: false
product_url: https://www.cubemars.com/product/gl60-II-kv28-gimbal-motor.html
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
- voltage_v: 16
  rated_power_w: 10
  rated_torque_nm: 0.6
  rated_current_a: 1.56
  rated_speed_rpm: 153
  peak_torque_nm: 1.0
  peak_current_a: 2.75
  no_load_speed_rpm: 448
- voltage_v: 24
  rated_power_w: null
  rated_torque_nm: 0.6
  rated_current_a: 1.54
  rated_speed_rpm: 319
  peak_torque_nm: 1.5
  peak_current_a: 4.09
  no_load_speed_rpm: null
mechanical:
  gearbox_type: none
  reduction_ratio: 1
  backlash_arcmin: null
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: null
  winding: null
  pole_pairs: 14
  slots: 24
  kv_rpm_per_v: 28
  kt_nm_per_a: 0.34
  ke_v_per_krpm: null
  km_nm_per_sqrt_w: null
  resistance_ll_mohm: 5800
  inductance_ll_uh: 6000
  rotor_inertia_gcm2: 401.086
  mechanical_time_constant_ms: null
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: H
  insulation_withstand: 500V 5mA/2s (coil)
  insulation_resistance: null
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
  mass_g: 276
  outer_diameter_mm: 70.5
  length_mm: 33.6
  hollow_bore_mm: 20
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: null
environment:
  operating_temp_min_c: null
  operating_temp_max_c: null
  noise_db_at_65cm: null
extra:
  configuration: 24N28P
  copper_wire_grade: Class E, 150 °C
  enamelled_wire_grade: Class H, 180 °C
  stator: rust-proof, 180 °C coating
  bearings: 6705 ZZ
  package_dimensions_mm: 160 × 122 × 42
suspect_fields: []
notes:
- Configuration 24N28P means 24 slots and 28 magnet poles, which is 14 pole pairs. The overview table lists 28 pole pairs, which is the pole count.
- Bore was published as 'Bore size φ20' and is stored as physical.hollow_bore_mm.
- No-load speed is published for 16 V only. The insulation class is taken from the enamelled-wire grade (H).
---

# CubeMars GL60 II KV28

**Gimbal motor**: housed direct-drive outrunner (not frameless), no gearbox, no integrated driver.

**Quick reference**

- 16 V: 0.6 N·m rated / 1 N·m peak · 153 RPM rated / 448 RPM no-load · 1.56 A rated / 2.75 A peak
- 24 V: 0.6 N·m rated / 1.5 N·m peak · 319 RPM rated / ? RPM no-load · 1.54 A rated / 4.09 A peak
- 276 g · Ø70.5 × 33.6 mm, 20 mm bore

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Configuration 24N28P means 24 slots and 28 magnet poles, which is 14 pole pairs. The overview table lists 28 pole pairs, which is the pole count.
- Bore was published as 'Bore size φ20' and is stored as physical.hollow_bore_mm.
- No-load speed is published for 16 V only. The insulation class is taken from the enamelled-wire grade (H).
