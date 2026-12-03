---
schema: actuator-spec/v1
id: cubemars-ri20-kv600
manufacturer: CubeMars
model: RI20
version: null
variant: null
kv_in_name: 600
full_name: RI20 KV600
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri20-kv600-frameless-torque-motor.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 16
ratings:
- voltage_v: 16
  rated_power_w: 18
  rated_torque_nm: 0.024
  rated_current_a: 1.47
  rated_speed_rpm: 7452
  peak_torque_nm: 0.072
  peak_current_a: 4.4
  no_load_speed_rpm: 9600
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
  kv_rpm_per_v: 600
  kt_nm_per_a: 0.01592
  ke_v_per_krpm: 1.6
  km_nm_per_sqrt_w: 0.0115
  resistance_ll_mohm: 1890
  inductance_ll_uh: 450
  rotor_inertia_gcm2: 1.38
  mechanical_time_constant_ms: 1.03
  electrical_time_constant_ms: 0.24
  cogging_torque_mnm: 0.981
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
  mass_g: 20
  outer_diameter_mm: 25
  length_mm: 14.5
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 4.85
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
price_usd:
  value: 42.9
  currency: USD
  source: https://www.cubemars.com/product/ri20-kv600-frameless-torque-motor.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03)
extra: {}
suspect_fields:
- physical.max_torque_density_nm_per_kg
notes:
- KE was published as 0.0016 'V/kRPM'. That is a unit-label error (it is V/rpm), so 1.6 V/krpm is stored.
- The overview table lists resistance 1.89 and inductance 0.45; these appear to be in Ω and mH. The detailed spec gives 1890 mΩ and 450 µH.
- Published max torque density 4.85 N·m/kg disagrees with peak torque ÷ mass = 3.6 N·m/kg.
---

# CubeMars RI20 KV600

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 16 V: 0.024 N·m rated / 0.072 N·m peak · 7452 RPM rated / 9600 RPM no-load · 1.47 A rated / 4.4 A peak
- 20 g · Ø25 × 14.5 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- KE was published as 0.0016 'V/kRPM'. That is a unit-label error (it is V/rpm), so 1.6 V/krpm is stored.
- The overview table lists resistance 1.89 and inductance 0.45; these appear to be in Ω and mH. The detailed spec gives 1890 mΩ and 450 µH.
- Published max torque density 4.85 N·m/kg disagrees with peak torque ÷ mass = 3.6 N·m/kg.
