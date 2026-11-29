// Погодная станция: ESP8266 + BME280 -> HTTP POST на сервер
// Библиотеки (Arduino IDE -> Инструменты -> Управление библиотеками):
//   "Adafruit BME280 Library" (вместе с ней поставьте Adafruit Unified Sensor)
// Плата: Инструменты -> Плата -> ESP8266 -> NodeMCU 1.0 (или Wemos D1 mini)

#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <WiFiClientSecure.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>

// ====== НАСТРОЙКИ — ЗАМЕНИТЕ НА СВОИ ======
const char* WIFI_SSID = "ВАШ_WIFI";
const char* WIFI_PASS = "ПАРОЛЬ_WIFI";
// Адрес сервера. Для хостинга с https (Render и т.п.): https://ВАШ-САЙТ.onrender.com/api/data
// Для проверки в домашней сети: http://192.168.1.50:5000/api/data (IP компьютера, где запущен server.py)
const char* SERVER_URL = "https://ВАШ-САЙТ.onrender.com/api/data";
const char* API_KEY    = "change-me";   // такой же, как API_KEY на сервере
const unsigned long SEND_EVERY_MS = 10000;  // отправка раз в 10 секунд
// ==========================================

Adafruit_BME280 bme;
unsigned long lastSend = 0;

void connectWifi() {
  Serial.print("Wi-Fi: подключаюсь");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.print("\nПодключено, IP: ");
  Serial.println(WiFi.localIP());
}

void setup() {
  Serial.begin(115200);
  delay(500);

  // I2C: SDA = D2 (GPIO4), SCL = D1 (GPIO5) — стандартные пины NodeMCU/Wemos
  Wire.begin(D2, D1);

  // У BME280 адрес бывает 0x76 или 0x77 — пробуем оба
  if (!bme.begin(0x76) && !bme.begin(0x77)) {
    Serial.println("BME280 не найден! Проверьте провода (VIN->3V3, GND->GND, SDA->D2, SCL->D1).");
    while (true) delay(1000);
  }
  Serial.println("BME280 найден");
  connectWifi();
}

void sendData(float t, float h, float p_mmHg) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWifi();
  }

  String body = "{\"key\":\"" + String(API_KEY) + "\",\"temp\":" + String(t, 1) +
                ",\"hum\":" + String(h, 1) + ",\"pressure\":" + String(p_mmHg, 1) + "}";

  HTTPClient http;
  int code;
  if (String(SERVER_URL).startsWith("https")) {
    WiFiClientSecure client;
    client.setInsecure();  // для учебного проекта: без проверки сертификата
    http.begin(client, SERVER_URL);
    http.addHeader("Content-Type", "application/json");
    code = http.POST(body);
  } else {
    WiFiClient client;
    http.begin(client, SERVER_URL);
    http.addHeader("Content-Type", "application/json");
    code = http.POST(body);
  }
  Serial.printf("POST -> код %d\n", code);
  http.end();
}

void loop() {
  if (millis() - lastSend >= SEND_EVERY_MS || lastSend == 0) {
    lastSend = millis();

    float t = bme.readTemperature();           // °C
    float h = bme.readHumidity();              // %
    float p = bme.readPressure() / 100.0F * 0.75006F;  // гПа -> мм рт. ст.

    if (isnan(t) || isnan(h)) {
      Serial.println("Ошибка чтения датчика");
    } else {
      Serial.printf("T=%.1f  H=%.1f  P=%.1f\n", t, h, p);
      sendData(t, h, p);
    }
  }
}
