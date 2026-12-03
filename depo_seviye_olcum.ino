#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "M..";        // WiFi ağ adı
const char* password = "elma.armutt"; // WiFi şifresi
const char* serverName = "https://d550-176-238-130-214.ngrok-free.app/send_data"; // Flask sunucu URL'si + /send_data

// Ultrasonik sensör pinleri
const int trigPin = 5;  // Trigger pin
const int echoPin = 18; // Echo pin

void setup() {
  Serial.begin(115200);

  // Ultrasonik sensör pinlerini ayarlıyoruz
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);

  // Wi-Fi bağlantısı başlatılıyor
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(1000);
    Serial.println("Bağlanıyor...");
  }
  Serial.println("Bağlantı Başarılı");
}

long readDistance() {
  // Ultrasonik sensörden mesafe ölçümü yapıyoruz
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  
  long duration = pulseIn(echoPin, HIGH);
  long distance = (duration / 2) / 29.1;  // cm cinsinden mesafe
  
  // Mesafe kontrolü (geçersiz ölçüm engelleme)
  if (distance <= 0 || distance >= 400) {
    return -1;  // Geçersiz mesafe
  }
  return distance;
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;

    // Mesafeyi ölçüyoruz
    long distance = readDistance();
    
    if (distance == -1) {
      Serial.println("Geçersiz mesafe ölçümü.");
      return;  // Geçersiz mesafe okunduysa işlemi durdur
    }
    
    Serial.print("Ölçülen Mesafe (cm): ");
    Serial.println(distance);

    // HTTP POST isteği gönderimi
    http.begin(serverName);
    http.addHeader("Content-Type", "application/json");

    // JSON formatında veri gönderimi
    String jsonPayload = "{\"distance\": " + String(distance) + "}";  // sensör verisini buraya yaz

    int httpResponseCode = http.POST(jsonPayload);

    if (httpResponseCode > 0) {
      Serial.print("HTTP Yanıt Kodu: ");
      Serial.println(httpResponseCode);
    } else {
      Serial.print("HTTP Hata Kodu: ");
      Serial.println(httpResponseCode);
    }

    http.end();
  } else {
    Serial.println("Wi-Fi Bağlantısı Sağlanamadı.");
  }

  delay(10000); // 10 saniye bekle
}
