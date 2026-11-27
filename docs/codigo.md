# Documentação do código

## Firmware — `wokwi/sketch.ino`

Linguagem C/C++ com o framework Arduino para ESP32, executado no editor do Wokwi.

**Bibliotecas** (`wokwi/libraries.txt`): `PubSubClient` (cliente MQTT), `OneWire` e `DallasTemperature` (sensor DS18B20). `WiFi.h` faz parte do núcleo Arduino-ESP32.

### Constantes de configuração

| Constante | Valor | Significado |
|---|---|---|
| `WIFI_SSID`, `WIFI_CANAL` | `Wokwi-GUEST`, 6 | rede Wi-Fi virtual do Wokwi |
| `MQTT_HOST`, `MQTT_PORTA` | `broker.hivemq.com`, 1883 | broker MQTT |
| `BASE` | `mackiot_fspj/saude/paciente/01` | prefixo dos tópicos |
| `PIN_DS18B20`, `PIN_POT`, `PIN_BUZZER`, `PIN_LED` | 4, 34, 23, 19 | pinos (ver `docs/hardware.md`) |
| `BPM_MIN`, `BPM_MAX`, `TEMP_MAX` | 50, 120, 38,0 | limiares de alerta (ilustrativos) |
| `PERIODO_MS` | 5000 | intervalo entre ciclos de medição |
| `TEMPO_CONVERSAO_MS` | 800 | espera pela conversão do DS18B20 (12 bits: até 750 ms) |

### Funções

| Função | O que faz |
|---|---|
| `setup()` | Configura pinos, buzzer e DS18B20 (12 bits, leitura assíncrona), conecta ao Wi-Fi e configura o cliente MQTT. |
| `loop()` | Reconecta ao broker se necessário, processa mensagens (`mqtt.loop()`), atualiza o buzzer e dispara as etapas do ciclo de medição. |
| `conectaWifi()` | Conecta à rede `Wokwi-GUEST` e imprime o IP. |
| `conectaMqtt()` | Conecta ao broker (nova tentativa a cada 3 s), assina `cmd/led`, `cmd/buzzer`, `bpm` e `temperatura` e publica `status = online`. |
| `iniciaCiclo()` | Lê o potenciômetro, publica `bpm` e pede a conversão do DS18B20 (sem travar o laço). |
| `finalizaTemperatura()` | Lê a temperatura convertida, publica `temperatura` e chama `avaliaAlerta()`. |
| `leBpm()` | Converte a leitura do ADC (0–4095) em 40–180 bpm. |
| `avaliaAlerta()` | Define se o estado é crítico; se mudou, aciona LED e buzzer. Publica `alerta` (`1`/`0`). |
| `defineLed(bool)` / `defineBuzzer(bool)` | Mudam o estado do atuador e publicam a confirmação em `ack/...`. |
| `atualizaBuzzer()` | Gera o bipe intermitente (200 ms ligado / 300 ms desligado) enquanto o buzzer está ativo. |
| `buzzerInicia()` / `buzzerTom(freq)` | Geram o tom pelo LEDC; tratam a diferença de API entre os núcleos Arduino-ESP32 2.x e 3.x. |
| `aoReceber(...)` | Callback MQTT: executa comandos `cmd/...` e calcula o RTT quando o eco de `bpm`/`temperatura` retorna. |
| `publicaMetrica(nome, ms)` | Publica o RTT medido em `metricas` e no Monitor Serial. |

Fluxogramas: [`fluxograma_firmware.png`](../diagramas/fluxograma_firmware.png) e [`fluxograma_recepcao.png`](../diagramas/fluxograma_recepcao.png).

### Saída no Monitor Serial

Linhas com os prefixos `[SENSOR]`, `[ATUADOR]`, `[ALERTA]` e `[METRICA]`, usadas também como evidência nos testes (ver `capturas/`).

## Scripts de apoio (Python 3)

| Arquivo | Função | Dependências |
|---|---|---|
| `medicao/medir_latencia.py` | Mede 4 vezes o RTT de cada atuador (comando → confirmação) e coleta 4 medições de cada sensor publicadas em `metricas`. Gera `resultados_latencia.csv` e imprime a tabela. | `paho-mqtt`, `matplotlib` |
| `medicao/gerar_graficos.py` | Lê o CSV e gera `grafico_medicoes.png` e `grafico_medias.png`. | `matplotlib` |
| `diagramas/gerar_diagramas.py` | Gera os fluxogramas e o diagrama de arquitetura. | `matplotlib` |
| `diagramas/gerar_montagem.py` | Gera o diagrama de montagem (ligações). | `matplotlib` |

Instalação: `pip install paho-mqtt matplotlib`.
