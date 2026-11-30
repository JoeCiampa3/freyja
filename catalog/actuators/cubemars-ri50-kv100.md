---
schema: actuator-spec/v1
id: cubemars-ri50-kv100
manufacturer: CubeMars
model: RI50
version: null
variant: null
kv_in_name: 100
full_name: RI50 KV100
series: RI
series_name: RI Frameless Series (inrunner torque motor)
category: frameless_inrunner
frameless: true
product_url: https://www.cubemars.com/product/ri50-kv100-frameless-inrunner-torque-motor.html
applications:
- cobot arm
- exoskeleton
last_updated: '2026-11-29'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 48
ratings:
- voltage_v: 24
  rated_power_w: 66
  rated_torque_nm: 0.58
  rated_current_a: 4.8
  rated_speed_rpm: 1090
  peak_torque_nm: 1.67
  peak_current_a: 14.8
  no_load_speed_rpm: 2004
- voltage_v: 36
  rated_power_w: null
  rated_torque_nm: 0.58
  rated_current_a: 4.8
  rated_speed_rpm: 1860
  peak_torque_nm: 1.67
  peak_current_a: 14.8
  no_load_speed_rpm: 3006
- voltage_v: 48
  rated_power_w: null
  rated_torque_nm: 0.58
  rated_current_a: 4.8
  rated_speed_rpm: 2600
  peak_torque_nm: 1.67
  peak_current_a: 14.8
  no_load_speed_rpm: 4008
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
  pole_pairs: 7
  slots: null
  kv_rpm_per_v: 100
  kt_nm_per_a: 0.12
  ke_v_per_krpm: 11.41
  km_nm_per_sqrt_w: 0.1007
  resistance_ll_mohm: 1420
  inductance_ll_uh: 1500
  rotor_inertia_gcm2: 22.8
  mechanical_time_constant_ms: 0.22
  electrical_time_constant_ms: 1.06
  cogging_torque_mnm: 17.918
  insulation_class: C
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
  mass_g: 180.8
  outer_diameter_mm: 54
  length_mm: 27
  hollow_bore_mm: null
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: 9.24
environment:
  operating_temp_min_c: -20
  operating_temp_max_c: 50
  noise_db_at_65cm: null
extra:
  max_continuous_power_w: 100
suspect_fields: []
notes:
- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed). The detailed spec separately lists max continuous power as 100 W.
---

# CubeMars RI50 KV100

**FRAMELESS INRUNNER torque motor**: rotor + stator only, with the rotor inside the stator. There is no housing, shaft, bearings, encoder or driver, so the integrator must supply them.

**Quick reference**

- 24 V: 0.58 N·m rated / 1.67 N·m peak · 1090 RPM rated / 2004 RPM no-load · 4.8 A rated / 14.8 A peak
- 36 V: 0.58 N·m rated / 1.67 N·m peak · 1860 RPM rated / 3006 RPM no-load · 4.8 A rated / 14.8 A peak
- 48 V: 0.58 N·m rated / 1.67 N·m peak · 2600 RPM rated / 4008 RPM no-load · 4.8 A rated / 14.8 A peak
- 180.8 g · Ø54 × 27 mm

Direct drive: output = rotor. Full data is in the YAML front matter; field definitions are in `_SCHEMA.md`.

## Data notes

- Rated power is a single overview value; it matches the 24 V point (rated torque × 24 V rated speed). The detailed spec separately lists max continuous power as 100 W.
