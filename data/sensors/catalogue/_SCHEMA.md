# Sensor catalogue files (`sensor-candidates/1`)

One YAML file per group (`imu.yaml`, `encoders.yaml`, `drivers.yaml`, `foot.yaml`, `reference-robots.yaml`). Every file is a mapping with
`schema: sensor-candidates/1`, `read_date` (the day the pages were read) and `entries`, a list. Each entry:

```yaml
- id: imu.xsens-mti-3            # <group>.<maker>-<part>, lowercase, hyphens
  kind: imu                      # imu | encoder | driver | force-torque | load-cell | load-cell-adc | fsr | reference-robot
  maker: Movella (Xsens)
  part: MTi-3-0I-T
  measures: "3-axis rate, 3-axis acceleration, 3-axis magnetic field; fused roll, pitch, heading"
  interface: [SPI, I2C, UART]    # what it speaks
  max_rate_hz: 1000              # fastest output rate, or null
  mass_g: 0.66                   # or null
  dims_mm: [12.1, 12.1, 2.55]    # bounding box, or null; a ring is [outer diameter, inner diameter, thickness] with shape: ring
  shape: box                     # box | ring | cylinder
  supply: "2.19 to 3.6 V, 44 mW"
  figures:                       # every performance number the sizing reads; add as many as the source gives
    roll_pitch_rms_deg: {value: 0.5, unit: deg, conditions: "RMS, dynamic", source: "<url>", quote: "<the words on the page>", read: fetch-summary}
    gyro_noise_density_dps_rthz: {value: 0.007, unit: "deg/s/sqrt(Hz)", conditions: "", source: "<url>", quote: "...", read: fetch-summary}
  price: {value: 139.0, currency: USD, qty: 1, seller: Digi-Key, source: "<url>", read_date: 2026-12-22, stock: "in stock, 312", read: fetch-summary}
  buyable_singly: true           # true | false | unknown (unknown where only a quote form exists)
  notes: "anything a buyer must know: needs a carrier board, needs calibration, ships only to companies, discontinued"
```

Rules.

- `read`: `fetch-summary` when the number came through a summarising fetch or a search snippet; `direct` only when the raw page or PDF text
  itself was read.
- Never fill a number from memory. A number not found on a page is `null` with a `notes` line saying what was tried. A guess is not a
  number.
- `quote` holds the page's own words that carry the number, short. No quote, no number.
- Prices: the single-unit price in the seller's currency, the seller, the URL and the stock line as shown. "Request a quote" is
  `value: null` and `buyable_singly: unknown`.
- Figure names used by the scripts (use these names where the source gives the quantity; add others freely):
  - IMU: `gyro_noise_density_dps_rthz`, `gyro_bias_instability_dph`, `gyro_bias_repeatability_dps`, `accel_noise_density_ug_rthz`,
    `accel_bias_instability_ug`, `accel_bias_mg`, `roll_pitch_static_deg`, `roll_pitch_dynamic_deg`, `heading_deg`, `latency_ms`.
  - Encoder: `resolution_bits`, `accuracy_deg` (state whether before or after calibration, and the mounting tolerance it assumes),
    `repeatability_deg`, `noise_rms_deg`, `max_speed_rpm`, `latency_us`.
  - Driver: `motor_encoder_bits`, `aux_encoder_ports`, `current_sense_resolution_a`, `torque_accuracy_pct`, `bus`, `bus_bitrate_mbps`,
    `control_rate_hz`, `max_voltage_v`, `peak_phase_current_a`.
  - Force: `capacity_n` (and `capacity_nm`), `accuracy_pct_fs`, `nonlinearity_pct_fs`, `hysteresis_pct_fs`, `repeatability_pct_fs`,
    `resolution_n`, `noise_n`, `overload_pct`, `drift_pct`.
  - Reference robot: `imu_part`, `joint_position_sensing`, `foot_contact_sensing`, `control_rate_hz`, `bus`.
