#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
medir_latencia.py - mede os tempos de resposta do protótipo via MQTT (A4)

O que é medido (4 medições por dispositivo):
  * Atuadores (LED e buzzer): tempo entre o ENVIO do comando e a CONFIRMAÇÃO do atuador.
      O PC publica "ON" em BASE/cmd/<atuador>; o ESP32 aciona o atuador e publica a confirmação
      em BASE/ack/<atuador>. Mede-se o tempo de ida e volta (RTT) no relógio do PC.
  * Sensores (frequência cardíaca e temperatura): tempo entre a LEITURA do sensor e o retorno da
      mensagem publicada pelo broker. O ESP32 mede o próprio tempo de ida e volta (ele assina os
      tópicos que publica) e informa em BASE/metricas, no formato "nome,ms".

Como o tempo de ida e volta inclui os dois sentidos, a coluna "estimado (ms)" mostra RTT/2 como
aproximação do tempo em um único sentido. Explique essa definição no artigo.

Uso:
  1) Inicie a simulação no Wokwi e espere "conectado" no Monitor Serial.
  2) pip install paho-mqtt matplotlib
  3) python medir_latencia.py
"""
import csv
import statistics
import threading
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import paho.mqtt.client as mqtt

HOST = "broker.hivemq.com"
PORTA = 1883
BASE = "mackiot_fspj/saude/paciente/01"   # deve ser igual ao BASE do sketch.ino
N = 4                                      # medições por sensor/atuador (exigido pelo professor)
TIMEOUT_S = 40

T_CMD = {"led": f"{BASE}/cmd/led", "buzzer": f"{BASE}/cmd/buzzer"}
T_ACK = {f"{BASE}/ack/led": "led", f"{BASE}/ack/buzzer": "buzzer"}
T_METRICAS = f"{BASE}/metricas"

cond = threading.Condition()
acks = {}        # (atuador, "ON"/"OFF") -> instante de chegada (perf_counter)
metricas = {}    # "bpm"/"temperatura" -> lista de RTT (ms) medidos pelo ESP32


def novo_cliente():
    cid = f"medidor-fspj-{int(time.time())}"
    try:                                    # paho-mqtt 2.x
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
    except AttributeError:                  # paho-mqtt 1.x
        return mqtt.Client(client_id=cid)


def on_connect(cli, userdata, flags, rc, *args):
    cli.subscribe([(t, 0) for t in T_ACK] + [(T_METRICAS, 0)])


def on_message(cli, userdata, msg):
    chegada = time.perf_counter()
    texto = msg.payload.decode(errors="ignore").strip()
    with cond:
        if msg.topic in T_ACK:
            acks[(T_ACK[msg.topic], texto.upper())] = chegada
        elif msg.topic == T_METRICAS:
            nome, _, valor = texto.partition(",")
            try:
                metricas.setdefault(nome, []).append(float(valor))
            except ValueError:
                pass
        cond.notify_all()


def esperar(predicado, timeout=TIMEOUT_S):
    with cond:
        return cond.wait_for(predicado, timeout)


def medir_atuador(cli, atuador):
    valores = []
    for i in range(1, N + 1):
        with cond:
            acks.pop((atuador, "ON"), None)
            acks.pop((atuador, "OFF"), None)
        t0 = time.perf_counter()
        cli.publish(T_CMD[atuador], "ON")
        if not esperar(lambda: (atuador, "ON") in acks):
            print(f"  [!] sem confirmação do {atuador} na medição {i} (a simulação está rodando?)")
            continue
        with cond:
            rtt = (acks[(atuador, "ON")] - t0) * 1000
        valores.append(rtt)
        print(f"  {atuador} medição {i}: {rtt:.0f} ms")
        cli.publish(T_CMD[atuador], "OFF")      # volta ao estado inicial
        esperar(lambda: (atuador, "OFF") in acks)
        time.sleep(1.5)
    return valores


def main():
    cli = novo_cliente()
    cli.on_connect = on_connect
    cli.on_message = on_message
    cli.connect(HOST, PORTA, keepalive=30)
    cli.loop_start()
    time.sleep(2)   # tempo para assinar os tópicos

    resultados = {}
    print("Medindo atuadores (comando -> confirmação)...")
    for atuador in ("led", "buzzer"):
        resultados[atuador] = medir_atuador(cli, atuador)

    print("Aguardando medições dos sensores (o ESP32 publica uma a cada 5 s)...")
    esperar(lambda: all(len(metricas.get(s, [])) >= N for s in ("bpm", "temperatura")), 90)
    with cond:
        for s in ("bpm", "temperatura"):
            resultados[s] = metricas.get(s, [])[:N]
            for i, v in enumerate(resultados[s], 1):
                print(f"  {s} medição {i}: {v:.0f} ms")
    cli.loop_stop()
    cli.disconnect()

    nomes = {"bpm": "Frequência cardíaca (sensor)", "temperatura": "Temperatura DS18B20 (sensor)",
             "led": "LED (atuador)", "buzzer": "Buzzer (atuador)"}
    ordem = ["bpm", "temperatura", "led", "buzzer"]

    # ---- CSV
    with open("resultados_latencia.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["num_medida", "sensor_atuador", "tempo_ida_e_volta_ms", "estimado_um_sentido_ms"])
        for k in ordem:
            for i, v in enumerate(resultados.get(k, []), 1):
                w.writerow([i, nomes[k], round(v, 1), round(v / 2, 1)])

    # ---- Tabela em texto (para colar no artigo)
    print("\n| Núm. medida | Sensor/atuador | Tempo de resposta (RTT, ms) |")
    print("|---|---|---|")
    medias = {}
    for k in ordem:
        vs = resultados.get(k, [])
        for i, v in enumerate(vs, 1):
            print(f"| {i} | {nomes[k]} | {v:.0f} |")
        if vs:
            medias[k] = statistics.mean(vs)
            print(f"| média | {nomes[k]} | {medias[k]:.0f} |")

    # ---- Gráficos
    plt.figure(figsize=(7, 4))
    for k in ordem:
        vs = resultados.get(k, [])
        if vs:
            plt.plot(range(1, len(vs) + 1), vs, marker="o", label=nomes[k])
    plt.xlabel("Número da medição")
    plt.ylabel("Tempo de resposta - RTT (ms)")
    plt.xticks(range(1, N + 1))
    plt.grid(alpha=0.3)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("grafico_medicoes.png", dpi=200)
    plt.close()

    plt.figure(figsize=(7, 4))
    ks = [k for k in ordem if k in medias]
    barras = plt.bar([nomes[k].split(" (")[0] for k in ks], [medias[k] for k in ks])
    for b, k in zip(barras, ks):
        plt.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{medias[k]:.0f}",
                 ha="center", va="bottom", fontsize=9)
    plt.ylabel("Tempo médio de resposta - RTT (ms)")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig("grafico_medias.png", dpi=200)
    plt.close()

    print("\nArquivos gerados: resultados_latencia.csv, grafico_medicoes.png, grafico_medias.png")


if __name__ == "__main__":
    main()
