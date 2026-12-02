/*
 * EMISOR - Módulo ACS758 (salida OU1) + ESP32 DevKit V1 + envío por ESP-NOW
 * Referencia guardada en main/calibration/espnow_nodes_cal/reference_sketches/
 * Envía float (4 bytes, corriente en Amperios) cada 250 ms al receptor LilyGO T-SIM7672G
 * MAC Receptor LilyGO (STA): {0x28, 0x84, 0x85, 0x38, 0xCB, 0xC4} | Canal Wi-Fi: 1
 */
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_idf_version.h>

uint8_t MAC_RECEPTOR[6] = {0x28, 0x84, 0x85, 0x38, 0xCB, 0xC4};
const int CANAL_WIFI = 1;
const int PIN_SENSOR = 34;
const float SENSIBILIDAD_5V_mV_A = 40.0;
const float VCC_SENSOR = 3.3;
const bool  DIVISOR_ACTIVO = false;
const float R1 = 10000.0, R2 = 20000.0;
const bool  MODO_AC = false;
const float FACTOR_GANANCIA = 1.000;
const int   MUESTRAS_DC = 512;
const unsigned long VENTANA_AC_MS = 200, PERIODO_ENVIO_MS = 250, ESPERA_CALIBRACION_MS = 3000;
const int   MUESTRAS_CALIBRACION = 4000;
const float ZONA_MUERTA_A = 0.30;

float factorDivisor, sensibilidad_mV_A, offset_mV = 0;
uint32_t enviosFallidos = 0;
volatile uint32_t entregados = 0, perdidos = 0;
volatile bool ultimoEntregado = false;

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 5, 0)
void alEnviar(const wifi_tx_info_t *info, esp_now_send_status_t estado) {
#else
void alEnviar(const uint8_t *mac, esp_now_send_status_t estado) {
#endif
  if (estado == ESP_NOW_SEND_SUCCESS) { entregados++; ultimoEntregado = true; }
  else { perdidos++; ultimoEntregado = false; }
}

float leerVoltajeSensor_mV() { return analogReadMilliVolts(PIN_SENSOR) * factorDivisor; }
float leerPromedio_mV(int n) {
  uint32_t s = 0; for (int i = 0; i < n; i++) s += analogReadMilliVolts(PIN_SENSOR);
  return (s / (float)n) * factorDivisor;
}
void calibrarOffset() {
  delay(ESPERA_CALIBRACION_MS); leerPromedio_mV(200);
  offset_mV = leerPromedio_mV(MUESTRAS_CALIBRACION);
}
float medirCorrienteDC(float &v) { v = leerPromedio_mV(MUESTRAS_DC); return (v - offset_mV) / sensibilidad_mV_A; }
float medirCorrienteAC(float &v) {
  double sq = 0, s = 0; uint32_t n = 0; unsigned long t0 = millis();
  while (millis() - t0 < VENTANA_AC_MS) { float x = leerVoltajeSensor_mV() - offset_mV; s += x; sq += (double)x * x; n++; }
  double m = s / n, var = sq / n - m * m; if (var < 0) var = 0;
  v = offset_mV + m; return sqrt(var) / sensibilidad_mV_A;
}

void setup() {
  Serial.begin(115200); delay(500);
  analogReadResolution(12); analogSetPinAttenuation(PIN_SENSOR, ADC_11db);
  factorDivisor = DIVISOR_ACTIVO ? (R1 + R2) / R2 : 1.0;
  sensibilidad_mV_A = SENSIBILIDAD_5V_mV_A * (VCC_SENSOR / 5.0);
  WiFi.mode(WIFI_STA); WiFi.disconnect();
  esp_wifi_set_channel(CANAL_WIFI, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() == ESP_OK) {
    esp_now_register_send_cb(alEnviar);
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, MAC_RECEPTOR, 6);
    peer.channel = CANAL_WIFI; peer.ifidx = WIFI_IF_STA; peer.encrypt = false;
    esp_now_add_peer(&peer);
  }
  calibrarOffset();
}

void loop() {
  if (Serial.available() && Serial.read() == 'c') calibrarOffset();
  static unsigned long u = 0; if (millis() - u < PERIODO_ENVIO_MS) return; u = millis();
  float v; float c = (MODO_AC ? medirCorrienteAC(v) : medirCorrienteDC(v)) * FACTOR_GANANCIA;
  if (fabs(c) < ZONA_MUERTA_A) c = 0.0;
  esp_err_t r = esp_now_send(MAC_RECEPTOR, (uint8_t *)&c, sizeof(c));
  if (r != ESP_OK) enviosFallidos++;
  Serial.printf("%.3f A | %s | ok:%lu fail:%lu\n", c, r != ESP_OK ? "ERR" : (ultimoEntregado ? "OK" : "NOACK"), (unsigned long)entregados, (unsigned long)perdidos);
}
