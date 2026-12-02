// Lectura de voltaje con INA226 o INA228 en ESP32 (detecta el chip solo)
// Conexión: VCC->3V3, GND->GND, SDA->D21, SCL->D22
#include <Wire.h>

const uint8_t ADDR = 0x40;   // dirección por defecto (A0 y A1 a GND)

// Calibración: V = A * V_ina + B  (déjalos en 1.0 y 0.0 para medir sin corregir)
float A = 0.9956008335;
float B = 0.4829914332;

bool es228 = false;

uint16_t leer16(uint8_t reg) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(ADDR, (uint8_t)2);
  uint16_t v = Wire.read() << 8;
  v |= Wire.read();
  return v;
}

uint32_t leer24(uint8_t reg) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(ADDR, (uint8_t)3);
  uint32_t v = (uint32_t)Wire.read() << 16;
  v |= (uint32_t)Wire.read() << 8;
  v |= Wire.read();
  return v;
}

void escribir16(uint8_t reg, uint16_t val) {
  Wire.beginTransmission(ADDR);
  Wire.write(reg);
  Wire.write(val >> 8);
  Wire.write(val & 0xFF);
  Wire.endTransmission();
}

float leerVoltajeBus() {
  if (es228) {
    uint32_t raw = leer24(0x05) >> 4;      // 20 bits
    return raw * 195.3125e-6;              // 195.3125 uV por bit
  } else {
    return leer16(0x02) * 1.25e-3;         // 1.25 mV por bit
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Wire.begin(21, 22);  // SDA, SCL

  Wire.beginTransmission(ADDR);
  if (Wire.endTransmission() != 0) {
    Serial.println("No se encontro el sensor en 0x40. Revisa cables.");
    while (true) delay(1000);
  }

  uint16_t id = leer16(0xFF);
  es228 = ((id >> 4) == 0x228);
  Serial.printf("Chip detectado: %s (ID 0x%04X)\n", es228 ? "INA228" : "INA226", id);

  // Promediado de 128 muestras para lecturas estables
  if (es228) escribir16(0x01, 0xFB6C);
  else       escribir16(0x00, 0x4927);
}

void loop() {
  float suma = 0;
  for (int i = 0; i < 10; i++) {
    suma += leerVoltajeBus();
    delay(50);
  }
  float vIna = suma / 10.0;
  float vCorr = A * vIna + B;

  Serial.printf("V_ina = %.4f V   |   V_corregido = %.4f V\n", vIna, vCorr);
  delay(500);
}
