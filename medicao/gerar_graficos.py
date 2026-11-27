#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_graficos.py - gera os gráficos finais a partir de resultados_latencia.csv

Entrada : resultados_latencia.csv (produzido por medir_latencia.py)
Saída   : grafico_medicoes.png (4 medições de cada sensor/atuador)
          grafico_medias.png  (média e desvio-padrão de cada sensor/atuador)

Uso: python gerar_graficos.py
"""
import csv
import statistics
from collections import OrderedDict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

dados = OrderedDict()
with open("resultados_latencia.csv", encoding="utf-8") as f:
    for linha in csv.DictReader(f):
        dados.setdefault(linha["sensor_atuador"], []).append(float(linha["tempo_ida_e_volta_ms"]))

nomes = list(dados)
eh_atuador = ["atuador" in n for n in nomes]
rotulos = [n.replace(" (", "\n(") for n in nomes]            # quebra o rótulo em duas linhas

# ---------------------------------------------------------------- gráfico 1: medições
fig, ax = plt.subplots(figsize=(7, 4.6))
for n in nomes:
    ax.plot(range(1, len(dados[n]) + 1), dados[n], marker="o", label=n)
ax.set_xlabel("Número da medição")
ax.set_ylabel("Tempo de resposta - RTT (ms)")
ax.set_xticks(range(1, 5))
ax.grid(alpha=0.3)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig("grafico_medicoes.png", dpi=200)
plt.close(fig)

# ---------------------------------------------------------------- gráfico 2: médias
medias = [statistics.mean(dados[n]) for n in nomes]
desvios = [statistics.stdev(dados[n]) for n in nomes]
cores = ["#e07b39" if a else "#2a7ab9" for a in eh_atuador]

fig, ax = plt.subplots(figsize=(7, 4.6))
barras = ax.bar(rotulos, medias, yerr=desvios, capsize=5, color=cores)
for b, m in zip(barras, medias):
    ax.text(b.get_x() + b.get_width() / 2, 12, f"{m:.0f}", ha="center", va="bottom",
            fontsize=10, color="white", fontweight="bold")
ax.set_ylabel("Tempo médio de resposta - RTT (ms)")
ax.grid(axis="y", alpha=0.3)
ax.legend(handles=[Patch(color="#2a7ab9", label="Sensor"), Patch(color="#e07b39", label="Atuador")],
          loc="upper left", fontsize=9)
fig.text(0.5, 0.005, "Barras de erro: desvio-padrão (n = 4 medições por dispositivo)",
         ha="center", fontsize=8, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("grafico_medias.png", dpi=200)
plt.close(fig)

print("Gráficos gerados: grafico_medicoes.png e grafico_medias.png")
