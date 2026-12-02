# Telemetry Row Storage Audit & BMI160 3D Gravity-Vector Decomposition Analysis

**Session Analyzed:** `2026-12-02` (UTP Campus Track Test — Electric Delta-Kart, LilyGO T-SIM7672G V1.1)  
**Data Sources Audited:**
- **32 GB MicroSD Blackbox CSV:** `data/kart_session_0569.csv` (`4,485` rows, `1,301.2 s` / `21.69 min`, `1,087.7 KB`)
- **Supabase Cloud (`kart_telemetry`):** `471` rows (`14:04:00Z`–`15:56:48Z`, `6,768.0 s` / `112.8 min`)
- **Firmware Source:** `main/main.ino`, `main/config.h`, `main/sensors/sd_logger.h`, `main/local_dashboard/telemetry_sync.h`

---

## 1. Row Storage Rate & Disparity Analysis (Local SD CSV vs. Supabase vs. 3D WebSocket)

### Does Supabase Average Rows or Skip Samples?
**Supabase does NOT average sensor rows** (confirmed in `main/local_dashboard/telemetry_sync.h`, `syncToSupabaseIfDue()`).  
It uploads **point-in-time instantaneous snapshots** of `KartTelemetry` at an adaptive cadence protecting the **220 MB 4G LTE SIM plan** and **500 MB Supabase free tier**:
- **Active / Moving (`speedKmh > 1.5` OR `|gz| > 3.5` OR `peakG > 1.15` OR first 3 min):** 1 row every **`4.0 s`** (`0.25 rows/sec`).
- **Idle / Parked:** 1 row every **`30.0 s`** (`0.033 rows/sec`).
- **Only `peak_g` is windowed:** `imu.resetWindowPeak(state)` resets `peak_g` after each successful POST, so `peak_g` holds the window max while all other 39 fields are instantaneous readings.

### Overall Storage Comparison (`2026-12-02`)

| Storage / Stream Layer | Configured Target | Measured Today (`2026-12-02`) | Effective Rate | Storage Overhead |
|---|---|---|---|---|
| **Local Wi-Fi WebSocket (3D Dash)** | `33 ms` (`30 Hz`) | Live RAM stream (`45`-pt rolling chart buffer) | **~30 frames/sec** | `0 B` persisted |
| **32 GB MicroSD CSV (`kart_session_0569.csv`)** | `200 ms` (`5 Hz`) | `4,485` rows in `1,301.2 s` (median `Δt = 202 ms`, mean `290.2 ms` due to HTTPS POST pauses) | **3.447 rows/sec** | `1,087.7 KB` (`248.3 B/row`) |
| **Supabase Cloud (`kart_telemetry`)** | Adaptive `4 s` / `30 s` | `471` rows in `6,768.0 s` (avg `14.37 s/row`) | **0.070 rows/sec** | ~**50× fewer rows** than SD CSV |

### Per-Sensor Effective Value Update Rate Inside `kart_session_0569.csv`

| Sensor / Channel | CSV Column | Firmware Cadence | Distinct Updates (`1,301.2 s`) | Effective Updates / sec |
|---|---|---|---|---|
| **TI INA228 (48V DC Bus)** | `ina_bus_v` | ~20 Hz continuous I2C | `4,275` | **3.285 / s** |
| **Bosch BMI160 (6-DOF IMU)** | `ax, ay, az, gx, gy, gz` | 30 Hz (`33 ms` loop) | `4,057` | **3.118 / s** |
| **18650 Battery ADC (IO4)** | `vbat_mv, vbat_v` | 30 Hz (`33 ms` loop) | `3,969` | **3.050 / s** |
| **ESP-NOW Node 1 (ACS758 Amps)** | `espnow_curr_a` | 4 Hz (`250 ms` TX) | `1,329` | **1.021 / s** |
| **Sensirion SHT31 (-1.5 °C Cal)** | `sht_temp_c, sht_hum_rh` | 2 Hz (`500 ms` non-blocking) | `1,228` | **0.944 / s** |
| **Maxim DS18B20 (1-Wire Ctrl)** | `ds18_ctrl_c` | ~2.5 Hz (`375 ms` 11-bit) | `254` | **0.195 / s** (`0.125 °C` LSB) |
| **ESP-NOW Node 2 (Wheel Speed / $\dot{\theta}$)** | `espnow_vel_kmh, espnow_omega_rads` | 1 Hz (`1000 ms` TX) | `228` | **0.175 / s** (active wheel motion) |
| **SIM7672G Multi-GNSS** | `lat, lon, speed_kmh` | 1 Hz (`1000 ms` AT poll) | `195` | **0.150 / s** (position updates) |
| **DS3231 TCXO RTC Die Temp** | `rtc_temp_c` | 64 s internal TCXO (`0.25 °C`) | `9` | **0.007 / s** |

---

## 2. Scientific BMI160 Gravity-Vector Decomposition (Fixing the Tilted 3D Kart)

### Observed Anomaly When Kart Is Static & Horizontal (`2026-12-02`)
Filtering stationary horizontal rows (`espnow_vel_kmh < 0.5`, `speed_kmh < 0.5`, `|gx|, |gy|, |gz| < 3 °/s`):

| Dataset | Static Rows ($N$) | $\bar{a}_x$ (g) | $\bar{a}_y$ (g) | $\bar{a}_z$ (g) | $\|\vec{g}\|$ (g) | Raw Firmware Roll / Pitch |
|---|---|---|---|---|---|---|
| **SD CSV (`kart_session_0569.csv`)** | `3,761 / 4,485` | `-0.1473` | `-1.0127` | `-0.2877` | `1.0630` | `-95.5°` / `+11.2°` |
| **Supabase (`2026-12-02`)** | `247 / 471` | `-0.1640` | `-1.0171` | `-0.2852` | `1.0690` | `-92.99°` / `+9.62°` |

### Physical Root Cause & 3D Rodrigues Rotation Matrix $R_{\text{mount}}$
The normalized static gravity vector in sensor coordinates is $\hat{u}_{\text{static}} = (-0.1386,\; -0.9526,\; -0.2707)^T$, tilted **$105.70^\circ$ from `+Z`** (**$17.70^\circ$ off `-Y`**) because the BMI160 PCB is mounted vertically in the enclosure. Raw `atan2(ay, az)` therefore reports **`roll ≈ -96°`**, rolling the 3D kart onto its side when parked flat.

Using Rodrigues' rotation formula to map $\hat{u}_{\text{static}} \to \hat{k} = (0, 0, +1)^T$:
$$\vec{v} = \hat{u}_{\text{static}} \times \hat{k} = (u_y, -u_x, 0)^T, \quad s = \|\vec{v}\|, \quad c = u_z, \quad R_{\text{mount}} = I + [v]_\times + [v]_\times^2 \frac{1 - c}{s^2}$$
$$\vec{a}_{\text{veh}} = R_{\text{mount}} \cdot \vec{a}_{\text{sensor}}, \qquad \text{roll}_{\text{veh}} = \operatorname{atan2}(a_{y,\text{veh}}, a_{z,\text{veh}}), \qquad \text{pitch}_{\text{veh}} = \operatorname{atan2}\!\left(-a_{x,\text{veh}}, \sqrt{a_{y,\text{veh}}^2 + a_{z,\text{veh}}^2}\right)$$

**Verified Result:** At static horizontal rest, $\vec{a}_{\text{veh}} = (0.000,\; 0.000,\; +1.063)\,g \implies \mathbf{\text{roll} = 0.0^\circ,\; \text{pitch} = 0.0^\circ}$, rendering the 3D Electric Delta-Kart upright while preserving real dynamic cornering/pitching tilt.

---

## 3. Z-Plane Forward Axis Alignment (GPS Velocity Vector), Gyro Drift & Sensor Delay Audit

### 3.1 Static Gyroscope Bias & Elimination of Yaw Spin
Across the `3,761` static horizontal rows of `data/kart_session_0569.csv`:
- **Static Gyro Bias:** $\bar{g}_x = -0.898\,^\circ/\text{s}$, $\bar{g}_y = -0.299\,^\circ/\text{s}$, **$\bar{g}_z = +0.316\,^\circ/\text{s}$**.
- Integrating raw $g_z$ without zero-velocity lock caused the 3D kart to continuously spin $360^\circ$ every ~19 minutes while parked.
- **Z-Plane Forward Azimuth ($\psi_0$):** Across `114` positive longitudinal acceleration events ($\frac{dv_{\text{GNSS}}}{dt} > 0.8\,\text{km/h/s}$ and $v_{\text{wheel}} > 1.5\,\text{km/h}$), the mean horizontal acceleration vector in the Rodrigues-decomposed Z-plane is $(\bar{a}_{x,\text{veh}}, \bar{a}_{y,\text{veh}}) = (+0.0114\,g,\; +0.0073\,g)$, yielding a Z-plane forward-axis angle of **$\psi_0 = \operatorname{atan2}(0.0073, 0.0114) = +32.83^\circ$**.
- **Dashboard Heading Lock:** `useTelemetryStream.js` now locks the 3D kart's yaw to the true **GPS velocity bearing** ($\operatorname{atan2}(\Delta\lambda \cos\phi, \Delta\phi)$ / `course_deg`) when moving ($v > 0.6\,\text{km/h}$) and freezes heading when stationary.

### 3.2 Cross-Correlation Time-Delay & Physical Validity of Speed, Voltage & Current

| Signal Pair | Lag-0 Pearson $r$ | Peak Cross-Correlation $r$ | Optimal Lag $\tau$ | Engineering Conclusion |
|---|---|---|---|---|
| **Wheel Speed (Node 2) vs. GNSS Speed** | `0.7591` | **`0.8100`** | **`+0.58 s`** (`+2` rows) | **100% Real** — Hall-effect wheel node leads SIM7672G GNSS Kalman filter by `0.58 s`. |
| **48V Bus (`ina_bus_v`) vs. GNSS Speed** | `-0.3527` | **`-0.6147`** | **`+2.90 s`** (`+10` rows) | **100% Real** — 48V traction pack sags `52.38 V → 45.12 V` (`-7.26 V`) under acceleration before speed peaks. |
| **ESP-NOW Current (Node 1 ACS758) vs. 48V Bus** | `-0.1716` | `-0.1758` | `+10.15 s` | **Anomaly Confirmed** — ACS758 drifted `-12.8 A` to `-30.5 A` while parked (`52.14 V`, `0 km/h`) and read `0.00 A` during peak `45.12 V` traction load. Requires hardware Vcc/offset stabilization & `/cal` zero-tare verification. |

