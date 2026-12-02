# Bosch BMI160 6-DOF Gyroscope & Accelerometer Calibration Curves & Protocol

## 1. Hardware & Sampling Pipeline
- **Pins**: `SDA = GPIO 1` (Right Hdr Pin 5), `SCL = GPIO 2` (Right Hdr Pin 6), `VIN & CS = 3V3`, `GND & SAO = GND` (`0x68` @ `400 kHz`).
- **Real-Time Rate**: Sampled & fused at **30 Hz (`every 33 ms`)** ($\pm 2g$ @ `16384 LSB/g`, $\pm 250\,^\circ/\text{s}$ @ `131.2 LSB/(°/s)`).

## 2. Calibration Curves
1. **Stationary Zero-Rate Gyro Bias & Thermal Compensation**:
   $$\vec{\omega}_{\text{cal}} = \frac{\vec{\omega}_{\text{raw}}}{131.2} - \vec{b}_{\omega} - \vec{k}_T \left(T_{\text{die}} - T_{\text{ref}}\right)$$
   where $\vec{b}_{\omega} = \frac{1}{N}\sum_{i=1}^{N} \vec{\omega}_i$ ($N = 150$ stationary samples over `750 ms`), rejecting capture if $\text{RMS}(\omega_z) > 2.5\,^\circ/\text{s}$.
2. **Accelerometer Level & 1g Gravity-Norm Curve**:
   $$a_{k,\text{cal}} = s_k \left(\frac{a_{k,\text{raw}}}{16384.0} - b_{a,k}\right), \quad k \in \{x,y,z\}$$
   On a level horizontal bench: $b_{a,x} = \bar{a}_x$, $b_{a,y} = \bar{a}_y$, $b_{a,z} = \bar{a}_z - 1.000g$, yielding $\|\vec{a}_{\text{cal}}\| = 1.000g$ and `Roll = 0.0°`, `Pitch = 0.0°`.
3. **One-Click Fixed Zero-Plane & Clockwise `0°–360°` Heading**:
   - When the hardware enclosure is physically bolted onto the kart, click **"1-Click Fix Zero Plane (0°–360°)"** on either `http://192.168.4.1/` or `http://192.168.4.1/cal` (`POST /cal/imu/level`).
   - The firmware captures 150 stationary samples (`750 ms`), computes the unit gravity normal $\hat{g}_0 = \bar{\vec{a}} / \|\bar{\vec{a}}\|$, zeros `Roll = 0.0°`, `Pitch = 0.0°`, `Heading = 0.0°`, and persists $\hat{g}_0$, gyro biases, and tare angles in NVS Flash (`bmi160_cal`).
   - Rotation over the fixed zero plane is computed by projecting calibrated gyro rate onto $\hat{g}_0$:
     $$\omega_{\text{CW}} = -\left(\vec{\omega}_{\text{cal}} \cdot \hat{g}_0\right), \qquad \psi_{\text{CW}} = \left(\psi_{\text{CW}} + \omega_{\text{CW}}\,\Delta t\right) \bmod 360^\circ \in [0.0^\circ, 360.0^\circ)$$
   - Turning the kart clockwise increases heading smoothly from `0° → 90° → 180° → 270° → 360° (0°)`.

## 3. Step-by-Step Engineer Test Procedure
1. Bolt or fix the LilyGO enclosure onto the kart chassis and keep the kart **motionless**.
2. Open `http://192.168.4.1/` (or `/cal`) $\rightarrow$ click **"1-Click Fix Zero Plane (0°–360°)"**.
3. Verify `gyr_noise_rms_dps < 0.15 °/s` and that the **3D Delta-Kart sits level at `R:0.0° / P:0.0° / CW:0.0°`** with zero yaw drift!
4. Rotate the kart clockwise `90°`, `180°`, `270°`, `360°` to confirm 1:1 clockwise heading tracking; calibration is saved to NVS (`bmi160_cal`) and `/calibration/bmi160_cal.csv` on the SD card.
