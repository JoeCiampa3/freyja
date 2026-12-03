---
schema: actuator-spec/v1
id: cubemars-ri30-kv260
manufacturer: CubeMars
model: RI30
version: null
variant: null
kv_in_name: 260
full_name: RI30 KV260
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri30-kv260-frameless-torque-motor.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 24
ratings:
- voltage_v: 24
  rated_power_w: 33
  rated_torque_nm: 0.076
  rated_current_a: 1.98
  rated_speed_rpm: 4110
  peak_torque_nm: 0.23
  peak_current_a: 7.72
  no_load_speed_rpm: 6240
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
  pole_pairs: 7
  slots: 12
  kv_rpm_per_v: 260
  kt_nm_per_a: 0.03673
  ke_v_per_krpm: 3.8
  km_nm_per_sqrt_w: 0.0247
  resistance_ll_mohm: 2200
  inductance_ll_uh: 1410
  rotor_inertia_gcm2: 4.23
  mechanical_time_constant_ms: 0.69
  electrical_time_constant_ms: 0.641
  cogging_torque_mnm: 4.662
  insulation_class: H
  insulation_withstand: 500V 5mA/2s
  insulation_resistance: 500V 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: false
  temperature_sensor:
    present: null
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 40
  outer_diameter_mm: 38
  length_mm: 14
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 2.14
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
price_usd:
  value: 51.9
  currency: USD
  source: https://www.cubemars.com/product/ri30-kv260-frameless-torque-motor.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03)
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- KE was published as 0.0038 'V/kRPM'. That is a unit-label error (it is V/rpm), so 3.8 V/krpm is stored.
- The overview table lists resistance 2.2 and inductance 1.41; these appear to be in Ω and mH. The detailed spec gives 2200 mΩ and 1410 µH.
- Published max torque density 2.14 N·m/kg disagrees with peak torque ÷ mass = 5.8 N·m/kg.
---

# CubeMars RI30 KV260

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 0.076 N·m rated / 0.23 N·m peak · 4110 RPM rated / 6240 RPM no-load · 1.98 A rated / 7.72 A peak
- 40 g · Ø38 × 14 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- KE was published as 0.0038 'V/kRPM'. That is a unit-label error (it is V/rpm), so 3.8 V/krpm is stored.
- The overview table lists resistance 2.2 and inductance 1.41; these appear to be in Ω and mH. The detailed spec gives 2200 mΩ and 1410 µH.
- Published max torque density 2.14 N·m/kg disagrees with peak torque ÷ mass = 5.8 N·m/kg.
