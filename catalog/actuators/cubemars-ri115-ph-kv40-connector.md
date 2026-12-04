---
schema: actuator-spec/v1
id: cubemars-ri115-ph-kv40-connector
manufacturer: CubeMars
model: RI115-PH
version: null
variant: With Connector
kv_in_name: 40
full_name: RI115-PH KV40
series: RI-PH
series_name: RI Potting Series (potted frameless inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri115-ph-kv40-potting-frameless-torque-motor.html
applications: null
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: null
  rated_torque_nm: null
  rated_current_a: null
  rated_speed_rpm: null
  peak_torque_nm: null
  peak_current_a: null
  no_load_speed_rpm: 955
- voltage_v: 48
  rated_power_w: 824
  rated_torque_nm: 5.5
  rated_current_a: 20
  rated_speed_rpm: 1430
  peak_torque_nm: 16
  peak_current_a: 52
  no_load_speed_rpm: 1920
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
  winding: star
  pole_pairs: 20
  slots: 36
  kv_rpm_per_v: 40
  kt_nm_per_a: 0.29
  ke_v_per_krpm: 25
  km_nm_per_sqrt_w: 0.66
  resistance_ll_mohm: 119
  inductance_ll_uh: 250
  rotor_inertia_gcm2: 3461
  mechanical_time_constant_ms: 0.8
  electrical_time_constant_ms: 1.8
  cogging_torque_mnm: 74.583
  insulation_class: H
  insulation_withstand: 500VDC
  insulation_resistance: 100MΩ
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
  mass_g: 1108
  outer_diameter_mm: 115
  length_mm: 42
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 15
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 85
  noise_db_at_65cm: null
price_usd:
  value: 199.9
  currency: USD
  source: https://www.cubemars.com/product/ri115-ph-kv40-potting-frameless-torque-motor.html
  read: '2026-12-03'
  note: CubeMars product page, 'RI115-PH KV40 With Connector', price shown for one unit (read 2026-12-03); RobotShop (robotshop.com, US store) lists it at 225.89 USD (13 % above)
extra: {}
suspect_fields: []
notes:
- 'Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.025 ''V/kRPM'', τm 0.0008 ''ms'', τe 0.0018 ''ms'').'
- Resistance 119 mΩ and inductance 250 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 134 mΩ and 245 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- 'Potted stator. Variant ''With Connector'': leads terminate in a connector.'
- Max continuous power is 824 W in the detailed spec and 823 W in the overview table.
---

# CubeMars RI115-PH KV40 — With Connector

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: ? N·m rated / ? N·m peak · ? RPM rated / 955 RPM no-load · ? A rated / ? A peak
- 48 V: 5.5 N·m rated / 16 N·m peak · 1430 RPM rated / 1920 RPM no-load · 20 A rated / 52 A peak
- 1108 g · Ø115 × 42 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Published KE and time constants have unit-label errors: KE was given in V/rpm and the time constants in seconds. Stored values are converted (published: KE 0.025 'V/kRPM', τm 0.0008 'ms', τe 0.0018 'ms').
- Resistance 119 mΩ and inductance 250 µH are from the detailed spec, where they are labelled 'phase'. The overview table lists 134 mΩ and 245 µH phase-to-phase.
- 24 V no-load speed is published; the other 24 V ratings are not.
- Peak current is published as a reference value ('Ref').
- Potted stator. Variant 'With Connector': leads terminate in a connector.
- Max continuous power is 824 W in the detailed spec and 823 W in the overview table.
