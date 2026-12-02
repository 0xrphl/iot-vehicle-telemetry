<p align="center">
  <img src="images/logo_utp.png" alt="UTP" height="64" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="images/logo_crt.png" alt="Colombia Racing Team CRT" height="68" />
</p>

# 🏎️ Telemetría IoT SOTA para Delta-Kart Eléctrico y Dashboard 3D React Three Fiber

🌐 [English](README.md) · 🚀 [**Dashboard 3D en Vivo**](https://0xraphael.com/college/iot-vehicle-telemetry/) · 💻 [**Repositorio GitHub**](https://github.com/0xrphl/iot-vehicle-telemetry)

Sistema integral de telemetría IoT para vehículo eléctrico (Delta-Kart), modelo 3D paramétrico en React Three Fiber, mapa GPS oscuro Leaflet (Zoom 13–22) con reproducción progresiva (`1x`–`1000x`), descomposición 3D de gravedad de Rodrigues para el IMU BMI160, 2 nodos inalámbricos ESP-NOW en ESP32 DevKit V1, dashboard editable en Power BI (`.pbip`) y sincronización adaptativa 4G LTE / Wi-Fi hacia Supabase para la placa **LilyGO T-SIM7672G V1.1** — **Universidad Tecnológica de Pereira (UTP) × Colombia Racing Team (CRT)**.

[![Versión](https://img.shields.io/badge/versión-3.0.0-blue.svg)]()
[![Ubicación](https://img.shields.io/badge/ubicación-UTP%20Pereira%2C%20Colombia-orange.svg)]()
[![Demo en Vivo](https://img.shields.io/badge/▶_Demo_en_Vivo-0xraphael.com%2Fcollege%2Fiot--vehicle--telemetry-00c853.svg)](https://0xraphael.com/college/iot-vehicle-telemetry/)
[![GitHub](https://img.shields.io/badge/GitHub-0xrphl%2Fiot--vehicle--telemetry-181717.svg?logo=github)](https://github.com/0xrphl/iot-vehicle-telemetry)

---

## 📊 Galería del Dashboard 3D React Three Fiber en Producción

| 1. Estudio 3D + Mapa UTP + Logos 3D Rotatorios | 2. Replay (`1x–1000x`) y Gráficas Multicanal | 3. Pista GPS Completa (Zoom 13–22) + Kart 3D |
| :---: | :---: | :---: |
| ![Estudio 3D + Mapa](images/3d%20three%20js%20and%20leaflet%20dashboard%20demo%20screenshot.png) | ![Replay y Gráficas](images/3d%20three%20js%20and%20leaflet%20dashboard%20demo%20screenshot%202d%20tilt%20screenshot.png) | ![Pista GPS Completa](images/dashboard_view3_gps_track.jpg) |

- **Aplicación Web en Vivo**: [https://0xraphael.com/college/iot-vehicle-telemetry/](https://0xraphael.com/college/iot-vehicle-telemetry/)
- **Código Fuente GitHub**: [https://github.com/0xrphl/iot-vehicle-telemetry](https://github.com/0xrphl/iot-vehicle-telemetry)
- **Dashboard Power BI Editable (`.pbip`)**: [`power_bi_dashboard/Kart_Telemetry_Dashboard.pbip`](power_bi_dashboard/README.md) (4 páginas oscuras con fuentes blancas, logos UTP × CRT y 17 medidas DAX)
- **Documentación Científica y Reportes**:
  - [`docs/DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx`](docs/DOCUMENTO_TECNICO_TELEMETRIA_IOT_DELTA_KART_UTP_CRT.docx) — Documento Técnico Completo en Word (`.docx`) con bibliografía, costos, impresión 3D y calibraciones
  - [`docs/REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html`](docs/REPORTE_CALIBRACION_Y_AUDITORIA_TELEMETRIA.html) — Reporte HTML Interactivo de Calibración y Auditoría de Telemetría
  - [`docs/TELEMETRY_STORAGE_AND_IMU_GRAVITY_ANALYSIS.md`](docs/TELEMETRY_STORAGE_AND_IMU_GRAVITY_ANALYSIS.md) — Análisis de Tasas de Almacenamiento y Descomposición 3D de Gravedad BMI160

---

## 1. Arquitectura de Hardware, Red ESP-NOW (2 Nodos) y Calibraciones

- **Gateway Maestro**: LilyGO T-SIM7672G V1.1 (`ESP32-S3-WROOM-1 MCN16R8`, MAC STA **`28:84:85:38:CB:C4`**, Canal Wi-Fi `1`).
- **2 Nodos Remotos ESP-NOW en ESP32 DevKit V1** (sketches aislados en [`main/espnow_remote_nodes/`](main/espnow_remote_nodes/README.md) — NO se flashean en `main/main.ino`):
  - **Nodo 1 (Corriente / Amperaje)**: ESP32 DevKit V1 + **ACS758** (`OU1 -> GPIO 34`, `IP+/IP-` en serie con carga 48V, 4 Hz).
  - **Nodo 2 (Velocidad Lineal y Angular $\dot{\theta}$)**: ESP32 DevKit V1 (MAC pre-vinculada **`B8:BB:11:58:B6:48`**) + Sensor Hall magnético (`DO -> GPIO 27`, $D = 0.80\,\text{m}$, 1 Hz; correlación $r = 0.810$ frente a GNSS).
- **Buses Cableados Calibrados**:
  - **Bus 0 (`Wire`, IO1/IO2)**: **Bosch BMI160** 6-DOF a 30 Hz + matriz de rotación 3D de Rodrigues ($R_{\text{mount}}$) + bloqueo de rumbo (`yaw`) por vector velocidad GPS.
  - **Bus 1 (`Wire1`, IO42/IO41)**: **DS3231SN TCXO RTC** (`0x68`) + **AT24C32 EEPROM** (`0x57`).
  - **Bus 2 (I2C Open-Drain, IO40/IO39)**: **Sensirion SHT31-DIS Rojo 4 Pines** (`0x44`) con offset calibrado en banco de **`-1.5000 °C`** (`SHT31_DEFAULT_TEMP_OFFSET_C`), punto de rocío Magnus-Tetens y VPD.
  - **Bus 3 (I2C Open-Drain, IO6/IO7)**: **TI INA228 (20 bits 85V) / INA226** 48V DC (`V_corr = 0.9956008335 · V_ina + 0.4829914332 V`, RMSE `4.28 mV`).
  - **Bus 4 (1-Wire, IO15 + 4.7 kΩ)**: Sondas impermeables M12 **DS18B20** para controlador y motor (11 bits, CRC-8).
  - **Caja Negra MicroSD 32 GB y Supabase**: Encabezados CSV de 40 columnas garantizados (`main/sensors/sd_logger.h`, ~3.45 Hz) + sincronización adaptativa 4 s activo / 30 s reposo (`lat = 0.0` hasta fijación GNSS real).

### Diseño Mecánico e Impresión 3D en PETG (100% Infill — SolidWorks 2025 + ElegooSlicer)
- **Abrazadera Axial para Tubo 38.4 mm y Caja Estanca (`sujecion_axial_d38_4`)**: Evolución iterativa `V1 → V2 → V3 → V4 → V4.5 (tapas)` en SolidWorks 2025 (capa `0.2 mm`, relleno `100%` en PETG, tornillería M5 y 4 bandejas de tapas).
- **Sub-ensambles Impresos en 3D Adicionales**: Soporte para sensor magnético Hall de velocidad (`Magnetico` / `Sujeción sensor de velocidad`) y carcasa del panel de distribución de potencia 462D (`panel de distribución`).

---

## 2. Esquema Eléctrico Completo y Fotos Reales del Montaje

![Esquema Eléctrico Completo](hardware_schematics/circuit_layout_full.png)

| Foto de Montaje 1 | Foto de Montaje 2 | Foto de Montaje 3 |
| :---: | :---: | :---: |
| ![Montaje 1](hardware_schematics/IMG_20261104_113059.jpg) | ![Montaje 2](hardware_schematics/IMG_20261104_113117.jpg) | ![Montaje 3](hardware_schematics/IMG_20261104_113129.jpg) |

### Galería de Sensores, Abrazadera Axial PETG (Tubo 38.4mm) y Chasis Eléctrico

| Reporte de Partes y Stock | SHT31 Rojo 4 Pines (`IO40/39`) | Sonda M12 DS18B20 (`IO15`) |
| :---: | :---: | :---: |
| ![Partes](images/parts_stock_infographic.jpg) | ![SHT31](images/sht31_sensor_module.png) | ![DS18B20](images/ds18b20_waterproof_probe.png) |

| Reloj DS3231 + AT24C32 (`IO42/41`) | CAD SolidWorks Sujeción 38.4mm | Laminado PETG 100% ElegooSlicer |
| :---: | :---: | :---: |
| ![DS3231](images/ds3231_rtc_clock_closeup.png) | ![SolidWorks](images/petg_tube_clamp_solidworks.png) | ![Slicer](images/petg_tube_clamp_slicer.png) |

| Caja y Abrazadera Impresa en PETG | Geometría 3D de Tubos del Chasis | Chasis Tubular Real en Taller UTP |
| :---: | :---: | :---: |
| ![PETG Impreso](images/petg_enclosure_printed.jpg) | ![CAD Chasis](images/kart_chassis_cad_geometry.png) | ![Taller UTP](images/kart_chassis_workshop.jpg) |

---

## 3. Lista de Partes y BOM (Un Solo Vehículo — $69.50 USD)

| # | Componente | Especificación e Interfaz | Costo (USD) |
| :-: | :--- | :--- | :---: |
| **1** | **LilyGO T-SIM7672G V1.1** | ESP32-S3 (16MB/8MB) + SIM7672G 4G LTE Cat-1 + Multi-GNSS + Portabatería 18650 + MicroSD | **$45.00** |
| **2** | **Bosch BMI160 6-DOF IMU** | Giroscopio + Acelerómetro + Temp Interna (°C) en `Wire0` (`IO1/IO2` @ 400kHz) | **$2.50** |
| **3** | **DS3231SN TCXO RTC + AT24C32** | Reloj TCXO ±2ppm (`0x68`) + EEPROM (`0x57`) + CR2032 en `Wire1` (`IO42/IO41`) | **$2.20** |
| **4** | **Batería 18650 Li-Ion (3400mAh)** | Celda 3.7V / 4.2V monitoreada en `GPIO 4` ADC (`mV` y `V` reales, sin %) | **$3.50** |
| **5** | **Panel Solar (5V–6V 150mA)** | Carga solar auxiliar monitoreada en `GPIO 5` ADC | **$5.49** |
| **6** | **Tarjeta MicroSDHC 32 GB** | Almacenamiento SPI Clase 10 (`/logs/kart_session_XXXX.csv` a 5Hz) | **$5.80** |
| **7** | **SIM 4G Movistar + Arnés Dupont** | Plan IoT de 220 MB (`internet.movistar.com.co`) + Cables Dupont siliconados | **$5.01** |
---

## 4. Arquitectura de Carpetas del Repositorio y Firmware Modular (`main/`)

Todo el código del ESP32-S3 reside dentro de **`main/`**, organizado en **4 pilares de ingeniería** (`sensors/`, `calibration/`, `boot_test/` y `local_dashboard/`), sincronizado de forma idéntica con el portafolio (`public/college/iot-vehicle-telemetry/firmware/`):

```text
iot-vehicle-telemetry/
├── .env / .env.example                  # Variables de entorno para Dashboard Three.js R3F, Bridge Python y Supabase
├── docs/                                # Lista de materiales AliExpress, tutorial local, intervalos y Supabase
├── hardware_schematics/                 # Esquemas eléctricos (SVG/PNG) + 8 datasheets PDF oficiales + fotos PCB
├── images/                              # Galería de sensores, sujeción PETG 38.4mm SolidWorks y chasis UTP
├── supabase/                            # schema.sql + SUPABASE_PENDING_COLUMNS_MIGRATION.sql
├── r3f_dashboard/                       # Dashboard Web 3D React Three Fiber + Leaflet (lee ../.env)
├── dashboard_server/                    # Puente local USB-Serial -> WebSocket en Python (lee ../.env)
└── main/                                # FIRMWARE MAESTRO ARDUINO ESP32-S3
    ├── main.ino                         # Punto único de entrada para flashear en Arduino IDE
    ├── config.h                         # Pines, struct KartTelemetry y valores seguros por defecto
    ├── secrets.h / secrets.example.h    # [IGNORADO POR GIT] Credenciales Wi-Fi, Hotspot, APN y Supabase
    ├── sensors/                         # 1. Drivers de sensores (BMI160, DS3231, SHT31, INA22x, DS18B20, GNSS, 18650, SD)
    ├── calibration/                     # 2. Curvas de calibración NVS + SD (/calibration/*.csv) para los 6 sensores
    ├── boot_test/                       # 3. Autoprueba de arranque de 10 subsistemas (self_test.h) + bench_sketches/
    └── local_dashboard/                 # 4. Dashboard local 30Hz (192.168.4.1), portal /cal y sincronización Supabase
```

---

## 5. Ejecución Autónoma del Dashboard 3D (`npm install` + `npm run dev`)

1. **Ejecutar directamente desde la raíz del repositorio:**
   ```bash
   npm install
   npm run dev
   ```
   *(Opcional: Si tienes la placa LilyGO ESP32-S3 conectada por cable USB Serial y deseas el puente local COM -> WebSocket en `ws://localhost:8081`, abre [`dashboard_server/run_dashboard.bat`](./dashboard_server/run_dashboard.bat) o ejecuta `python dashboard_server/bridge.py`.)*

2. Abre el navegador en **`http://localhost:5173`**:
   - **`r3f_dashboard/` (Aplicación Web Principal Autónoma)**: Dashboard completo de 6 vistas en React 18 + Vite + React Three Fiber + Leaflet (Estudio 3D + Mapa, Replay y Gráficas, Pista GPS + PiP, Arquitectura Isométrica, Partes y BOM, Esquema Eléctrico + 8 Datasheets PDF + Explorador `.ino`).
   - **`dashboard_server/` (Puente USB-Serial Opcional + Respaldo Ligero)**: `bridge.py` lee telemetría serial a 115200 baudios por puerto COM USB y la retransmite en `ws://localhost:8081`, mientras `server.py` ofrece una vista básica de respaldo en `http://localhost:8080`.
