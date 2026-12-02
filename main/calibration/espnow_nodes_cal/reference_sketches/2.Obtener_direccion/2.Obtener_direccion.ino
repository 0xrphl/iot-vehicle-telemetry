#include "WiFi.h"

void setup() {
    Serial.begin(115200);
    WiFi.mode(WIFI_STA);
    delay(10000);
    Serial.println("Tomar el siguiente");
    Serial.println(WiFi.macAddress());
}

void loop() {
}











/*
#include <WiFi.h>
#include <esp_wifi.h>

void setup() {

  Serial.begin(115200);

  WiFi.mode(WIFI_STA);

  esp_err_t result = esp_wifi_start();

  Serial.print("WiFi start result: ");
  Serial.println(result);

  uint8_t mac[6];

  result = esp_wifi_get_mac(WIFI_IF_STA, mac);

  if (result == ESP_OK) {

    Serial.printf("MAC: %02X:%02X:%02X:%02X:%02X:%02X\n",
                  mac[0], mac[1], mac[2],
                  mac[3], mac[4], mac[5]);

  } else {

    Serial.print("Error code: ");
    Serial.println(result);

  }
}

void loop() {
}
*/
