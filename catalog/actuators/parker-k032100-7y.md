---
schema: actuator-spec/v1
id: parker-k032100-7y
manufacturer: Parker
model: K032100
version: null
variant: 7Y winding
kv_in_name: null
full_name: K032100-7Y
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
  rated_power_w: 259
  rated_torque_nm: 0.12
  rated_current_a: 3.75
  rated_speed_rpm: null
  peak_torque_nm: 0.28
  peak_current_a: 3.75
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
  pole_pairs: 2
  slots: null
  kv_rpm_per_v: null
  kt_nm_per_a: 0.05
  ke_v_per_krpm: 2.77
  km_nm_per_sqrt_w: null
  resistance_ll_mohm: 1800
  inductance_ll_uh: 1300
  rotor_inertia_gcm2: 6.3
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
  mass_g: 120
  outer_diameter_mm: 31.78
  length_mm: 47.6
  hollow_bore_mm: 7.6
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
  stall_torque_continuous_nm: 0.14
  stack_length_mm: 25.4
  max_mechanical_speed_rpm: 12500
  rated_bus_voltage_v: 340
  winding_ambient_thermal_resistance_c_per_w: 3.44
  ambient_at_rating_c: 25
  max_winding_temp_c: 155
  thermal_time_constant_min: 1.4
  viscous_damping_nm_per_krpm: 0.0002
  dynamic_friction_nm: 0.0007
  stall_current_continuous_arms: 3.06
  peak_current_arms: 3.06
  voltage_constant_kb_v_per_rad_s: 0.04
  torque_constant_trap_nm_per_a: 0.03743
  rotor_magnet_poles: 4
suspect_fields:
- ratings[0].peak_current_a
- extra.thermal_time_constant_min
notes:
- "Source: Parker Hannifin, K Series Frameless Kit Motors catalog (https://s3.amazonaws.com/www.motionusa.com/bayside/2025/2025_K_Series_Frameless_Kit_Motors.pdf), p. 6 (selection table), p. 9 (frame size 032 model-specific performance), p. 14 (dimensions). No edition date is printed."
- "Ratings are Parker's at 340 VDC with Parker drives, the motor on a 10 x 10 x 1/4 in aluminium plate at 25 C ambient, winding at most 155 C (p. 9, notes 1 to 3). rated_torque_nm is the rated torque T_r; the continuous stall torque T_cs is in extra."
- "Electrical values are for the 7Y winding (the lowest voltage constant of the three on p. 9) and are measured lead to lead (p. 9, note 8). ke_v_per_krpm holds K_e in Vrms/krpm; K_b in V/(rad/s) is in extra. kt_nm_per_a holds K_t(sine) in Nm/Arms; K_t(trap), converted from oz-in/A at 0.00706155 N m per oz-in, is in extra."
- "length_mm is derived, not printed: the stack's maximum (25.4 + 1.3 mm tolerance, p. 14) plus the end-turn length E max 6.4 mm and the commutation length F 14.5 mm (p. 14, K032)."
- "Peak torque: p. 9 gives 0.28 N m and the selection table on p. 6 gives 0.45 N m; the model-specific page is kept (_SCHEMA.md, data precedence)."
- "rated_speed_rpm and no_load_speed_rpm are not printed for 340 VDC; the maximum mechanical speed is 12,500 rpm (p. 9). rated_current_a and peak_current_a are I_cs(trap) and I_ck(trap) in A DC."
- "outer_diameter_mm is A max 31.78 mm (A 31.72 to 31.78, p. 14); hollow_bore_mm is the rotor I.D. H min 7.60 mm (p. 14)."
- "p. 9 prints the 7Y peak current equal to its continuous current for this stack, while the peak torque is twice the continuous: the peak current looks wrong and is kept as printed."
- "p. 9 prints a thermal time constant of 1.4 min for K032100, against 9.74 min for K032050 and K032200 of the same frame: kept as printed, suspect."
---

**FRAMELESS INRUNNER torque motor (Parker K032100, 7Y winding).** At 340 VDC: rated 0.12 N m, continuous stall 0.14 N m, peak 0.28 N m, 12,500 rpm maximum mechanical speed. 31.78 mm O.D., 47.6 mm long (stack 25.4 mm), 120 g. Added for the yaw concept brief, Group B (Joe, 2026-12-02).
