//Pin del sensor
const int sensorPin = 27;

//Diametro y Velocidad
const float diameter = 0.8;  // Diameter in meters
float Vel_lineal = 0;

//Tiempo
unsigned long currentTime = 0;
unsigned long previousTime = 0;
unsigned long timeDifference=0;
unsigned long Tiempo=0;


//Estados
int previousState = LOW;
int currentState= LOW;

unsigned long ultimoEnviado= 0;
int conteo=0;



//TRANSMISOR

#include <esp_now.h>
#include <WiFi.h>

uint8_t broadcastAddress[] = {0xB8, 0xBB, 0x11, 0x58, 0x60, 0xB8};



//float Vel_lineal;   //Variable myData es del tipo struct_message


esp_now_peer_info_t peerInfo;  //Variable tipo esp_now_peer_info_t para almacenar información del otro esp


void OnDataSent(const wifi_tx_info_t *tx_info, esp_now_send_status_t status) {   //define función para saber si el mensage fue entregado o no
  Serial.print("\r\nLast Packet Send Status:\t");
  Serial.println(status == ESP_NOW_SEND_SUCCESS ? "Delivery Success" : "Delivery Fail");
}


void setup() {
  Serial.begin(115200);

  pinMode(sensorPin, INPUT);

  Serial.println("Speed measurement ready");


  //Transmisor
  WiFi.mode(WIFI_STA);   //Set the device as a Wi-Fi station
  
  if (esp_now_init() != ESP_OK) {    //Initialize ESP-NOW
    
  Serial.println("Error initializing ESP-NOW");
  return;
  }

  esp_now_register_send_cb(OnDataSent);//Callback function that will be called when a message is sent



  //Register peer
  memcpy(peerInfo.peer_addr, broadcastAddress, 6);
  peerInfo.channel = 0;
  peerInfo.encrypt = false;
  
  //Add peer
  if (esp_now_add_peer(&peerInfo) != ESP_OK){
    Serial.println("Failed to add peer");
    return;
  }

}

void loop() {

  //Leer sensor
  currentState = digitalRead(sensorPin);
 

  // Se cumple si hay transición de no detectar iman a detectar iman
  if (   (previousState == LOW)&&(currentState == HIGH)  ) {

    currentTime = millis();
    

    timeDifference = currentTime - previousTime;
    previousTime = currentTime;
    Vel_lineal = (  (PI * diameter )  /  timeDifference )  * 3600;

    //Serial.print("Cambio ");
    //Serial.println(conteo);

    //Serial.print("Velocidad: ");
    //Serial.print(Vel_lineal);
    //Serial.println(" KM/H ");

    //Serial.print("Tiempo: ");
    //Serial.print(timeDifference);
    //Serial.println(" ms");


    conteo=conteo+1;
    delay(113);
    
  }


  if (   (previousState == HIGH)&&(currentState == LOW)  ) {
    delay(113);
  }
 
  

  Tiempo=millis();
  
  if( (Tiempo-ultimoEnviado)>=1000 ){

    ultimoEnviado=Tiempo;
   // Serial.println("///////////////////////////////////");
    Serial.print("Linear speed: ");
    Serial.print(Vel_lineal);
    Serial.println(" km/h");


    //TRANSMISOR
     esp_err_t result = esp_now_send(broadcastAddress, (uint8_t *) &Vel_lineal, sizeof(Vel_lineal));


   //Check if the message was successfully sent
    if (result == ESP_OK) {
    Serial.println("Sent with success");
    }
    else {
    Serial.println("Error sending the data");
   }


    
  }

  previousState = currentState;


  
  
}

