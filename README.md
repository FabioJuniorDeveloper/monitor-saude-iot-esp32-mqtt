# Sistema de Monitoramento de Saúde com IoT (ESP32 + MQTT)

Protótipo **simulado no Wokwi** que lê **frequência cardíaca** e **temperatura corporal**, publica os dados pela internet com o protocolo **MQTT** e aciona um **LED** e um **buzzer** quando os valores saem da faixa definida. Os dois atuadores também podem ser comandados remotamente por MQTT.

Projeto final da disciplina *Objetos Inteligentes Conectados* — Faculdade de Computação e Informática, Universidade Presbiteriana Mackenzie (2026). Alinhado à **ODS 3 – Saúde e Bem-Estar**.

> **Aviso:** projeto educacional. Usa apenas dados simulados e **não substitui equipamento clínico**.

## Como funciona

1. O ESP32 conecta-se ao Wi-Fi (rede virtual do Wokwi) e ao broker MQTT público `broker.hivemq.com` (porta 1883).
2. A cada 5 segundos ele lê a frequência cardíaca (potenciômetro, 40 a 180 bpm) e a temperatura (sensor DS18B20) e publica os valores em tópicos MQTT.
3. Se a frequência sair de **50 a 120 bpm** ou a temperatura passar de **38,0 °C**, o LED e o buzzer são acionados e o tópico `alerta` passa a valer `1`. Quando os valores voltam ao normal, tudo é desligado e o alerta volta a `0`.
4. O ESP32 assina os tópicos `cmd/led` e `cmd/buzzer`. Ao receber `ON` ou `OFF`, aciona o atuador e publica a confirmação em `ack/led` ou `ack/buzzer`.
5. O ESP32 também mede o próprio tempo de ida e volta (RTT) das mensagens dos sensores e o publica em `metricas`.

![Arquitetura de comunicação](diagramas/arquitetura_mqtt.png)

## Estrutura do repositório

```
wokwi/        projeto do Wokwi: sketch.ino (firmware), diagram.json (circuito), libraries.txt
medicao/      script de medição dos tempos, gerador de gráficos, resultados (CSV e gráficos)
diagramas/    diagrama de montagem, arquitetura, fluxogramas e os scripts que os geram
capturas/     capturas de tela da simulação e do cliente MQTT
docs/         documentação: hardware, protocolo MQTT e código
```

## Hardware (simulado)

| Componente | Função | Pino do ESP32 |
|---|---|---|
| ESP32 DevKit C V4 | Microcontrolador com Wi-Fi integrado | — |
| Sensor DS18B20 (+ pull-up de 4,7 kΩ) | Temperatura (1-Wire) | GPIO4 |
| Potenciômetro | Emula a frequência cardíaca do MAX30102 | GPIO34 |
| LED vermelho (+ resistor de 220 Ω) | Alerta visual | GPIO19 |
| Buzzer piezoelétrico | Alerta sonoro | GPIO23 |

O sensor **MAX30102** (frequência cardíaca por I²C) é o previsto para uma implementação física, mas **não consta na lista oficial de hardware suportado pelo Wokwi**; por isso, na simulação, o potenciômetro o substitui. Detalhes e fontes em [`docs/hardware.md`](docs/hardware.md).

![Montagem](diagramas/montagem_esp32.png)

## Como reproduzir

**1. Simulação**
1. Acesse [wokwi.com](https://wokwi.com) e crie um projeto **ESP32** (Arduino).
2. Substitua o conteúdo das abas `sketch.ino`, `diagram.json` e `libraries.txt` pelos arquivos da pasta [`wokwi/`](wokwi/).
3. Clique em ▶. O Monitor Serial deve mostrar `conectado!` para o Wi-Fi e para o broker, e uma leitura a cada 5 s.

> O broker público é compartilhado. Se quiser evitar mensagens de outras pessoas, troque o prefixo `mackiot_fspj/saude/paciente/01` (constante `BASE` em `sketch.ino` e em `medicao/medir_latencia.py`).

**2. Ver as mensagens e enviar comandos** — use qualquer cliente MQTT (por exemplo, o cliente web da HiveMQ): conecte em `broker.hivemq.com`, assine `mackiot_fspj/saude/paciente/01/#` e publique `ON` ou `OFF` em `.../cmd/led` e `.../cmd/buzzer`.

**3. Medir os tempos de resposta** (Python 3 instalado)
```
pip install paho-mqtt matplotlib
cd medicao
python medir_latencia.py      # com a simulação rodando; gera resultados_latencia.csv
python gerar_graficos.py      # gera os gráficos a partir do CSV
```

## Protocolo MQTT (resumo)

Prefixo de todos os tópicos: `mackiot_fspj/saude/paciente/01/`

| Tópico | Sentido | Conteúdo |
|---|---|---|
| `bpm` | ESP32 → broker | frequência cardíaca (inteiro) |
| `temperatura` | ESP32 → broker | temperatura em °C (uma casa decimal) |
| `alerta` | ESP32 → broker | `1` crítico, `0` normal |
| `cmd/led`, `cmd/buzzer` | broker → ESP32 | `ON` ou `OFF` |
| `ack/led`, `ack/buzzer` | ESP32 → broker | `ON` ou `OFF` (confirmação) |
| `metricas` | ESP32 → broker | `nome,ms` (RTT medido pelo ESP32) |
| `status` | ESP32 → broker | `online` ao conectar |

Documentação completa em [`docs/protocolo-mqtt.md`](docs/protocolo-mqtt.md). Fluxogramas: [`diagramas/fluxograma_firmware.png`](diagramas/fluxograma_firmware.png) e [`diagramas/fluxograma_recepcao.png`](diagramas/fluxograma_recepcao.png). Código: [`docs/codigo.md`](docs/codigo.md).

## Resultados das medições

Quatro medições por sensor e por atuador, feitas em 27/11/2026 com a simulação no Wokwi e o broker público HiveMQ. Valores em **milissegundos**; arquivo completo em [`medicao/resultados_latencia.csv`](medicao/resultados_latencia.csv).

| Sensor/atuador | Medições (ms) | Média (ms) | Desvio-padrão (ms) |
|---|---|---|---|
| Frequência cardíaca (sensor) | 295; 467; 288; 325 | 343,8 | 83,7 |
| Temperatura DS18B20 (sensor) | 513; 445; 486; 491 | 483,8 | 28,4 |
| LED (atuador) | 543,1; 550,3; 596,3; 689,1 | 594,7 | 67,2 |
| Buzzer (atuador) | 554,4; 751,4; 555,5; 600,9 | 615,6 | 93,1 |

**Como foram medidos:** são tempos de **ida e volta (RTT)**.
- *Atuadores:* o script publica `ON` em `cmd/<atuador>` e mede, no relógio do computador, o tempo até a confirmação em `ack/<atuador>`.
- *Sensores:* o ESP32 assina os tópicos que ele mesmo publica e mede o tempo entre a publicação e o retorno da mensagem pelo broker.

Os valores refletem o simulador, a conexão de internet e o broker público usados, e **não representam o desempenho de um dispositivo físico**. Com apenas 4 medições, a variação é grande e as diferenças entre dispositivos não devem ser interpretadas como definitivas.

![Médias](medicao/grafico_medias.png)

## Limitações conhecidas

- Os sensores são simulados; o MAX30102 é emulado por um potenciômetro.
- O broker público não usa autenticação nem criptografia (porta 1883): use apenas dados simulados. Uma aplicação real exigiria autenticação e TLS.
- Os limiares de alerta (50–120 bpm; 38,0 °C) são **valores ilustrativos**, sem finalidade diagnóstica.
- Durante os testes a conexão com o broker público caiu ocasionalmente; o firmware reconecta sozinho.

## Autor

Fabio da Silva Pereira Junior — Universidade Presbiteriana Mackenzie, 2026.
