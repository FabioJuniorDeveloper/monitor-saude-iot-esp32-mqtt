/*
  Sistema de Monitoramento de Saúde com IoT (ESP32 + MQTT) - simulação no Wokwi
  Autor: Fabio da Silva Pereira Junior - Universidade Presbiteriana Mackenzie

  Sensores : DS18B20 (temperatura) e potenciômetro (emula a frequência cardíaca do MAX30102)
  Atuadores: LED e buzzer
  Rede     : Wi-Fi do ESP32 (rede virtual "Wokwi-GUEST") + protocolo MQTT
  Broker   : broker.hivemq.com, porta 1883 (público, sem criptografia: usar apenas dados simulados)

  Tópicos (publicados pelo ESP32):
    BASE/bpm, BASE/temperatura, BASE/alerta (1 = alerta, 0 = normal), BASE/status,
    BASE/ack/led, BASE/ack/buzzer (confirmação de que o atuador mudou de estado),
    BASE/metricas (tempos de resposta medidos pelo próprio ESP32)
  Tópicos (assinados pelo ESP32):
    BASE/cmd/led, BASE/cmd/buzzer   -> payload "ON" ou "OFF"
    BASE/bpm, BASE/temperatura      -> eco das próprias mensagens, usado para medir o tempo de ida e volta
*/

#include <WiFi.h>
#include <PubSubClient.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// ------------------------------------------------------------------ Configuração
const char*    WIFI_SSID  = "Wokwi-GUEST";   // rede Wi-Fi virtual do Wokwi (aberta)
const char*    WIFI_SENHA = "";
const int      WIFI_CANAL = 6;               // informar o canal acelera a conexão no Wokwi

const char*    MQTT_HOST  = "broker.hivemq.com";
const uint16_t MQTT_PORTA = 1883;

// Prefixo único: broker público é compartilhado; troque para evitar mensagens de outras pessoas.
#define BASE "mackiot_fspj/saude/paciente/01"
const char* T_BPM      = BASE "/bpm";
const char* T_TEMP     = BASE "/temperatura";
const char* T_ALERTA   = BASE "/alerta";
const char* T_STATUS   = BASE "/status";
const char* T_CMD_LED  = BASE "/cmd/led";
const char* T_CMD_BUZ  = BASE "/cmd/buzzer";
const char* T_ACK_LED  = BASE "/ack/led";
const char* T_ACK_BUZ  = BASE "/ack/buzzer";
const char* T_METRICAS = BASE "/metricas";

// Pinos (conforme a tabela de ligações do artigo
const int PIN_DS18B20 = 4;    // 1-Wire (com pull-up de 4,7 kOhm para 3V3)
const int PIN_POT     = 34;   // entrada analógica (ADC1) - emula o MAX30102
const int PIN_BUZZER  = 23;
const int PIN_LED     = 19;   // LED com resistor de 220 Ohm em série

// Limiares de alerta (valores ilustrativos - tabela de limiares do artigo)
const int   BPM_MIN  = 50;
const int   BPM_MAX  = 120;
const float TEMP_MAX = 38.0;

const unsigned long PERIODO_MS         = 5000;  // ciclo de medição
const unsigned long TEMPO_CONVERSAO_MS = 800;   // DS18B20 a 12 bits: conversão de até 750 ms

// ------------------------------------------------------------------ Objetos e estado
WiFiClient        wifiClient;
PubSubClient      mqtt(wifiClient);
OneWire           oneWire(PIN_DS18B20);
DallasTemperature ds18b20(&oneWire);

bool  ledLigado = false, buzzerLigado = false, alertaAtivo = false, tomLigado = false;
int   bpmAtual  = 0;
float tempAtual = NAN;

unsigned long tCiclo = 0, tTempPedida = 0;
bool aguardandoTemp = false;

// Medição do tempo de ida e volta (sensor -> broker -> ESP32)
unsigned long tPubBpm = 0, tPubTemp = 0;
bool aguardaEcoBpm = false, aguardaEcoTemp = false;

// ------------------------------------------------------------------ Buzzer
// O núcleo Arduino-ESP32 3.x e o 2.x usam APIs diferentes para gerar tom (LEDC).
void buzzerInicia() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_BUZZER, 2000, 8);
#else
  ledcSetup(0, 2000, 8);
  ledcAttachPin(PIN_BUZZER, 0);
#endif
}

void buzzerTom(int frequencia) {   // frequencia = 0 desliga o som
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWriteTone(PIN_BUZZER, frequencia);
#else
  ledcWriteTone(0, frequencia);
#endif
}

// Bipe intermitente (200 ms ligado / 300 ms desligado) enquanto o buzzer estiver ativo
void atualizaBuzzer() {
  static unsigned long tTroca = 0;
  if (!buzzerLigado) {
    if (tomLigado) { buzzerTom(0); tomLigado = false; }
    return;
  }
  unsigned long agora = millis();
  if (agora - tTroca >= (tomLigado ? 200UL : 300UL)) {
    tTroca = agora;
    tomLigado = !tomLigado;
    buzzerTom(tomLigado ? 1000 : 0);
  }
}

// ------------------------------------------------------------------ Atuadores
// Cada mudança de estado é confirmada por MQTT (tópico ack) logo após a ação.
void defineLed(bool ligar) {
  ledLigado = ligar;
  digitalWrite(PIN_LED, ligar ? HIGH : LOW);
  if (mqtt.connected()) mqtt.publish(T_ACK_LED, ligar ? "ON" : "OFF");
  Serial.printf("[ATUADOR] LED %s\n", ligar ? "ON" : "OFF");
}

void defineBuzzer(bool ligar) {
  buzzerLigado = ligar;
  if (!ligar) { buzzerTom(0); tomLigado = false; }
  if (mqtt.connected()) mqtt.publish(T_ACK_BUZ, ligar ? "ON" : "OFF");
  Serial.printf("[ATUADOR] Buzzer %s\n", ligar ? "ON" : "OFF");
}

// ------------------------------------------------------------------ Métricas
void publicaMetrica(const char* nome, unsigned long ms) {
  char buf[48];
  snprintf(buf, sizeof(buf), "%s,%lu", nome, ms);
  mqtt.publish(T_METRICAS, buf);
  Serial.printf("[METRICA] tempo de ida e volta (%s) = %lu ms\n", nome, ms);
}

// ------------------------------------------------------------------ Recepção MQTT
void aoReceber(char* topico, byte* carga, unsigned int tamanho) {
  unsigned long agora = millis();
  String msg;
  for (unsigned int i = 0; i < tamanho; i++) msg += (char)carga[i];
  msg.trim();
  msg.toUpperCase();
  String t = String(topico);

  if (t == T_CMD_LED) {
    defineLed(msg == "ON" || msg == "1");
  } else if (t == T_CMD_BUZ) {
    defineBuzzer(msg == "ON" || msg == "1");
  } else if (t == T_BPM && aguardaEcoBpm) {
    aguardaEcoBpm = false;
    publicaMetrica("bpm", agora - tPubBpm);
  } else if (t == T_TEMP && aguardaEcoTemp) {
    aguardaEcoTemp = false;
    publicaMetrica("temperatura", agora - tPubTemp);
  }
}

// ------------------------------------------------------------------ Sensores
int leBpm() {
  int bruto = analogRead(PIN_POT);          // 0..4095
  return map(bruto, 0, 4095, 40, 180);      // bpm simulado
}

void avaliaAlerta() {
  bool critico = (bpmAtual < BPM_MIN) || (bpmAtual > BPM_MAX) || (tempAtual > TEMP_MAX);
  if (critico != alertaAtivo) {             // age apenas quando o estado de alerta muda
    alertaAtivo = critico;
    defineLed(critico);
    defineBuzzer(critico);
    Serial.println(critico ? "[ALERTA] valores criticos" : "[ALERTA] valores normais");
  }
  mqtt.publish(T_ALERTA, alertaAtivo ? "1" : "0");
}

// Passo 1 do ciclo: lê a frequência cardíaca, publica e pede a conversão de temperatura
void iniciaCiclo() {
  bpmAtual = leBpm();
  char buf[16];
  snprintf(buf, sizeof(buf), "%d", bpmAtual);
  tPubBpm = millis();
  aguardaEcoBpm = true;
  mqtt.publish(T_BPM, buf);
  Serial.printf("[SENSOR] Frequencia cardiaca = %d bpm\n", bpmAtual);

  ds18b20.requestTemperatures();            // assíncrono: não trava o loop MQTT
  tTempPedida = millis();
  aguardandoTemp = true;
}

// Passo 2 do ciclo: lê a temperatura convertida, publica e avalia o alerta
void finalizaTemperatura() {
  aguardandoTemp = false;
  float t = ds18b20.getTempCByIndex(0);
  if (t == DEVICE_DISCONNECTED_C) {
    Serial.println("[ERRO] DS18B20 nao encontrado");
    return;
  }
  tempAtual = t;
  char buf[16];
  snprintf(buf, sizeof(buf), "%.1f", t);
  tPubTemp = millis();
  aguardaEcoTemp = true;
  mqtt.publish(T_TEMP, buf);
  Serial.printf("[SENSOR] Temperatura = %s C\n", buf);
  avaliaAlerta();
}

// ------------------------------------------------------------------ Conexões
void conectaWifi() {
  Serial.print("Conectando ao Wi-Fi");
  WiFi.begin(WIFI_SSID, WIFI_SENHA, WIFI_CANAL);
  while (WiFi.status() != WL_CONNECTED) {
    delay(100);
    Serial.print(".");
  }
  Serial.print(" conectado! IP: ");
  Serial.println(WiFi.localIP());
}

void conectaMqtt() {
  static unsigned long ultimaTentativa = 0;
  if (ultimaTentativa != 0 && millis() - ultimaTentativa < 3000) return;
  ultimaTentativa = millis();

  String id = "esp32-fspj-" + String((uint32_t)esp_random(), HEX);   // ID único por conexão
  Serial.print("Conectando ao broker MQTT... ");
  if (mqtt.connect(id.c_str())) {
    Serial.println("conectado!");
    mqtt.subscribe(T_CMD_LED);
    mqtt.subscribe(T_CMD_BUZ);
    mqtt.subscribe(T_BPM);      // eco, para medir o tempo de ida e volta
    mqtt.subscribe(T_TEMP);
    mqtt.publish(T_STATUS, "online");
  } else {
    Serial.printf("falhou (rc=%d). Nova tentativa em 3 s\n", mqtt.state());
  }
}

// ------------------------------------------------------------------ Arduino
void setup() {
  Serial.begin(115200);

  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  buzzerInicia();
  buzzerTom(0);

  ds18b20.begin();
  ds18b20.setResolution(12);
  ds18b20.setWaitForConversion(false);

  conectaWifi();
  mqtt.setServer(MQTT_HOST, MQTT_PORTA);
  mqtt.setCallback(aoReceber);
  mqtt.setKeepAlive(30);
  mqtt.setSocketTimeout(5);
}

void loop() {
  if (!mqtt.connected()) conectaMqtt();
  mqtt.loop();
  atualizaBuzzer();

  unsigned long agora = millis();
  if (mqtt.connected() && agora - tCiclo >= PERIODO_MS) {
    tCiclo = agora;
    iniciaCiclo();
  }
  if (aguardandoTemp && agora - tTempPedida >= TEMPO_CONVERSAO_MS) {
    finalizaTemperatura();
  }
  delay(5);   // dá tempo à pilha Wi-Fi (recomendado no Wokwi)
}
