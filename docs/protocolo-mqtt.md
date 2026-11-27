# Interfaces, protocolos e comunicação

## Visão geral

O ESP32 (simulado no Wokwi) usa o **Wi-Fi integrado** para acessar a internet e fala com um **broker MQTT público** por **TCP/IP**. Outros clientes MQTT (navegador, script Python) falam com o mesmo broker.

![Arquitetura](../diagramas/arquitetura_mqtt.png)

| Item | Valor |
|---|---|
| Rede Wi-Fi (simulada) | `Wokwi-GUEST` (aberta), canal 6, com acesso à internet |
| Broker | `broker.hivemq.com` (HiveMQ, público e compartilhado) |
| Porta | 1883 (TCP, **sem criptografia**) |
| Biblioteca no ESP32 | PubSubClient |
| Identificador do cliente | `esp32-fspj-<hexadecimal>`, gerado a cada conexão |
| Keep-alive | 30 s |
| QoS das publicações | 0 |

## Tópicos

Prefixo de todos os tópicos: `mackiot_fspj/saude/paciente/01/` (constante `BASE` no firmware).

| Tópico | Sentido | Payload | Quando |
|---|---|---|---|
| `bpm` | ESP32 → broker | inteiro, ex.: `91` | a cada 5 s |
| `temperatura` | ESP32 → broker | °C com uma casa, ex.: `36.5` | a cada 5 s (após a conversão do DS18B20) |
| `alerta` | ESP32 → broker | `1` crítico / `0` normal | a cada ciclo, após avaliar os limiares |
| `status` | ESP32 → broker | `online` | ao conectar ao broker |
| `cmd/led` | cliente → ESP32 | `ON` / `OFF` (também `1`) | quando o usuário envia um comando |
| `cmd/buzzer` | cliente → ESP32 | `ON` / `OFF` (também `1`) | idem |
| `ack/led` | ESP32 → broker | `ON` / `OFF` | logo após o LED mudar de estado |
| `ack/buzzer` | ESP32 → broker | `ON` / `OFF` | logo após o buzzer mudar de estado |
| `metricas` | ESP32 → broker | `nome,ms`, ex.: `bpm,295` | quando o eco de `bpm` ou `temperatura` retorna |

O ESP32 assina `cmd/led`, `cmd/buzzer`, `bpm` e `temperatura` (estes dois apenas para medir o tempo de ida e volta).

## Troca de mensagens

**Sensores → plataforma.** A cada 5 s o firmware lê o potenciômetro, publica `bpm` e pede a conversão do DS18B20; ao fim da conversão publica `temperatura`, avalia os limiares e publica `alerta`.

**Comando → atuador.** Um cliente publica `ON`/`OFF` em `cmd/led` ou `cmd/buzzer`. O callback do ESP32 aciona o atuador e publica a confirmação em `ack/...`.

**Alerta automático.** Quando o estado crítico muda, o firmware liga ou desliga LED e buzzer e publica as confirmações `ack/...` (mesmo mecanismo dos comandos).

Fluxogramas: [`fluxograma_firmware.png`](../diagramas/fluxograma_firmware.png) e [`fluxograma_recepcao.png`](../diagramas/fluxograma_recepcao.png).

## Medição dos tempos de resposta

Os tempos são de **ida e volta (RTT)**:

- **Sensores:** como o ESP32 assina os tópicos que publica, ele recebe o próprio `bpm`/`temperatura` de volta do broker. O RTT é `t_retorno − t_publicação`, em milissegundos, medido com `millis()` no próprio ESP32 e publicado em `metricas`.
- **Atuadores:** o script `medicao/medir_latencia.py` publica `ON` e mede, no relógio do computador, o tempo até chegar a confirmação em `ack/<atuador>`. O valor inclui o envio do comando, o processamento e o envio da confirmação.

Uma estimativa do tempo em um único sentido é RTT/2 (coluna `estimado_um_sentido_ms` do CSV).

## Segurança

O broker público é compartilhado, não exige cadastro e a porta 1883 não usa criptografia: qualquer cliente pode assinar os mesmos tópicos. Por isso o projeto usa **apenas dados simulados** e um prefixo de tópico próprio. Uma aplicação real exigiria autenticação, controle de acesso e TLS.

## Fontes

- HiveMQ — broker público gratuito: https://www.hivemq.com/mqtt/free-mqtt-broker/
- Wokwi — Wi-Fi do ESP32: https://docs.wokwi.com/guides/esp32-wifi
- Lista de brokers públicos (mqtt.org): https://github.com/mqtt/mqtt.org/wiki/public_brokers
