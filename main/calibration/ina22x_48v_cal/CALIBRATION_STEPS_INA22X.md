# TI INA226 (16-Bit) / INA228 (20-Bit 85V) 48V DC Traction Pack Calibration & Safety Guide

## 1. Pinout & High-Voltage 48V Safety Engineering
- **Logic & I2C Wiring (LilyGO Left Header)**:
  - `VCC / VS` -> **Left Header Pin 1 (`3V3`)** (shared with DS18B20 `VDD`)
  - `GND` -> **Left Header Pin 2 (`GND`)** (shared with DS18B20 `GND` & 48V Pack Negative `B-`)
  - `SDA` -> **Left Header Pin 6 (`GPIO 6`)**
  - `SCL` -> **Left Header Pin 7 (`GPIO 7`)**
- **CRITICAL 48V DC Rating Difference (`INA228` vs `INA226`)**:
  - **`INA228` (`Die ID = 0x2280`, 85V Common-Mode)**: Connects **directly** to a `48V` (`54.6V` 13S / `58.4V` 16S) battery on `VBUS` and high-side or low-side `IN+/IN-` (`vbusDividerRatio = 1.0000`).
  - **`INA226` (`Die ID = 0x2260`, 36V Recommended / 40V Abs Max)**: For a `48V–58V` pack on `INA226`:
    1. Place the shunt on the **Low-Side (`0V B-` return leg)** so `IN+` and `IN-` stay near `0V` common-mode, AND
    2. Feed `VBUS` through a **2:1 resistive divider** (two matched `100 kΩ 1%` resistors from your 600-pc kit between `Pack +48V`, `VBUS`, and `GND`) and set **`VBUS Divider Ratio = 2.0000`** in `/cal`!

---

## 2. Datasheet Transfer Equations & Calibration Curves
1. **Raw Silicon ADC Conversion**:
   - **`INA228` (20-bit signed two's complement)**:
     $$V_{\text{bus,raw}} = N_{\text{bus},20} \times 195.3125\,\mu\text{V}, \qquad V_{\text{shunt,mV}} = N_{\text{shunt},20} \times 0.0003125\,\text{mV}$$
   - **`INA226` (16-bit)**:
     $$V_{\text{bus,raw}} = N_{\text{bus},16} \times 1.25\,\text{mV}, \qquad V_{\text{shunt,mV}} = N_{\text{shunt},16} \times 0.0025\,\text{mV}$$
2. **Calibrated 48V Bus Voltage, Shunt Current, Power & Coulomb/Energy Integrals**:
   $$V_{\text{48V}} = s_V \cdot \left(V_{\text{bus,raw}} \cdot k_{\text{div}}\right) + b_V \quad [\text{V}]$$
   $$I_{\text{48V}} = \pm s_I \cdot \left(\frac{V_{\text{shunt,mV}} / 1000.0}{R_{\text{shunt},\Omega}}\right) + b_I \quad [\text{A}]$$
   $$P_{\text{48V}} = V_{\text{48V}} \cdot I_{\text{48V}} \quad [\text{W}], \qquad E_{\text{Wh}} = \sum P_{\text{48V}}\frac{\Delta t}{3600}, \qquad Q_{\text{Ah}} = \sum I_{\text{48V}}\frac{\Delta t}{3600}$$

---

## 3. Step-by-Step Engineer Calibration Procedure (`/cal` or `ina22x_48v_cal_test.ino`)
1. **Verify Auto-Detection**: Open `http://192.168.4.1/cal` -> check whether `Chip Model` reports **`INA228 (85V 20-bit)`** or **`INA226 (36V 16-bit)`** at `0x40` on `SDA=6, SCL=7`.
2. **Configure Shunt & Divider**: Enter exact shunt value in `Ohms` (e.g., `0.100` for onboard `R100`, or `0.00075` for an external `100A / 75mV` kart shunt) and `Divider Ratio` (`1.0` or `2.0`).
3. **Zero-Current Tare (`0.000 A`)**: With motor/controller load OFF (`0 A`), click **"Zero Current Tare (0.00 A)"** to cancel any µV thermoelectric offset.
4. **Reference Multimeter / Clamp Trim**: Measure pack voltage with your FNIRSI 2C53T multimeter, enter `Ref Voltage (V)` (and optional `Ref Current (A)` under load), and click **"Calibrate 48V Bus"**: coefficients save to NVS (`ina48_cal`) and append a calibration certificate row to `/calibration/ina22x_48v_cal.csv` on the 32GB MicroSD!

---

## 4. Verified Bench Calibration Constants (`voltaje medido vs voltaje real.xlsx`)

Two bench sweeps were recorded comparing raw `INA228` bus voltage (`V_ina`) against a reference voltmeter (`V_voltimetro`). Using the wide-span 2-point `Segunda Corrida` (`2.8395 V -> 3.310 V` and `4.1352 V -> 4.600 V`), the firmware installs the verified linear correction defaults in `config.h`:

$$V_{\text{corr}} = A \cdot V_{\text{ina}} + B$$

- **$A$ (`INA22X_DEFAULT_VBUS_SCALE`)** = **`0.9956008335`**
- **$B$ (`INA22X_DEFAULT_VBUS_OFFSET_V`)** = **`+0.4829914332 V`**

### Validation Table (All 10 Bench Points)

| Run | $V_{\text{ina}}$ (V) | $V_{\text{voltimetro}}$ (V) | $V_{\text{corr}} = A\cdot V_{\text{ina}} + B$ (V) | Residual Error (mV) |
| :--- | :---: | :---: | :---: | :---: |
| Segunda Corrida #1 | `2.8395` | `3.310` | `3.3100` | `0.00 mV` |
| Segunda Corrida #2 | `4.1352` | `4.600` | `4.6000` | `0.00 mV` |
| Primera Corrida #1 | `3.6092` | `4.080` | `4.0763` | `-3.69 mV` |
| Primera Corrida #2 | `3.6253` | `4.096` | `4.0923` | `-3.66 mV` |
| Primera Corrida #3 | `3.5824` | `4.057` | `4.0496` | `-7.37 mV` |
| Primera Corrida #4 | `3.5782` | `4.049` | `4.0455` | `-3.55 mV` |
| Primera Corrida #5 | `3.5774` | `4.040` | `4.0447` | `+4.65 mV` |
| Primera Corrida #6 | `3.5400` | `4.011` | `4.0074` | `-3.58 mV` |
| Primera Corrida #7 | `3.4860` | `3.959` | `3.9537` | `-5.34 mV` |
| Primera Corrida #8 | `3.4370` | `3.910` | `3.9049` | `-5.13 mV` |

- **2-Point Model Accuracy**: **Max Error = `7.37 mV`**, **RMSE = `4.28 mV`** across all 10 measurements (10-point OLS yields `A = 0.9955961801, B = 0.4857740142`, RMSE = `3.27 mV`, confirming the 2-point constants within `2.8 mV`).
- **48V Traction Pack Note**: The `+0.483 V` offset `B` reflects the bench series path drop. When wiring directly to the 48V traction pack, verify with a multimeter and re-trim in `/cal` if the diode/path drop is removed.
- **Attached Reference Artifacts in this Folder**:
  - `voltaje medido vs voltaje real.xlsx` — Raw Excel calibration workbook
  - `ina_voltaje_esp32.ino.ino` — Standalone ESP32 INA226/INA228 verification sketch
