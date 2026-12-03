---
schema: actuator-spec/v1
id: parker-k044050-7y
manufacturer: Parker
model: K044050
version: null
variant: 7Y winding
kv_in_name: null
full_name: K044050-7Y
series: K
series_name: K Series Frameless Kit Motors
category: frameless_inrunner
frameless: true
product_url: https://ph.parker.com/us/en/frameless-servo-motors-series
applications: null
last_updated: '2026-12-02'
integration:
  housed: false
  driver: false
  gearbox: false
  encoder_count: 0
nominal_voltage_v: 340
ratings:
- voltage_v: 340
  rated_power_w: 300
  rated_torque_nm: 0.18
  rated_current_a: 5.67
  rated_speed_rpm: null
  peak_torque_nm: 0.42
  peak_current_a: 17.92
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
  pole_pairs: 3
  slots: null
  kv_rpm_per_v: null
  kt_nm_per_a: 0.04
  ke_v_per_krpm: 2.75
  km_nm_per_sqrt_w: null
  resistance_ll_mohm: 1100
  inductance_ll_uh: 800
  rotor_inertia_gcm2: 14.12
  mechanical_time_constant_ms: null
  electrical_time_constant_ms: null
  cogging_torque_mnm: null
  insulation_class: H
  insulation_withstand: null
  insulation_resistance: null
feedback:
  inner_encoder: null
  outer_encoder: null
  hall_sensors: true
  temperature_sensor:
    present: false
    part: null
interfaces:
  communication: null
  can_connector: null
  uart_connector: null
  power_connector: null
physical:
  mass_g: 100
  outer_diameter_mm: 44.48
  length_mm: 38.4
  hollow_bore_mm: 13.95
  rotor_mass_g: null
  stator_mass_g: null
  max_torque_density_nm_per_kg: null
environment:
  operating_temp_min_c: null
  operating_temp_max_c: null
  noise_db_at_65cm: null
price_usd:
  value: null
  source_needed: true
  note: Parker publishes no price for its frameless kit motors (Bayside quotes them). No public price was found for this winding on 2026-12-03; a distributor lists the K032100 only under other winding numbers, which are not this unit
extra:
  stall_torque_continuous_nm: 0.21
  stack_length_mm: 12.7
  max_mechanical_speed_rpm: 10000
  rated_bus_voltage_v: 340
  winding_ambient_thermal_resistance_c_per_w: 2.36
  ambient_at_rating_c: 25
  max_winding_temp_c: 155
  thermal_time_constant_min: 11.0
  viscous_damping_nm_per_krpm: 0.0004
  dynamic_friction_nm: 0.001
  stall_current_continuous_arms: 4.63
  peak_current_arms: 14.63
  voltage_constant_kb_v_per_rad_s: 0.04
  torque_constant_trap_nm_per_a: 0.03714
  rotor_magnet_poles: 6
suspect_fields: []
notes:
- "Source: Parker Hannifin, K Series Frameless Kit Motors catalog (https://s3.amazonaws.com/www.motionusa.com/bayside/2025/2025_K_Series_Frameless_Kit_Motors.pdf), p. 6 (selection table), p. 10 (frame size 044 model-specific performance), p. 14 (dimensions). No edition date is printed."
- "Ratings are Parker's at 340 VDC with Parker drives, the motor on a 10 x 10 x 1/4 in aluminium plate at 25 C ambient, winding at most 155 C (p. 10, notes 1 to 3). rated_torque_nm is the rated torque T_r; the continuous stall torque T_cs is in extra. p. 10's footnote: the K044 is rated housed in an aluminium cylinder with 0.250 in walls on a 6 x 6 x 0.5 in plate."
- "Electrical values are for the 7Y winding (the lowest voltage constant of the three on p. 10) and are measured lead to lead (p. 10, note 8). ke_v_per_krpm holds K_e in Vrms/krpm; K_b in V/(rad/s) is in extra. kt_nm_per_a holds K_t(sine) in Nm/Arms; K_t(trap), converted from 5.26 oz-in/A at 0.00706155 N m per oz-in, is in extra. inductance_ll_uh is p. 10's last row (symbol L, mH), which the page labels 'Motor Weight'."
- "length_mm is derived, not printed: the stack's maximum (12.7 + 1.3 mm tolerance, p. 14) plus the end-turn length E max 7.9 mm and the commutation length F 16.5 mm (p. 14, K044)."
- "Peak torque: p. 10 gives 0.42 N m and the selection table on p. 6 gives 0.66 N m; the model-specific page is kept (_SCHEMA.md, data precedence)."
- "rated_speed_rpm and no_load_speed_rpm are not printed for 340 VDC; the maximum mechanical speed is 10,000 rpm (p. 10; higher with a sleeved rotor, not entered). rated_current_a and peak_current_a are I_cs(trap) and I_ck(trap) in A DC."
- "outer_diameter_mm is A max 44.48 mm (A 44.40 to 44.48, p. 14); hollow_bore_mm is the rotor I.D. H min 13.95 mm (p. 14). rotor_inertia_gcm2 is p. 10's 1.412E-6 kg m^2."
---

**FRAMELESS INRUNNER torque motor (Parker K044050, 7Y winding).** At 340 VDC: rated 0.18 N m, continuous stall 0.21 N m, peak 0.42 N m, 10,000 rpm maximum mechanical speed. 44.48 mm O.D., 38.4 mm long (stack 12.7 mm), 100 g. Added for the arm speed source brief, Group B, S-D45 (memo 82 decision 2; Joe, 2026-12-02).
