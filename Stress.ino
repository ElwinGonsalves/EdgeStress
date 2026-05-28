/*
 * ========================================
 * ===    STRESS MONITOR ESP32 CLIENT   ===
 * ========================================
 * - v8: Logs GSR even if HR sensor fails.
 * - v8: Adds baseline BPM=75 for initial readings.
 * - v8: Retains FIFO reset, stable sampling, and Wi-Fi data send.
 */

#include <Wire.h>
#include "MAX30105.h"
#include "heartRate.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <Arduino_JSON.h>

// --- 1. WiFi & Server Configuration ---
const char* ssid = "DontEvenTryConnecting";
const char* password = "solli95op";
const char* serverUrl = "http://10.211.227.227:5000/data"; // Flask endpoint

// --- 2. Sensor Setup ---
MAX30105 particleSensor;
HTTPClient http;
JSONVar jsonData;

int gsrPin = 34;
long lastBeat = 0;
const int numIBI = 10;
float ibiArray[numIBI] = {0};
int ibiIndex = 0;
bool arrayFilled = false;

// --- 3. Global Variables ---
float gsrNormalized = 0.5;
float currentBPM = 75.0; // Baseline BPM for startup
float currentHRV = 0.0;
bool fingerDetected = false;

unsigned long lastSendTime = 0;
const long sendInterval = 2000; // 2 sec interval

// --- 4. Setup ---
void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("Initializing sensors...");

  pinMode(gsrPin, INPUT);

  if (!particleSensor.begin(Wire, I2C_SPEED_STANDARD)) {
    Serial.println("❌ MAX30102 not found! Check connections.");
    while (1);
  }
  Serial.println("✅ MAX30102 initialized.");

  // --- Tuned sensor configuration ---
  particleSensor.setup();
  particleSensor.setPulseAmplitudeIR(0x7F);
  particleSensor.setPulseAmplitudeRed(0x1F);
  particleSensor.setPulseAmplitudeGreen(0x00);
  particleSensor.setSampleRate(100);
  particleSensor.setPulseWidth(411);
/*
  // --- FIFO reset ---
  Wire.beginTransmission(0x57);
  Wire.write(0x09); Wire.write(0x00);
  Wire.endTransmission();
*/
  // --- WiFi ---
  Serial.print("Connecting to ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\n✅ WiFi connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
  Serial.println("Place your finger on the sensor...");
}

// --- 5. Data Send Function ---
void sendDataToServer() {
  gsrNormalized = (float)analogRead(gsrPin) / 4095.0;

  // Send data regardless of HR detection
  jsonData["gsr"] = gsrNormalized;
  jsonData["bpm"] = currentBPM; // always has a value
  jsonData["hrv"] = currentHRV;

  String jsonString = JSON.stringify(jsonData);
  http.begin(serverUrl);
  http.addHeader("Content-Type", "application/json");

  int httpResponseCode = http.POST(jsonString);
  if (httpResponseCode == 200) {
    Serial.print("✅ Data sent: ");
    Serial.println(jsonString);
  } else {
    Serial.print("⚠️ HTTP Error: ");
    Serial.println(httpResponseCode);
  }
  http.end();
}

// --- 6. Loop ---
void loop() {
  long irValue = particleSensor.getIR();


/*
  // --- Manual reset (optional) ---
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'r') {
      Serial.println("🔄 Manual FIFO reset.");
      Wire.beginTransmission(0x57);
      Wire.write(0x09); Wire.write(0x00);
      Wire.endTransmission();
    }
  }
*/

/*
  // --- Auto recovery check ---
  static unsigned long lastIRupdate = 0;
  static long prevIR = 0;
  if (millis() - lastIRupdate > 3000) {
    long testIR = particleSensor.getIR();
    if (abs(testIR - prevIR) < 1000) {
      Serial.println("⚠️ Sensor frozen — resetting FIFO...");
      Wire.beginTransmission(0x57);
      Wire.write(0x09); Wire.write(0x00);
      Wire.endTransmission();
    }
    prevIR = testIR;
    lastIRupdate = millis();
  }
  */

  // --- Heartbeat detection ---
  if (checkForBeat(irValue)) {
    if (!fingerDetected) {
      Serial.println(">>> Finger & Beat Detected! <<<");
    }
    fingerDetected = true;

    long delta = millis() - lastBeat;
    lastBeat = millis();

    if (delta > 300 && delta < 2000) {
      float ibi = delta;
      currentBPM = 60000.0 / ibi;

      ibiArray[ibiIndex++] = ibi;
      if (ibiIndex >= numIBI) {
        ibiIndex = 0;
        arrayFilled = true;
      }

      float meanIBI = 0, variance = 0;
      int count = arrayFilled ? numIBI : ibiIndex;
      if (count > 0) {
        for (int i = 0; i < count; i++) meanIBI += ibiArray[i];
        meanIBI /= count;
        for (int i = 0; i < count; i++) variance += pow(ibiArray[i] - meanIBI, 2);
        if (count > 1) currentHRV = sqrt(variance / (count - 1));
        Serial.printf(">>> CALC: BPM: %.0f, HRV: %.2f, GSR: %.3f\n",
                      currentBPM, currentHRV, gsrNormalized);
      }
    }
  } else {
    if (fingerDetected && irValue < 5000) {
      Serial.println("Finger removed.");
      fingerDetected = false;
      ibiIndex = 0;
      arrayFilled = false;
      // Maintain baseline BPM when finger removed
      currentBPM = 75.0;
    }
  }

  // --- Always send readings (non-blocking) ---
  if (millis() - lastSendTime > sendInterval) {
    sendDataToServer();
    lastSendTime = millis();
  }
}
