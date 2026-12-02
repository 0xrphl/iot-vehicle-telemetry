# ESP-NOW Dual-Node Wireless Receiver Calibration & Setup Guide (LilyGO T-SIM7672G)

## 1. Architecture: 2 Remote ESP32 Transmitters -> 1 LilyGO T-SIM7672G Receiver
The LilyGO T-SIM7672G runs `EspNowReceiver` (`main/sensors/espnow_receiver.h`) alongside `WIFI_AP_STA` (`Kart-Cal-Lab` at `192.168.4.1`):

1. **Node 1 — Current Sensor ESP32 (`emisor_acs758_corriente.ino`)**: Transmits live current (`currentA` in `A`). Any unbound 4-byte `float` routes here automatically.
2. **Node 2 — Wheel Speed / Angular Velocity ESP32 (`MAC B8:BB:11:58:B6:48`, pre-bound in firmware)**: Transmits linear speed (`velKmh` in `km/h`), angular velocity $\dot{\theta}$ (`omegaRads` in `rad/s`), and angle $\theta$ (`thetaDeg` in `°`).
   - **100% Backward-Compatible** with the 4-byte `float Vel_lineal` transmitter sketch (`8.Transmisor_con_lectura_de_sensor.ino`): when a 4-byte `float` arrives from Node 2, the LilyGO automatically computes:
     $$\dot{\theta} = \frac{v_{\text{km/h}} / 3.6}{D / 2} \quad [\text{rad/s}], \qquad \theta_t = \left(\theta_{t-1} + \dot{\theta} \cdot \frac{180}{\pi} \cdot \Delta t\right) \bmod 360^\circ$$
     with default wheel diameter $D = 0.80\,\text{m}$ (configurable in `/cal` and persisted in NVS).

---

## 2. Recommended 20-Byte Structured Packet for Both Transmitters

```cpp
struct __attribute__((packed)) EspNowKartPacket {
    uint8_t  nodeId;     // 1 = Current Node, 2 = Velocity / Theta-dot Node
    uint8_t  flags;      // bit0=current, bit1=vel_kmh, bit2=omega_rads, bit3=theta_deg
    uint16_t seq;
    float    currentA;   // Node 1: Amperes
    float    velKmh;     // Node 2: km/h
    float    omegaRads;  // Node 2: theta_dot (rad/s)
    float    thetaDeg;   // Node 2: theta (deg)
};
```

---

## 3. Step-by-Step Setup & Calibration Procedure
1. **Read LilyGO Receiver MAC & Wi-Fi Channel**:
   - Open Arduino Serial Monitor (`115200`) at boot or open `http://192.168.4.1/test` (Subsystem #11: `ESP-NOW 2-Node`).
   - Copy the printed `LilyGO STA MAC` (e.g. `B8:BB:11:58:60:B8`) into `broadcastAddress[]` on both transmitter ESP32s.
   - Ensure both transmitters use the same Wi-Fi channel shown in `espnowChannel` (default `Ch 1` in AP mode).
2. **Bind Node 1 & Node 2 MACs (Optional for 4-byte raw float mode)**:
   - Open `http://192.168.4.1/cal` -> Section 7 (**ESP-NOW 2-Node Receiver**).
   - Enter Node 1 (Current) MAC and click **Bind Node 1 MAC** so 4-byte float packets from Node 1 route to `espnow_curr_a` while Node 2 routes to `espnow_vel_kmh` / `espnow_omega_rads`.
3. **Wheel Diameter & Current Zero-Tare**:
   - Measure the exact driven wheel outer diameter $D$ in meters (default `0.80 m`) and save in `/cal`.
   - With `0 A` load on Node 1, click **Zero Current Tare (0 A)**; coefficients persist in NVS (`espnow_cal`) and log to `/calibration/espnow_nodes_cal.csv`.
