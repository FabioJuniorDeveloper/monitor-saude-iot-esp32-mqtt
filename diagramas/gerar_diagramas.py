#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_diagramas.py - gera os diagramas do artigo (A4)

Saídas (PNG):
  fluxograma_firmware.png   - fluxo principal do firmware (setup + loop)
  fluxograma_recepcao.png   - tratamento das mensagens MQTT recebidas (callback)
  arquitetura_mqtt.png      - arquitetura de comunicação: ESP32 - broker - clientes

Uso: python gerar_diagramas.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

PROC, DEC, TERM, BLOCO = "#eef3f9", "#fff4d6", "#dfeee0", "#f3f6fa"
BORDA, LINHA = "#444444", "#333333"


def novo(w, h, xl, yl):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, xl)
    ax.set_ylim(0, yl)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def proc(ax, cx, cy, w, h, txt, fs=8.5, fc=PROC):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=1.0",
                                fc=fc, ec=BORDA, lw=1.4, zorder=3))
    ax.text(cx, cy, txt, ha="center", va="center", fontsize=fs, zorder=4)


def term(ax, cx, cy, w, h, txt, fs=9):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle=f"round,pad=0,rounding_size={h / 2}",
                                fc=TERM, ec=BORDA, lw=1.4, zorder=3))
    ax.text(cx, cy, txt, ha="center", va="center", fontsize=fs, fontweight="bold", zorder=4)


def dec(ax, cx, cy, w, h, txt, fs=8):
    ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)],
                         closed=True, fc=DEC, ec=BORDA, lw=1.4, zorder=3))
    ax.text(cx, cy, txt, ha="center", va="center", fontsize=fs, zorder=4)


def seta(ax, pts, ponta=True):
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=LINHA, lw=1.4, solid_capstyle="round", zorder=2)
    if ponta:
        ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=2,
                    arrowprops=dict(arrowstyle="-|>", color=LINHA, lw=1.4, shrinkA=0, shrinkB=0))
    else:
        ax.plot([pts[-2][0], pts[-1][0]], [pts[-2][1], pts[-1][1]], color=LINHA, lw=1.4, zorder=2)


def rot(ax, x, y, txt, fs=8, **kw):
    ax.text(x, y, txt, fontsize=fs, fontweight="bold", ha=kw.get("ha", "left"), va="center", zorder=5)


# =============================================================== fluxograma do firmware
def fluxograma_firmware():
    fig, ax = novo(7.2, 13.6, 100, 190)
    X = 50
    term(ax, X, 186, 22, 6, "Início")
    proc(ax, X, 174, 46, 8, "Configura pinos, buzzer e\nsensor DS18B20 (12 bits, assíncrono)")
    proc(ax, X, 162, 46, 7, "Conecta ao Wi-Fi\n(rede virtual Wokwi-GUEST)")
    dec(ax, X, 146, 34, 14, "Conectado ao\nbroker MQTT?")
    proc(ax, 15, 146, 26, 11, "Conecta ao broker,\nassina os tópicos\ne publica 'online'", fs=8)
    proc(ax, X, 126, 46, 8, "Processa mensagens recebidas\n(mqtt.loop - Figura 10)")
    proc(ax, X, 114, 46, 7, "Atualiza o bipe do buzzer\n(200 ms ligado / 300 ms desligado)")
    dec(ax, X, 100, 34, 14, "Passaram\n5 s?")
    proc(ax, X, 83.5, 48, 10, "Lê o potenciômetro (bpm) e publica;\npede a conversão do DS18B20")
    dec(ax, X, 64.5, 34, 14, "Conversão\npronta?")
    proc(ax, X, 51, 46, 7, "Lê a temperatura e publica")
    proc(ax, X, 40, 50, 9, "Avalia: crítico se FC < 50 ou > 120 bpm\nou temperatura > 38,0 °C")
    dec(ax, X, 26, 34, 14, "Estado de\nalerta mudou?")
    proc(ax, 82, 26, 20, 11, "Aciona LED\ne buzzer;\npublica ack", fs=8)
    proc(ax, X, 8, 46, 7, "Publica alerta\n(1 = crítico, 0 = normal)")

    seta(ax, [(X, 183), (X, 178)])
    seta(ax, [(X, 170), (X, 165.5)])
    seta(ax, [(X, 158.5), (X, 153)])
    seta(ax, [(X, 139), (X, 130)])
    rot(ax, X + 2, 135, "Sim")
    seta(ax, [(33, 146), (28, 146)])
    rot(ax, 29.2, 148.3, "Não", fs=7.5)
    seta(ax, [(15, 140.5), (15, 134), (X, 134)])
    seta(ax, [(X, 122), (X, 117.5)])
    seta(ax, [(X, 110.5), (X, 107)])
    seta(ax, [(X, 93), (X, 88.5)])
    rot(ax, X + 2, 91, "Sim")
    # "Não": não volta ao início; segue para a verificação da conversão do DS18B20
    seta(ax, [(67, 100), (86, 100), (86, 75), (X, 75)])
    rot(ax, 69, 102.3, "Não")
    seta(ax, [(X, 78.5), (X, 71.5)], ponta=True)
    seta(ax, [(X, 57.5), (X, 54.5)])
    rot(ax, X + 2, 56.2, "Sim")
    seta(ax, [(67, 64.5), (96, 64.5)], ponta=False)
    rot(ax, 69, 66.8, "Não")
    seta(ax, [(X, 47.5), (X, 44.5)])
    seta(ax, [(X, 35.5), (X, 33)])
    seta(ax, [(67, 26), (72, 26)])
    rot(ax, 67.5, 28.3, "Sim", fs=7.5)
    seta(ax, [(X, 19), (X, 11.5)])
    rot(ax, X + 2, 15, "Não")
    seta(ax, [(82, 20.5), (82, 8), (73, 8)])
    # retorno ao início do laço
    seta(ax, [(X, 4.5), (X, 1.5), (96, 1.5), (96, 146), (67, 146)])
    fig.tight_layout(pad=0.3)
    fig.savefig("fluxograma_firmware.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# =============================================================== fluxograma da recepção
def fluxograma_recepcao():
    fig, ax = novo(9.5, 5.6, 100, 62)
    term(ax, 50, 57, 44, 6, "Mensagem MQTT recebida (callback)", fs=8.5)
    dec(ax, 50, 46, 34, 12, "Qual é o\ntópico?")
    seta(ax, [(50, 54), (50, 52)])
    seta(ax, [(50, 40), (50, 35.5)], ponta=False)
    ax.plot([12.5, 87.5], [35.5, 35.5], color=LINHA, lw=1.4, zorder=2)

    caixas = [
        (12.5, "cmd/led", "Liga ou desliga\no LED (ON/OFF)\ne publica ack/led"),
        (37.5, "cmd/buzzer", "Liga ou desliga\no buzzer (ON/OFF)\ne publica ack/buzzer"),
        (62.5, "bpm ou temperatura\n(eco da própria mensagem)", "Calcula o tempo de\nida e volta e\npublica em /metricas"),
        (87.5, "outro tópico", "Ignora a\nmensagem"),
    ]
    for cx, rotulo, txt in caixas:
        seta(ax, [(cx, 35.5), (cx, 32)])
        ax.text(cx, 37.7, rotulo, ha="center", va="center", fontsize=7.2, style="italic", zorder=5)
        proc(ax, cx, 24, 22, 15, txt, fs=7.6)
        seta(ax, [(cx, 16.5), (cx, 11)], ponta=False)
    ax.plot([12.5, 87.5], [11, 11], color=LINHA, lw=1.4, zorder=2)
    seta(ax, [(50, 11), (50, 8)])
    term(ax, 50, 5, 14, 5.5, "Fim", fs=8.5)
    fig.tight_layout(pad=0.3)
    fig.savefig("fluxograma_recepcao.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# =============================================================== arquitetura MQTT
def bloco(ax, cx, cy, w, h, titulo, linhas, fc=BLOCO):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=BORDA, lw=1.6, zorder=3))
    ax.text(cx, cy + h / 2 - 3.2, titulo, ha="center", va="center", fontsize=9.5, fontweight="bold", zorder=4)
    ax.text(cx, cy - 2, "\n".join(linhas), ha="center", va="center", fontsize=8.2, zorder=4, linespacing=1.5)


def arquitetura():
    fig, ax = novo(13.3, 4.9, 156, 48)
    y = 25
    bloco(ax, 13, y, 22, 26, "Sensores e\natuadores", ["DS18B20", "potenciômetro", "LED", "buzzer"])
    bloco(ax, 50, y, 26, 30, "ESP32 (firmware)", ["Wi-Fi integrado", "802.11 b/g/n", "cliente MQTT", "(biblioteca PubSubClient)"], fc="#e6eefa")
    bloco(ax, 92, y, 26, 26, "Broker MQTT público", ["broker.hivemq.com", "porta 1883", "(sem criptografia)"], fc="#fdf1dc")
    bloco(ax, 140, y, 24, 30, "Clientes MQTT", ["HiveMQ Web Client", "script Python", "(medições)"], fc="#e8f4e8")

    # sensores/atuadores <-> ESP32
    seta(ax, [(24, y + 4), (37, y + 4)])
    seta(ax, [(37, y - 4), (24, y - 4)])
    ax.text(30.5, y + 8.5, "leituras", ha="center", fontsize=7.5)
    ax.text(30.5, y - 8.5, "acionamentos", ha="center", fontsize=7.5)

    # ESP32 <-> broker
    seta(ax, [(63, y + 5), (79, y + 5)])
    seta(ax, [(79, y - 5), (63, y - 5)])
    ax.text(71, y + 11.5, "publica:\nbpm, temperatura, alerta,\nack/*, metricas", ha="center", va="center", fontsize=7.3, linespacing=1.3)
    ax.text(71, y - 10.5, "assina: cmd/led,\ncmd/buzzer", ha="center", va="center", fontsize=7.3, linespacing=1.3)
    ax.text(71, y + 17, "Wi-Fi / Internet (TCP)", ha="center", fontsize=7.6, fontweight="bold", color="#555555")

    # broker <-> clientes
    seta(ax, [(105, y + 5), (128, y + 5)])
    seta(ax, [(128, y - 5), (105, y - 5)])
    ax.text(116.5, y + 11, "entrega as mensagens\n(assinatura .../#)", ha="center", va="center", fontsize=7.3, linespacing=1.3)
    ax.text(116.5, y - 10.5, "publica comandos\n(cmd/led, cmd/buzzer)", ha="center", va="center", fontsize=7.3, linespacing=1.3)

    ax.text(76, 2.2, "Todos os tópicos usam o prefixo  mackiot_fspj/saude/paciente/01/",
            ha="center", fontsize=8.2, style="italic", color="#444444")
    fig.tight_layout(pad=0.3)
    fig.savefig("arquitetura_mqtt.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fluxograma_firmware()
    fluxograma_recepcao()
    arquitetura()
    print("Diagramas gerados: fluxograma_firmware.png, fluxograma_recepcao.png, arquitetura_mqtt.png")
