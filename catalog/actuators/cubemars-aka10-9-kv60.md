---
schema: actuator-spec/v1
id: cubemars-aka10-9-kv60
manufacturer: CubeMars
model: AKA10-9
version: null
variant: null
kv_in_name: 60
full_name: AKA10-9 KV60
series: AKA
series_name: AKA Series Robotic Actuator
category: geared_actuator
frameless: false
product_url: https://www.cubemars.com/product/aka10-9-kv60-robotic-actuator.html
applications:
- AGV
- wheeled robot
last_updated: '2026-11-29'
integration:
  housed: true
  driver: true
  gearbox: true
  encoder_count: 1
nominal_voltage_v: 48
ratings:
- voltage_v: 48
  rated_power_w: 205
  rated_torque_nm: 18
  rated_current_a: 10.6
  rated_speed_rpm: 109
  peak_torque_nm: 53
  peak_current_a: 32
  no_load_speed_rpm: 280
mechanical:
  gearbox_type: planetary
  reduction_ratio: 9
  backlash_arcmin: 9.0
  back_drive_torque_nm: 0.8
  bearing_dynamic_load_n: null
  bearing_static_load_n: null
motor:
  phases: 3
  drive_method: FOC
  winding: star
  pole_pairs: 21
  slots: null
  kv_rpm_per_v: 60
  kt_nm_per_a: 0.16
  ke_v_per_krpm: 16.7
  km_nm_per_sqrt_w: 0.32
  resistance_ll_mohm: 248
  inductance_ll_uh: 235
  rotor_inertia_gcm2: 1002
  mechanical_time_constant_ms: 1.9
  electrical_time_constant_ms: 0.94
  cogging_torque_mnm: null
  insulation_class: C
  insulation_withstand: 1000V 5mA/2s
  insulation_resistance: 1000V 10MΩ
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: null
  temperature_sensor:
    present: true
    part: NTC MF51B 103F3950
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 1060
  outer_diameter_mm: 100
  length_mm: 70
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 53
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: 50
price_usd:
  value: 798.9
  currency: USD
  source: https://www.cubemars.com/product/aka10-9-kv60-robotic-actuator.html
  read: '2026-12-03'
  note: CubeMars product page, price shown for one unit (read 2026-12-03); RobotShop (robotshop.com, US store) lists it at 902.76 USD (13 % above, special order)
extra:
  rated_radial_load_kg: 50
  noise_test_condition: 65 cm, ambient 45 dB, 1200 RPM
suspect_fields: []
notes:
- KE was published as 0.0167 V/krpm. That is a unit-label error (it is 0.0167 V/rpm), so 16.7 V/krpm is stored.
- No-load speed 280 RPM is from the detailed spec; the overview table lists 320 RPM.
- Backlash published as 0.15° (converted to 9 arcmin).
- Encoder type and resolution are not published (the overview table lists a single encoder).
---

# CubeMars AKA10-9 KV60

**Geared actuator**: 9:1 planetary, integrated driver, 1 encoder.

**Quick reference**

- 48 V: 18 N·m rated / 53 N·m peak · 109 RPM rated / 280 RPM no-load · 10.6 A rated / 32 A peak
- 1060 g · Ø100 × 70 mm

Torque and speed are at the output. Motor constants (KV, KT, KE, Km, R, L, inertia) refer to the motor rotor, before the reduction. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- KE was published as 0.0167 V/krpm. That is a unit-label error (it is 0.0167 V/rpm), so 16.7 V/krpm is stored.
- No-load speed 280 RPM is from the detailed spec; the overview table lists 320 RPM.
- Backlash published as 0.15° (converted to 9 arcmin).
- Encoder type and resolution are not published (the overview table lists a single encoder).
