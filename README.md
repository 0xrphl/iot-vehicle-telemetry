<p align="center">
  <img src="images/logo_utp.png" alt="UTP" height="64" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="images/logo_crt.png" alt="Colombia Racing Team CRT" height="68" />
</p>

# 🏎️ SOTA IoT Electric Delta-Kart Telemetry & 3D React Three Fiber Dashboard

🌐 [Español](README.es.md) · 🚀 [**Live 3D Dashboard**](https://0xraphael.com/college/iot-vehicle-telemetry/) · 💻 [**GitHub Repository**](https://github.com/0xrphl/iot-vehicle-telemetry)

High-frequency single-vehicle IoT telemetry system, parametric 30mm profile tube skeleton 3D model, dark-mode Leaflet GPS mapping (Zoom 13–22) with progressive track replay (`1x`–`1000x`), upright Rodrigues gravity-decomposed 3D Kart overlay, 2 remote ESP-NOW ESP32 DevKit wireless nodes, Power BI `.pbip` analytics, and adaptive 4G LTE / Wi-Fi Supabase cloud synchronization for the **LilyGO T-SIM7672G V1.1 (ESP32-S3-WROOM-1 MCN16R8)** developed by **Universidad Tecnológica de Pereira (UTP) × Colombia Racing Team (CRT)**.

[![Version](https://img.shields.io/badge/version-3.0.0-blue.svg)]()
[![Location](https://img.shields.io/badge/location-UTP%20Pereira%2C%20Colombia-orange.svg)]()
[![Live Demo](https://img.shields.io/badge/▶_Live_Demo-0xraphael.com%2Fcollege%2Fiot--vehicle--telemetry-00c853.svg)](https://0xraphael.com/college/iot-vehicle-telemetry/)
[![GitHub](https://img.shields.io/badge/GitHub-0xrphl%2Fiot--vehicle--telemetry-181717.svg?logo=github)](https://github.com/0xrphl/iot-vehicle-telemetry)

---

## 📊 Live 3D React Three Fiber Dashboard Showcase

| 1. 3D Chassis Studio + UTP GPS Map + 3D Rotating Logos | 2. Day Replay (`1x–1000x`) & Multi-Channel Charts | 3. Full-Screen GPS Track (Zoom 13–22) + 3D Kart |
| :---: | :---: | :---: |
| ![3D Studio + Map](images/3d%20three%20js%20and%20leaflet%20dashboard%20demo%20screenshot.png) | ![Day Replay Charts](images/3d%20three%20js%20and%20leaflet%20dashboard%20demo%20screenshot%202d%20tilt%20screenshot.png) | ![Full GPS Track](images/dashboard_view3_gps_track.jpg) |

- **Live Web App**: [https://0xraphael.com/college/iot-vehicle-telemetry/](https://0xraphael.com/college/iot-vehicle-telemetry/)
- **Source Code**: [https://github.com/0xrphl/iot-vehicle-telemetry](https://github.com/0xrphl/iot-vehicle-telemetry)
- **Editable Power BI Project (`.pbip`)**: [`power_bi_dashboard/Kart_Telemetry_Dashboard.pbip`](power_bi_dashboard/README.md) (4 dark-themed white-font pages with UTP × CRT logos & 17 DAX measures)
- **Scientific Reports**:
  - [`docs/DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx`](docs/DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx) — Full Spanish Capstone Technical Document (BOM, CAD/3D Print, Calibrations, Bibliography)
  - [`docs/REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html`](docs/REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html) — Full Spanish Calibration & Forensic Telemetry Audit HTML Report
  - [`docs/TELEMETRY_STORAGE_AND_IMU_GRAVITY_ANALYSIS.md`](docs/TELEMETRY_STORAGE_AND_IMU_GRAVITY_ANALYSIS.md) — Row Storage Rate Audit & BMI160 3D Rodrigues Gravity Decomposition

---

## 1. Single-Vehicle Hardware, ESP-NOW 2-Node & Calibration Architecture

- **Master Gateway**: LilyGO T-SIM7672G V1.1 (`ESP32-S3-WROOM-1 MCN16R8`, Dual-Core 240MHz, `16MB Flash`, `8MB OPI PSRAM`, STA MAC **`28:84:85:38:CB:C4`**, Wi-Fi Ch `1`).
- **2 Standalone Remote ESP-NOW ESP32 DevKit V1 Nodes** (isolated sketches in [`main/espnow_remote_nodes/`](main/espnow_remote_nodes/README.md) — NOT flashed into `main/main.ino`):
  - **Node 1 (Current / Amps)**: DOIT ESP32 DevKit V1 + **ACS758** (`OU1 -> GPIO 34`, `IP+/IP-` in series with 48V traction load, 4 Hz).
  - **Node 2 (Wheel Speed & Angular Velocity $\dot{\theta}$)**: DOIT ESP32 DevKit V1 (pre-bound TX MAC **`B8:BB:11:58:B6:48`**) + Hall magnetic pickup (`DO -> GPIO 27`, $D = 0.80\,\text{m}$, 1 Hz; LilyGO derives $\dot{\theta}$ `rad/s` & $\theta$ `°`, $r = 0.810$ vs. GNSS).
- **Calibrated Wired Buses on LilyGO**:
  - **Bus 0 (`Wire`, IO1/IO2)**: **Bosch BMI160** 6-DOF IMU @ 30 Hz + 3D Rodrigues gravity-vector decomposition ($R_{\text{mount}}$ for vertical enclosure) + GPS-vector heading lock.
  - **Bus 1 (`Wire1`, IO42/IO41)**: **DS3231SN TCXO RTC** (`0x68`) + **AT24C32 EEPROM** (`0x57`).
  - **Bus 2 (Open-Drain I2C, IO40/IO39)**: **Red 4-Pin Sensirion SHT31-DIS** (`0x44`) with bench-calibrated **`-1.5000 °C`** default offset (`SHT31_DEFAULT_TEMP_OFFSET_C`), Magnus-Tetens Dew Point & VPD.
  - **Bus 3 (Open-Drain I2C, IO6/IO7)**: **TI INA228 (20-bit 85V) / INA226** 48V traction bus (`V_corr = 0.9956008335 · V_ina + 0.4829914332 V`, RMSE `4.28 mV`).
  - **Bus 4 (1-Wire, IO15 + 4.7 kΩ)**: Waterproof M12 **DS18B20** controller & motor thermal probes (11-bit, CRC-8).
  - **32 GB MicroSD Blackbox & Supabase**: Guaranteed 40-column CSV headers (`main/sensors/sd_logger.h`, ~3.45 Hz on SD) + adaptive 4 s active / 30 s idle Supabase sync (`lat = 0.0` until valid GNSS fix).

### 3D-Printed Mechanical Enclosures & Mounts (PETG 100% Infill — SolidWorks 2025 + ElegooSlicer)
- **Axial 38.4 mm Chassis Tube Clamp & Enclosure (`sujecion_axial_d38_4`)**: Iterated from `V1 → V2 → V3 → V4 → V4.5 (tapas)` in SolidWorks 2025 (`0.2 mm` layer height, `100%` infill PETG, M5 base fasteners, 4-tray enclosure lids).
- **Auxiliary 3D-Printed Sub-Assemblies**: Hall-effect magnetic wheel speed sensor bracket (`Magnetico` / `Sujeción sensor de velocidad`) and quick-lock 462D power distribution panel housing (`panel de distribución`).

---

## 2. Full Hardware Wiring Schematic & Build Gallery

![Full Circuit Layout](hardware_schematics/circuit_layout_full.png)

| Hardware Build Photo 1 | Hardware Build Photo 2 | Hardware Build Photo 3 |
| :---: | :---: | :---: |
| ![Build 1](hardware_schematics/IMG_20261104_113059.jpg) | ![Build 2](hardware_schematics/IMG_20261104_113117.jpg) | ![Build 3](hardware_schematics/IMG_20261104_113129.jpg) |

| Wire Color | LilyGO Pin (Header & Position) | Target Module Pin | Function |
| :--- | :--- | :--- | :--- |
| **RED** | **`3V3`** (Right Header, Pin 3) | BMI160 **`VIN`** & **`CS`**, DS3231 **`VCC`** | 3.3V Regulated Power Rail |
| **BLACK** | **`GND`** (Right Header, Pin 4) | BMI160 **`GND`** & **`SAO`**, DS3231 **`GND`** | Common Ground |
| **GREEN** | **`1`** (`GPIO 1`, Right Header Pin 5) | BMI160 **`SDA`** (`Wire` Bus 0) | I2C Data (400 kHz) |
| **YELLOW** | **`2`** (`GPIO 2`, Right Header Pin 6) | BMI160 **`SCL`** (`Wire` Bus 0) | I2C Clock (400 kHz) |
| **CYAN** | **`42`** (`GPIO 42`, Right Header Pin 7) | DS3231 **`SDA`** (`Wire1` Bus 1) | RTC & EEPROM Data (100 kHz) |
| **ORANGE** | **`41`** (`GPIO 41`, Right Header Pin 8) | DS3231 **`SCL`** (`Wire1` Bus 1) | RTC & EEPROM Clock (100 kHz) |
| **PINK / VIOLET** | **`40`** (`GPIO 40`, Right Header Pin 9) | Red 4-Pin SHT31 **`SDA`** (`Bus2` Open-Drain) | Calibrated Temp (°C), %RH & Dew Point (`0x44`) |
| **LIME** | **`39`** (`GPIO 39`, Right Header Pin 10) | Red 4-Pin SHT31 **`SCL`** (`Bus2` Open-Drain) | Dedicated 100 kHz Clock + Dual CRC-8 |
| **SKY / TEAL** | **`6 & 7`** (`GPIO 6 / 7`, Left Hdr Pins 6 & 7) | TI INA226 / INA228 **`SDA(6)`** & **`SCL(7)`** | 48V DC Traction Battery `V`, `A`, `W` & `Wh` (`0x40`) |
| **AMBER** | **`15`** (`GPIO 15`, Left Hdr Pin 8 — or free `16,8`) | DS18B20 **`DATA`** (+ **`4.7 kΩ`** pull-up to `3V3`) | 1-Wire Controller `T_ctrl` & Motor `T_motor` (°C) |
| *Internal* | **`4`** (`GPIO 4`, Left Header Pin 4) | 18650 Battery Voltage Divider | `vbat_mv = analogReadMilliVolts(4) * 2` |
| *Internal* | **`5`** (`GPIO 5`, Left Header Pin 5) | Solar Bus Voltage Divider | `solar_mv = analogReadMilliVolts(5) * 2` |
| *Internal* | **`13, 14, 21, 47`** | 32 GB MicroSD SPI Slot | `CS=13, MOSI=14, SCK=21, MISO=47` |
| *Internal* | **`10, 11, 18, 9, 17(HIGH)`** | SIM7670G/7672G 4G LTE & Active GNSS | `TX=11, RX=10, PWR=18, DTR=9, RST=17(H), LNA=4` |

### Sensors, 3D-Printed PETG Axial Clamp (38.4mm Tube) & Electric Chassis Gallery

| Confirmed Parts & Stock | Red 4-Pin SHT31 (`IO40/39`) | Waterproof M12 DS18B20 (`IO15`) |
| :---: | :---: | :---: |
| ![Parts Stock](images/parts_stock_infographic.jpg) | ![SHT31](images/sht31_sensor_module.png) | ![DS18B20](images/ds18b20_waterproof_probe.png) |

| DS3231 + AT24C32 RTC (`IO42/41`) | SolidWorks 38.4mm Tube Clamp CAD | ElegooSlicer 100%-Infill PETG |
| :---: | :---: | :---: |
| ![DS3231](images/ds3231_rtc_clock_closeup.png) | ![SolidWorks Clamp](images/petg_tube_clamp_solidworks.png) | ![ElegooSlicer](images/petg_tube_clamp_slicer.png) |

| 3D-Printed PETG Enclosure Build | 3D CAD Chassis Tube Geometry | Electric Kart Tubular Chassis (UTP) |
| :---: | :---: | :---: |
| ![PETG Printed](images/petg_enclosure_printed.jpg) | ![Chassis CAD](images/kart_chassis_cad_geometry.png) | ![Chassis Workshop](images/kart_chassis_workshop.jpg) |

---

## 3. Single-Vehicle Bill of Materials (BOM — $69.50 USD)

| # | Component | Key Specs & Interface | Price (USD) |
| :-: | :--- | :--- | :---: |
| **1** | **LilyGO T-SIM7672G V1.1** | ESP32-S3 (16MB/8MB) + SIM7672G 4G LTE Cat-1 + Multi-GNSS + 18650 Holder + MicroSD Slot | [**$45.00**](https://aliexpress.com/item/1005007058444056.html) |
| **2** | **Bosch BMI160 6-DOF IMU** | 3-axis Gyro + 3-axis Accel + Die Temp (°C) on `Wire0` (`IO1/IO2` @ 400kHz) | [**$2.50**](https://www.aliexpress.us/item/3256809462979321.html) |
| **3** | **DS3231SN TCXO RTC + AT24C32** | ±2ppm TCXO Clock (`0x68`) + 32Kbit EEPROM (`0x57`) + CR2032 on `Wire1` (`IO42/IO41`) | **$2.20** |
| **4** | **18650 Li-Ion Cell (3400mAh)** | 3.7V / 4.2V cell in onboard holder (`GPIO 4` ADC raw `mV`/`V`, no %) | **$3.50** |
| **5** | **Solar Panel (5V–6V 150mA)** | Auxiliary solar charging connected to `GPIO 5` ADC divider | [**$5.49**](https://es.aliexpress.com/item/1005005825496564.html) |
| **6** | **32 GB MicroSDHC Card** | Class 10 SPI blackbox storage (`/logs/kart_session_XXXX.csv` @ 5Hz) | **$5.80** |
| **7** | **Movistar 4G SIM + Harness** | 220 MB IoT plan (`internet.movistar.com.co`) + Silicone Dupont harness | **$5.01** |
| **8** | **Sensirion SHT31-DIS (Red 4-Pin)** | ±0.2°C / ±2%RH I2C (`0x44`) on `IO40/IO39` + CRC-8 + Dew Point | **$2.80** |
| **9** | **DS18B20 M12 Waterproof Probe + 4.7kΩ** | Stainless 1-Wire probe (`IO15` + `4.7kΩ` to `3V3`, 11-bit CRC-8) | **$2.40** |
| | **TOTAL (Single-Vehicle Node)** | **Complete Production Telemetry & Multi-Sensor Instrumentation Build** | **$74.70 USD** |


---

## 3. Quick Start: Flashing the Master Firmware (`main/main.ino`)

### Unified Repository & Modular Firmware Folder Schema

All ESP32-S3 firmware lives cleanly inside **`main/`**, organized into **4 modular engineering pillars** (`sensors/`, `calibration/`, `boot_test/`, and `local_dashboard/`) — mirrored 100% identically between this standalone telemetry repository and the embedded portfolio firmware (`public/college/iot-vehicle-telemetry/firmware/`):

```text
iot-vehicle-telemetry/
├── .env / .env.example                  # Vite Three.js R3F Dashboard + Python Bridge + Supabase env vars
├── docs/                                # Sourcing BOM, Supabase guide, intervals & local tutorial
├── hardware_schematics/                 # Quad-I2C schematic (SVG/PNG) + 8 official PDF datasheets
├── images/                              # Hardware build, SolidWorks PETG 38.4mm clamp, SHT31, DS18B20 & UTP chassis gallery
├── supabase/                            # schema.sql + SUPABASE_PENDING_COLUMNS_MIGRATION.sql
├── r3f_dashboard/                       # Three.js / React Three Fiber + Dark Leaflet Web Dashboard (reads ../.env)
├── dashboard_server/                    # Local USB-Serial -> WebSocket Python bridge (reads ../.env)
│
└── main/                                # MASTER ARDUINO ESP32-S3 FIRMWARE
    ├── main.ino                         # Single entry point: open in Arduino IDE & click Upload!
    ├── config.h                         # Hardware pinout matrix, KartTelemetry struct & safe fallback defaults
    ├── secrets.h / secrets.example.h    # [GITIGNORED] Local Wi-Fi, Hotspot, SIM APN & Supabase keys
    │
    ├── sensors/                         # 1. ALL HARDWARE SENSOR, MODEM, POWER & SD DRIVERS
    │   ├── imu_bmi160.h                 # Bosch BMI160 6-DOF Gyro/Accel (Wire0: IO1/IO2 @ 400kHz, 30 Hz)
    │   ├── rtc_ds3231.h                 # Maxim DS3231 TCXO RTC + AT24C32 EEPROM (Wire1: IO42/IO41)
    │   ├── env_sht31.h                  # Red 4-Pin Sensirion SHT31-DIS (Bus2 Open-Drain: IO40/IO39, 2 Hz)
    │   ├── power_ina22x.h               # TI INA226/INA228 48V DC Battery Monitor (Bus3: IO6/IO7, 20 Hz)
    │   ├── temp_ds18b20.h               # Waterproof DS18B20 1-Wire Probe(s) (IO15 + 4.7kΩ pull-up, 1 Hz)
    │   ├── gps_sim7672.h                # SIM7670G/7672G 4G LTE + Active 28dBi Multi-GNSS (1 Hz)
    │   ├── power_18650.h                # Onboard 18650 Battery & Solar ADC (IO4/IO5, raw V & mV)
    │   └── sd_logger.h                  # 32GB MicroSD 5Hz Blackbox & Calibration CSV Logger
    │
    ├── calibration/                     # 2. MULTI-SENSOR CALIBRATION CURVES & NVS/SD PERSISTENCE
    │   ├── calibration_manager.h        # Master 6-sensor NVS + SD `/calibration/*.csv` orchestrator
    │   ├── ina22x_48v_cal/              # 48V Shunt Ohms, VBUS divider, Zero-A Tare & Multimeter trim
    │   ├── sht31_env_cal/               # 1-pt/2-pt Temp/%RH OLS, Magnus Dew Point & Heater BIST
    │   ├── ds18b20_probe_cal/           # Controller/Motor 1-Wire trim & ROM role swap
    │   ├── imu_bmi160_cal/              # 150-sample stationary Gyro Zero-Bias, 1g Level & 3D Tare
    │   ├── rtc_ds3231_cal/              # Atomic NTP UTC sync, PPM drift & Reg 0x10 Crystal Aging trim
    │   └── gps_gnss_cal/                # UTP Geodetic Benchmark & CEP50/CEP95 scatter analyzer
    │
    ├── boot_test/                       # 3. PARAMETRIC BOOT SELF-TEST (BIST) & BENCH DIAGNOSTICS
    │   ├── self_test.h                  # 10-Subsystem Boot & Live BIST Engine (`kart_sessions.test`)
    │   └── bench_sketches/              # Optional standalone single-sensor `.ino` bench tools
    │       ├── ina22x_48v_cal_test/ina22x_48v_cal_test.ino
    │       ├── sht31_gps_cal_test/sht31_gps_cal_test.ino
    │       └── rtc_troubleshoot/rtc_troubleshoot.ino
    │
    └── local_dashboard/                 # 4. LOCAL ESP32 REAL-TIME WEB UI, CAL PORTAL & CLOUD SYNC
        ├── embedded_dashboard.h         # Zero-CDN 30Hz 3D Cube + Live Temp/RH Chart (`http://192.168.4.1/`)
        ├── calibration_portal.h         # Interactive 6-Sensor Web Calibration Lab (`http://192.168.4.1/cal`)
        ├── MinWebSockets.h              # Lightweight RFC-6455 WebSocket Server (Port 81)
        └── telemetry_sync.h             # Dual Wi-Fi + `Kart-Cal-Lab` AP_STA + Supabase Cloud Dispatcher
```

### Flashing Steps:
1. Open **Arduino IDE**.
2. Verify `main/secrets.h` is present (or copy `main/secrets.example.h` $\rightarrow$ `main/secrets.h` with your Wi-Fi & Supabase credentials).
3. Open [`main/main.ino`](./main/main.ino).
3. Board Configuration (`Tools` menu):
   - **Board**: `ESP32S3 Dev Module`
   - **USB CDC On Boot**: `Enabled`
   - **Flash Size**: `16MB (128Mb)`
   - **Flash Mode**: `QIO 80MHz`
   - **PSRAM**: `OPI PSRAM`
   - **Upload Speed**: `921600`
4. In `main/config.h`, set your Supabase URL & Key (see [`SUPABASE_SETUP.md`](./docs/SUPABASE_SETUP.md)).
5. Click **Upload**.

---

## 4. Running the SOTA React Three Fiber + Leaflet Dashboard (Standalone)

1. **Run directly from the repository root (`npm install` + `npm run dev`):**
   ```bash
   npm install
   npm run dev
   ```
   *(Optional: If your ESP32-S3 is plugged in via USB serial and you also want the local COM-to-WebSocket bridge on `ws://localhost:8081`, double-click [`dashboard_server/run_dashboard.bat`](./dashboard_server/run_dashboard.bat) or run `python dashboard_server/bridge.py`.)*

2. Open your browser at:
   - **React Three Fiber Dashboard (All 6 SOTA Views)**: `http://localhost:5173`
   - **Network Access**: `http://<YOUR_LAN_IP>:5173` (from phone/tablet on Wi-Fi).
   - **Optional Legacy Vanilla Fallback (`dashboard_server/server.py`)**: `http://localhost:8080`

### `r3f_dashboard/` vs. `dashboard_server/`:
- **`r3f_dashboard/` (Primary Standalone Web App)**: Full 6-view React 18 + Vite + React Three Fiber + Leaflet application (3D Studio + Map, Day Replay & Charts, Full GPS Track + PiP, Isometric Architecture, Parts & BOM, Quad-I2C Schematic + 8 Datasheets + `.ino` Firmware Explorer). Runs 100% standalone via `npm install && npm run dev` with Demo Simulation, Supabase 4G Cloud polling, CSV Replay, and direct ESP32 Wi-Fi WebSocket (`:81`).
- **`dashboard_server/` (Optional USB-Serial Bridge + Legacy Fallback)**: Python `bridge.py` reads raw 115200-baud telemetry from a USB-connected LilyGO ESP32-S3 COM port and broadcasts it to `ws://localhost:8081` (plus `server.py` / `index.html` single-page vanilla JS fallback on `:8080`).

### Dashboard Highlights:
- **3D Kart Assembly**: Parametric **30 mm profile tube skeleton** (2 steerable front wheels, 1 rear drive wheel) divided into modular files (`TubeSegment`, `MainLadderFrame`, `FrontSuspensionArms`, `RearSwingarmSubframe`, `RollCageAndCockpit`, `KartWheels`).
- **Dark Leaflet Map**: Displays GPS path breadcrumbs with a **3D Three.js Kart overlaid directly on top of the GPS coordinate**, pitching, rolling, and yawing in real time.
- **Power & Thermals**: 18650 Battery voltage in `V` and `mV` (no %), BMI160 Gyro Temp (°C), and DS3231 RTC Temp (°C).
- **Test Track Drive Button**: Generates dynamic track laps to test the full 3D kart and GPS map integration even when indoors!
