---
schema: actuator-spec/v1
id: cubemars-ake90-8-kv35
manufacturer: CubeMars
model: AKE90-8
version: null
variant: null
kv_in_name: 35
full_name: AKE90-8 KV35
series: AKE
series_name: AKE Series Quasi Direct Drive Motor
category: quasi_direct_drive
frameless: false
product_url: https://www.cubemars.com/product/ake90-8-kv35-quasi-direct-drive-actuator.html
applications:
- exoskeleton
last_updated: '2026-11-29'
integration:
  housed: true
  driver: false
  gearbox: true
  encoder_count: null
nominal_voltage_v: 48
ratings:
- voltage_v: 48
  rated_power_w: 700
  rated_torque_nm: 55
  rated_current_a: 21
  rated_speed_rpm: 120
  peak_torque_nm: 170
  peak_current_a: 72
  no_load_speed_rpm: 210
mechanical:
  gearbox_type: planetary
  reduction_ratio: 8
  backlash_arcmin: 9
  back_drive_torque_nm: null
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: delta
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 35
  kt_nm_per_a: 0.272
  ke_v_per_krpm: 28.5
  km_nm_per_sqrt_w: 0.67372
  resistance_ll_mohm: 164
  inductance_ll_uh: 235
  rotor_inertia_gcm2: 3377.08
  mechanical_time_constant_ms: 2.18
  electrical_time_constant_ms: 1.4329
  cogging_torque_mnm: null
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
  mass_g: 1400
  outer_diameter_mm: 107.5
  length_mm: 43.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 121.4
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
price_usd:
  value: 483.9
  currency: USD
  source: https://www.cubemars.com/product/ake90-8-kv35-quasi-direct-drive-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03); RobotShop (robotshop.com, US store) lists it at 546.81 USD (13 % above)
extra: {}
suspect_fields: []
notes:
- Resistance was published as '164 MΩ'; this is read as 164 mΩ.
- No encoder is listed.
---

# CubeMars AKE90-8 KV35

**Quasi-direct-drive motor**: housed motor with a 8:1 planetary stage, no integrated driver, encoders not specified.

**Quick reference**

- 48 V: 55 N·m rated / 170 N·m peak · 120 RPM rated / 210 RPM no-load · 21 A rated / 72 A peak
- 1400 g · Ø107.5 × 43.5 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Resistance was published as '164 MΩ'; this is read as 164 mΩ.
- No encoder is listed.
