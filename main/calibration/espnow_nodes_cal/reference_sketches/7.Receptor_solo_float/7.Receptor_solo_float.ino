#include <esp_now.h>
#include <WiFi.h>

float Vel_lineal;

//Create a callback function that will be called when the ESP32 receives the data via ESP-NOW
void OnDataRecv(const esp_now_recv_info_t *info, const uint8_t *incomingData, int len) {

//We copy the content of the incomingData data variable into the myData variable.
memcpy(&Vel_lineal, incomingData, sizeof(Vel_lineal));

Serial.println(Vel_lineal);

}//Agregado


void setup(){

  Serial.begin(115200);

  //Set the device as a Wi-Fi Station.
  WiFi.mode(WIFI_STA);

  //Initialize ESP-NOW:
  if (esp_now_init() != ESP_OK) {
    Serial.println("Error initializing ESP-NOW");
    return;
    }


  //Register for a callback function that will be called when data is received. In this case, we 
  //register for the OnDataRecv() function that was created previously.
   esp_now_register_recv_cb(esp_now_recv_cb_t(OnDataRecv));

   
  }//Fin setup


  void loop(){
    
  }
