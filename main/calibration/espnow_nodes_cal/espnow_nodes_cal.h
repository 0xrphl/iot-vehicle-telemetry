/**
 * espnow_nodes_cal.h
 * Calibration & MAC Binding Engine for the 2 Remote ESP-NOW Nodes:
 *   - Node 1: Remote Current Sensor ESP32 (A)
 *   - Node 2: Remote Wheel Velocity / Angular Velocity (theta_dot rad/s, theta deg) ESP32
 */
#ifndef ESPNOW_NODES_CAL_H
#define ESPNOW_NODES_CAL_H

#include "../../config.h"
#include "../../sensors/espnow_receiver.h"
#include "../../sensors/sd_logger.h"

class EspNowNodesCalibrator {
public:
    String configureWheelDiameter(float diamM, EspNowReceiver &rx, KartTelemetry &t, SdLogger &sd) {
        rx.setWheelDiameter(diamM);
        rx.update(t);
        logToSd("WHEEL_DIAM", rx, t, sd);
        return rx.buildCalibrationJson(t);
    }

    String zeroCurrentNode(EspNowReceiver &rx, KartTelemetry &t, SdLogger &sd) {
        rx.zeroCurrentOffset();
        rx.update(t);
        logToSd("CURR_ZERO_TARE", rx, t, sd);
        return rx.buildCalibrationJson(t);
    }

    String configureCurrentTrim(float scale, float offsetA, EspNowReceiver &rx, KartTelemetry &t, SdLogger &sd) {
        rx.setCurrentCalibration(scale, offsetA);
        rx.update(t);
        logToSd("CURR_TRIM", rx, t, sd);
        return rx.buildCalibrationJson(t);
    }

    String bindMac(uint8_t nodeId, const String &macStr, EspNowReceiver &rx, KartTelemetry &t, SdLogger &sd) {
        bool ok = rx.bindNodeMac(nodeId, macStr);
        rx.update(t);
        if (!ok) return "{\"ok\":false,\"error\":\"INVALID_MAC_FORMAT_USE_AA:BB:CC:DD:EE:FF\"}";
        logToSd(nodeId == 1 ? "BIND_NODE1_CURR" : "BIND_NODE2_VEL", rx, t, sd);
        return rx.buildCalibrationJson(t);
    }

    String resetFactory(EspNowReceiver &rx, KartTelemetry &t, SdLogger &sd) {
        rx.resetCalibration();
        rx.update(t);
        logToSd("FACTORY_RESET", rx, t, sd);
        return rx.buildCalibrationJson(t);
    }

private:
    static void logToSd(const char *mode, const EspNowReceiver &rx, const KartTelemetry &t, SdLogger &sd) {
        const EspNowCalibration &c = rx.getCalibration();
        char csv[260];
        snprintf(csv, sizeof(csv), "%s,%s,%s,%u,%.4f,%.4f,%.4f,%s,%.3f,%s,%.2f,%.3f",
                 t.isoTimestamp, mode, t.espnowRxMac, t.espnowChannel,
                 c.wheelDiameterM, c.currScale, c.currOffsetA,
                 t.espnowCurrMac, t.espnowCurrA,
                 t.espnowVelMac, t.espnowVelKmh, t.espnowOmegaRads);
        sd.logCalibrationCsv("espnow_nodes_cal",
                             "utc_ts,mode,rx_mac,ch,wheel_diam_m,curr_scale,curr_off_a,node1_mac,curr_a,node2_mac,vel_kmh,omega_rads",
                             String(csv));
    }
};

#endif
