#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_montagem.py - diagrama de montagem do protótipo (ESP32 + sensores + atuadores + Wi-Fi/MQTT)
Saída: montagem_esp32.png
Uso  : python gerar_montagem.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

fig, ax = plt.subplots(figsize=(12, 10.3), dpi=200)
ax.set_xlim(0, 100)
ax.set_ylim(0, 86)
ax.set_aspect("equal")
ax.axis("off")

RED, BLK, BLU, ORG, GRN, PUR, PNK = (
    "#d62728", "#222222", "#1f77b4", "#ff7f0e", "#2ca02c", "#7b3fb5", "#c2185b")
LW = 2.4


def wire(pts, color):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=LW, solid_capstyle="round", solid_joinstyle="round", zorder=2)


def dot(x, y, color):
    ax.add_patch(Circle((x, y), 0.55, fc=color, ec=color, zorder=5))


def resistor_h(x0, x1, y, color, label):
    lead = (x1 - x0) * 0.2
    zs, ze = x0 + lead, x1 - lead
    n = 6
    step = (ze - zs) / n
    pts = [(x0, y), (zs, y)]
    for i in range(n):
        pts.append((zs + step * (i + 0.5), y + (0.9 if i % 2 == 0 else -0.9)))
    pts += [(ze, y), (x1, y)]
    wire(pts, color)
    ax.text((x0 + x1) / 2, y + 1.7, label, ha="center", va="bottom", fontsize=9.5)


def resistor_v(x, y0, y1, color, label):
    lead = (y1 - y0) * 0.2
    zs, ze = y0 + lead, y1 - lead
    n = 6
    step = (ze - zs) / n
    pts = [(x, y0), (x, zs)]
    for i in range(n):
        pts.append((x + (0.8 if i % 2 == 0 else -0.8), zs + step * (i + 0.5)))
    pts += [(x, ze), (x, y1)]
    wire(pts, color)
    ax.text(x - 1.6, (y0 + y1) / 2, label, ha="right", va="center", fontsize=9.5)


def comp(x0, y0, w, h, title, sub, fc="#f3f6fa"):
    ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                fc=fc, ec="#555555", lw=2, zorder=3))
    ax.text(x0 + w / 2, y0 + h + 2.2, title, ha="center", va="bottom", fontsize=12, fontweight="bold")
    ax.text(x0 + w / 2, y0 + h + 0.4, sub, ha="center", va="bottom", fontsize=9, color="#444444")


def pin_right_edge(x, y, label, color="#222222"):
    ax.text(x - 1.2, y, label, ha="right", va="center", fontsize=10, zorder=6, color=color)


def pin_left_edge(x, y, label, color="#222222"):
    ax.text(x + 1.2, y, label, ha="left", va="center", fontsize=10, zorder=6, color=color)


# ------------------------------------------------------------------ ESP32
ex0, ey0, ew, eh = 38, 8, 24, 56
ax.add_patch(FancyBboxPatch((ex0, ey0), ew, eh, boxstyle="round,pad=0,rounding_size=1.5",
                            fc="#2b2f36", ec="#111111", lw=2.2, zorder=3))
ax.text(50, ey0 + eh + 2.2, "ESP32 DevKit C V4", ha="center", va="bottom", fontsize=12, fontweight="bold")
ax.text(50, ey0 + eh + 0.4, "microcontrolador + módulo Wi-Fi integrado", ha="center", va="bottom",
        fontsize=9, color="#444444")
ax.text(50, 36, "ESP32\nWi-Fi + BLE", ha="center", va="center", fontsize=13, color="#9aa4b2",
        fontweight="bold", zorder=4)

left_pins = [(58, "3V3"), (54, "GPIO21 (SDA)"), (50, "GPIO22 (SCL)"), (46, "GND"), (21, "GPIO4"), (17, "GND")]
right_pins = [(54, "GPIO23"), (46, "GND"), (24, "GPIO19"), (17, "GND")]
for y, lab in left_pins:
    ax.add_patch(Circle((ex0, y), 0.7, fc="#d4af37", ec="#8a6d12", zorder=4))
    ax.text(ex0 + 1.4, y, lab, ha="left", va="center", fontsize=9.5, color="white", zorder=6)
for y, lab in right_pins:
    ax.add_patch(Circle((ex0 + ew, y), 0.7, fc="#d4af37", ec="#8a6d12", zorder=4))
    ax.text(ex0 + ew - 1.4, y, lab, ha="right", va="center", fontsize=9.5, color="white", zorder=6)

# ---------------------------------------------------------------- MAX30102
comp(4, 38, 16, 24, "MAX30102", "frequência cardíaca (I²C)")
for y, lab in [(58, "VIN"), (54, "SDA"), (50, "SCL"), (46, "GND")]:
    pin_right_edge(20, y, lab)
pin_right_edge(20, 42, "INT (não usado)", color="#888888")

# ---------------------------------------------------------------- DS18B20
comp(4, 12, 16, 17, "DS18B20", "temperatura (1-Wire)")
for y, lab in [(25, "VDD"), (21, "DQ"), (17, "GND")]:
    pin_right_edge(20, y, lab)

# ------------------------------------------------------------------ Buzzer
comp(82, 40, 14, 20, "Buzzer", "piezoelétrico")
pin_left_edge(82, 54, "+")
pin_left_edge(82, 46, "−")

# --------------------------------------------------------------------- LED
comp(82, 12, 14, 18, "LED 5 mm", "alerta visual")
pin_left_edge(82, 24, "A (ânodo)")
pin_left_edge(82, 17, "K (cátodo)")

# ------------------------------------------------------------------- fios
wire([(20, 58), (38, 58)], RED)
wire([(32, 58), (32, 25)], RED)
wire([(20, 25), (32, 25)], RED)
dot(32, 58, RED)
dot(32, 25, RED)
resistor_v(32, 21, 25, RED, "4,7 kΩ")
dot(32, 21, GRN)
wire([(20, 54), (38, 54)], BLU)
wire([(20, 50), (38, 50)], ORG)
wire([(20, 46), (38, 46)], BLK)
wire([(20, 21), (38, 21)], GRN)
wire([(20, 17), (38, 17)], BLK)
wire([(62, 54), (82, 54)], PUR)
wire([(62, 46), (82, 46)], BLK)
wire([(62, 24), (66, 24)], PNK)
resistor_h(66, 76, 24, PNK, "220 Ω")
wire([(76, 24), (82, 24)], PNK)
wire([(62, 17), (82, 17)], BLK)

# ------------------------------------------------- módulo de comunicação (Wi-Fi + MQTT)
ax.add_patch(FancyBboxPatch((27, 74), 46, 9.5, boxstyle="round,pad=0,rounding_size=1.2",
                            fc="#fdf1dc", ec="#555555", lw=2, zorder=3))
ax.text(50, 80.6, "Internet  |  Broker MQTT público", ha="center", va="center",
        fontsize=10.5, fontweight="bold", zorder=4)
ax.text(50, 76.9, "broker.hivemq.com : 1883", ha="center", va="center", fontsize=9, zorder=4)
ax.annotate("", xy=(50, 73.8), xytext=(50, 69.6), zorder=2,
            arrowprops=dict(arrowstyle="<|-|>", color="#555555", lw=2.4, linestyle=(0, (4, 2))))
ax.text(52, 71.7, "Wi-Fi integrado ao ESP32 (MQTT)", ha="left", va="center",
        fontsize=9, style="italic", color="#444444")

# ----------------------------------------------------------------- legenda
items = [("3V3", RED), ("GND", BLK), ("SDA (I²C)", BLU), ("SCL (I²C)", ORG),
         ("DQ (1-Wire)", GRN), ("Buzzer", PUR), ("LED", PNK)]
xs = [4, 16, 28, 43, 58, 76, 90]
for (lab, c), x in zip(items, xs):
    ax.plot([x, x + 4], [5.2, 5.2], color=c, lw=3.2)
    ax.text(x + 5, 5.2, lab, va="center", fontsize=9.5)

ax.text(50, 1.6, "Pinos de GPIO definidos pelo autor. Na simulação (Wokwi), o MAX30102 é "
        "substituído por um potenciômetro ligado ao GPIO34.",
        ha="center", va="center", fontsize=9, style="italic", color="#444444")

fig.savefig("montagem_esp32.png", bbox_inches="tight", pad_inches=0.25, facecolor="white")
print("ok")
