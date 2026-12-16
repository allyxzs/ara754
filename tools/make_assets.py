#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): o teatrinho de
fantoches de dedo do ARA 754 — palco de caixa de papelão, cortina vermelha,
cada rota mock é um fantoche; no GIF eles balançam e o balãozinho mostra
as chamadas do roteiro da demo (incl. o cenário que vira 500)."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460

# (rótulo, cor do feltro) — elenco real da demo
FANTOCHES = [
    ("clientes/{id}", (192, 57, 43)),
    ("clientes", (230, 126, 34)),
    ("POST pedidos", (212, 160, 23)),
    ("estoque/{sku}", (39, 174, 96)),
    ("relatorio", (36, 113, 163)),
    ("manutencao", (142, 90, 168)),
]
FALAS = [
    "GET /mock/clientes/42 -> 200 (40 ms)",
    "POST /mock/pedidos -> 201 (cenario 1/3)",
    "POST /mock/pedidos -> 201 (cenario 2/3)",
    "POST /mock/pedidos -> 500 (cenario 3/3)",
    "GET /mock/manutencao -> 503",
    "GET /mock/nao-existe -> 404",
]


def fonte(tam, negrito=False):
    nome = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito \
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if os.path.exists(nome):
        return ImageFont.truetype(nome, tam)
    return ImageFont.load_default()


def fantoche(d, cx, base, cor, rotulo, sobe=0):
    topo = base - 118 - sobe
    # bracinhos de feltro
    d.ellipse([cx - 52, topo + 66, cx - 24, topo + 84], fill=cor, outline=(60, 35, 20), width=2)
    d.ellipse([cx + 24, topo + 66, cx + 52, topo + 84], fill=cor, outline=(60, 35, 20), width=2)
    # corpo-dedo (luva)
    d.rounded_rectangle([cx - 30, topo, cx + 30, base - sobe], radius=30,
                        fill=cor, outline=(60, 35, 20), width=2)
    # carinha
    for dx in (-13, 13):
        d.ellipse([cx + dx - 5, topo + 30, cx + dx + 5, topo + 44], fill=(43, 26, 18))
        d.ellipse([cx + dx - 2, topo + 32, cx + dx + 1, topo + 35], fill=(255, 255, 255))
    for dx in (-20, 20):
        d.ellipse([cx + dx - 7, topo + 48, cx + dx + 7, topo + 57], fill=(255, 140, 140))
    d.arc([cx - 11, topo + 42, cx + 11, topo + 62], start=15, end=165,
          fill=(43, 26, 18), width=3)
    # plaquinha com a rota
    f = fonte(11, True)
    largura = d.textlength(rotulo, font=f) + 12
    y = base + 6
    d.rounded_rectangle([cx - largura / 2, y, cx + largura / 2, y + 20], radius=3,
                        fill=(255, 246, 223), outline=(154, 113, 63), width=2)
    d.text((cx, y + 10), rotulo, font=f, fill=(91, 58, 30), anchor="mm")


def cena(quadro=11):
    img = Image.new("RGB", (W, H), (239, 227, 203))
    d = ImageDraw.Draw(img)
    for x in range(13, W, 26):  # papel de parede de bolinhas
        for y in range(13, H, 26):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(221, 201, 163))
    d.text((410, 30), "ARA 754 · Mock Server", font=fonte(29, True),
           fill=(74, 47, 24), anchor="mm")
    d.text((410, 58), "APIs falsas fiéis no teatrinho de fantoches de dedo — clique num fantoche, ele chama /mock/...",
           font=fonte(14), fill=(122, 90, 53), anchor="mm")

    # caixa de papelão
    d.rounded_rectangle([60, 78, 760, 402], radius=10, fill=(201, 158, 103),
                        outline=(154, 113, 63), width=3)
    for x in range(70, 755, 9):  # ondulado do papelão
        d.line([x, 82, x, 398], fill=(185, 140, 84), width=2)
    # boca do palco
    d.rounded_rectangle([92, 104, 728, 372], radius=46, fill=(46, 28, 51),
                        outline=(138, 95, 48), width=4)
    d.ellipse([210, 108, 610, 300], fill=(58, 36, 64))  # luz do palco
    # bambolina (festão da cortina)
    for x in range(92, 730, 44):
        d.ellipse([x, 84, x + 48, 140], fill=(161, 31, 45), outline=(126, 20, 32), width=2)
    d.rectangle([92, 100, 728, 112], fill=(161, 31, 45))
    # cortinas laterais com dobras
    for lado in (0, 1):
        x0 = 92 if lado == 0 else 664
        for i in range(8):
            cor = (126, 20, 32) if i % 2 else (179, 36, 54)
            d.rectangle([x0 + i * 8, 108, x0 + i * 8 + 8, 372], fill=cor)
    # assoalho de tábuas
    for x in range(92, 728, 54):
        d.rectangle([x, 340, x + 50, 372], fill=(164, 113, 61), outline=(124, 80, 39), width=2)

    # elenco balançando
    for i, (rotulo, cor) in enumerate(FANTOCHES):
        cx = 196 + i * 86
        sobe = round(5 + 5 * math.sin(quadro * 0.9 + i * 1.3))
        fantoche(d, cx, 338, cor, rotulo, sobe)

    # balãozinho de fala com a chamada da vez
    fala = FALAS[min(quadro // 2, len(FALAS) - 1)]
    f = fonte(15, True)
    largura = d.textlength(fala, font=f) + 28
    x0, y0 = 410 - largura / 2, 128
    d.rounded_rectangle([x0, y0, x0 + largura, y0 + 36], radius=16,
                        fill=(255, 253, 244), outline=(91, 58, 30), width=3)
    d.polygon([(368, y0 + 34), (392, y0 + 34), (372, y0 + 54)],
              fill=(255, 253, 244), outline=(91, 58, 30))
    d.text((410, y0 + 18), fala, font=f, fill=(74, 47, 24), anchor="mm")

    # plateia de cabecinhas
    for i in range(11):
        cx = 108 + i * 61
        cor = [(67, 48, 42), (90, 64, 52), (51, 36, 31)][i % 3]
        d.ellipse([cx - 24, 396 + (i % 2) * 5, cx + 24, 438 + (i % 2) * 5], fill=cor)
    d.text((410, 448), "só em 127.0.0.1:7540 — nenhum fantoche sai da máquina",
           font=fonte(13), fill=(122, 90, 53), anchor="mm")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(7).save(os.path.join(RAIZ, "assets", "print.png"))  # fala do 500
    quadros = [cena(q) for q in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=260, loop=0)
    print("print.png e demo.gif gerados")


if __name__ == "__main__":
    main()
