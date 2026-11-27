# Hardware utilizado

> Todo o hardware deste projeto é **simulado** no [Wokwi](https://wokwi.com). Nenhum componente físico foi montado.

## Plataforma de desenvolvimento: ESP32 DevKit C V4

| Característica | Especificação (datasheet do ESP32) |
|---|---|
| Processador | Dual-core Xtensa LX6, 32 bits |
| Clock | até 240 MHz |
| Wi-Fi | 802.11 b/g/n |
| Bluetooth | 4.2 BR/EDR e BLE |
| GPIO | 34 programáveis |
| Tensão de operação | 3,3 V (faixa de 2,3 a 3,6 V) |
| Interfaces | I²C, SPI, UART |

**Por que o ESP32:** o Wi-Fi integrado dispensa módulos externos de conectividade (necessários, por exemplo, em um Arduino Uno), e o próprio ESP32 executa o cliente MQTT. A plataforma foi revisada e mantida.

## Sensores

**DS18B20 — temperatura (simulado nativamente no Wokwi)**
- Termômetro digital com interface 1-Wire (um fio de dados).
- Faixa de −55 °C a +125 °C; precisão de ±0,5 °C entre −10 °C e +85 °C; resolução configurável de 9 a 12 bits (usado em 12 bits, com conversão de até 750 ms).
- No circuito, o fio de dados (DQ) tem um resistor de pull-up de 4,7 kΩ para 3,3 V.
- No Wokwi a temperatura é ajustada com o controle exibido ao clicar no sensor (−55 a 125 °C).

**Potenciômetro — frequência cardíaca (emulação)**
- Ligado ao GPIO34 (entrada do ADC1). A leitura de 12 bits (0 a 4095) é convertida para **40 a 180 bpm**.

**MAX30102 — frequência cardíaca (previsto para implementação física)**
- Sensor óptico de oximetria e frequência cardíaca, comunicação I²C; núcleo em 1,8 V e LEDs em 3,3 V; consumo inferior a 1 mW no modo de frequência cardíaca.
- **Não consta na lista oficial de hardware suportado pelo Wokwi**, por isso o potenciômetro o substitui na simulação. Na montagem prevista (ver `diagramas/montagem_esp32.png`) ele usaria SDA no GPIO21 e SCL no GPIO22.

## Atuadores

| Atuador | Detalhe |
|---|---|
| LED vermelho 5 mm | Ligado ao GPIO19 por um resistor de 220 Ω em série. |
| Buzzer piezoelétrico | Ligado ao GPIO23. O firmware gera um tom de 1000 Hz em bipes intermitentes (200 ms ligado / 300 ms desligado) pelo periférico LEDC. |

## Ligações

| Componente | Pino do componente | Pino do ESP32 |
|---|---|---|
| DS18B20 | VCC | 3V3 |
| DS18B20 | GND | GND |
| DS18B20 | DQ | GPIO4 (pull-up de 4,7 kΩ para 3V3) |
| Potenciômetro | VCC / GND | 3V3 / GND |
| Potenciômetro | SIG | GPIO34 |
| Buzzer | pino 2 (+) | GPIO23 |
| Buzzer | pino 1 (−) | GND |
| LED | ânodo (via 220 Ω) | GPIO19 |
| LED | cátodo | GND |

(MAX30102 previsto: VIN → 3V3, GND → GND, SDA → GPIO21, SCL → GPIO22; pino INT não utilizado.)

## Comunicação

O ESP32 conecta-se pelo Wi-Fi integrado à rede virtual aberta `Wokwi-GUEST` (canal 6), que dá acesso à internet, e usa **TCP/IP** para falar com o broker MQTT. Não há conversão entre interfaces (serial/USB/Firmata): o cliente MQTT roda diretamente no ESP32.

## Fontes

- ESP32 Series Datasheet, versão 5.3 (jul. 2026): https://documentation.espressif.com/esp32_datasheet_en.pdf
- DS18B20 (Maxim Integrated / Analog Devices): https://www.analog.com/en/products/ds18b20.html
- MAX30102 (Maxim Integrated), datasheet 19-7740 Rev. 1: https://www.analog.com/media/en/technical-documentation/data-sheets/MAX30102.pdf
- Wokwi — hardware suportado: https://docs.wokwi.com/getting-started/supported-hardware
- Wokwi — Wi-Fi do ESP32: https://docs.wokwi.com/guides/esp32-wifi
- Wokwi — DS18B20: https://docs.wokwi.com/parts/wokwi-ds18b20
