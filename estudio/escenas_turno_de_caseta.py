"""Escenas, animación y sonidos de "Turno de caseta" (caseta de cobro de autopista, madrugada).

Personajes (siempre iguales):
  Dani       = 24 años, pelo negro en cola baja, chaleco naranja reflejante sobre sudadera gris,
               gafete blanco "DANIELA", audífono colgando de una oreja.
  Supervisor = 50 años, panzón, bigote canoso, camisa azul de manga corta con logo, radio en el cinturón,
               vaso de café de unicel.
  Efraín     = nunca se le ve la cara: mano morena curtida, argolla dorada gastada, manga de chaleco naranja
               con reflejante sucio. Al final, solo su chaleco vacío con gafete "EFRAÍN".
  Tsuru      = Nissan Tsuru gris plata viejo, faros amarillentos, vidrios polarizados a medias, sin placa
               delantera, abolladura en la puerta del conductor.
Paleta: sodio naranja afuera, verde fluorescente adentro, negro de carretera. Un solo foco por escena.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
import escenas as S

W2, H2 = S.W2, S.H2

NEON = (150, 235, 170)
SODIO = (255, 150, 50)
CHALECO = (236, 104, 18)
REFLEJ = (200, 206, 200)
SUDADERA = (92, 94, 100)
PELO = (10, 9, 10)
PIEL_D = (170, 124, 96)
PIEL_E = (112, 74, 50)
ORO = (214, 170, 60)
TSURU = (150, 154, 160)
CAMISA_S = (58, 92, 152)
PAPEL = (226, 228, 214)
TINTA = (30, 40, 92)

MANO_F = "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"


def rgba():
    return Image.new("RGBA", (W2, H2), (0, 0, 0, 0))


def mascara(size=(W2, H2)):
    m = Image.new("L", size, 0)
    return m, ImageDraw.Draw(m)


def silueta(m, color, rim=None, luz=(1, -1), k=6, fuerza=1.0, blur=3, luzmap=None):
    img = Image.new("RGB", (W2, H2), color)
    u = np.asarray(m, np.float32) / 255
    if luzmap is not None: img = S.iluminar(img, luzmap)
    if rim: img = S.borde(img, u, luz, rim, k, fuerza, blur)
    out = img.convert("RGBA"); out.putalpha(m)
    return out


def figura(parts, img=None, luz=None, rim=None, rim_dir=(1, -1), k=7, fuerza=1.0):
    """Rellena las partes, ilumina con un mapa y pone borde de luz. Devuelve (RGB, máscara L)."""
    lay, u = S.rellenar(img if img is not None else Image.new("RGB", (W2, H2), 0), parts)
    if luz is not None: lay = S.iluminar(lay, luz)
    if rim: lay = S.borde(lay, u, rim_dir, rim, k, fuerza, 3)
    return lay, Image.fromarray((u * 255).astype(np.uint8))


def a_rgba(img, m):
    out = img.convert("RGBA"); out.putalpha(m); return out


def escribir(d, x, y, texto, size, color, seed=1):
    """Letra a mano (cursiva con temblor de pluma)."""
    rr = random.Random(seed)
    f = ImageFont.truetype(MANO_F, size)
    for ch in texto:
        fs = ImageFont.truetype(MANO_F, int(size * rr.uniform(0.94, 1.06))) if ch.strip() else f
        d.text((x, y + rr.uniform(-2.5, 2.5)), ch, font=fs, fill=color)
        x += f.getlength(ch) * rr.uniform(0.96, 1.04)
    return x


def sprite_glow(r, col, pot=2.0):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    d = np.clip(1 - np.sqrt(x * x + y * y) / r, 0, 1) ** pot
    return d[..., None] * np.array(col, np.float32)


def sumar(im, spr, x, y, k):
    h, w = spr.shape[:2]
    x0, y0 = int(x - w // 2), int(y - h // 2)
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W2, x0 + w), min(H2, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0 or k == 0: return
    reg = np.asarray(im.crop((ax0, ay0, ax1, ay1)), np.float32)
    reg += spr[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] * k
    im.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8)), (ax0, ay0))


def halo(img, x, y, r, col, k=1.0):
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([x - r, y - r, x + r, y + r], fill=col)
    return S.glow(img, lay, r * 1.6, k)


def tinte(img, mul):
    return Image.fromarray(np.clip(np.asarray(img, np.float32) * np.array(mul, np.float32), 0, 255).astype(np.uint8))


def pared_metal(col, seed=1):
    img = S.vgrad(W2, H2, col, tuple(int(c * 0.5) for c in col))
    a = np.asarray(img, np.float32)
    g = np.asarray(S.noise_layer(W2, H2, 120, 40, seed), np.float32) / 255 - 0.5
    g2 = np.asarray(S.noise_layer(W2, H2, 4, 1, seed + 2), np.float32) / 255 - 0.5
    a *= (1 + 0.25 * g + 0.12 * g2)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x in range(0, W2, 297):                              # juntas de las láminas con remaches
        d.line([(x, 0), (x, H2)], fill=tuple(int(c * 0.45) for c in col), width=4)
        for y in range(60, H2, 140):
            d.ellipse([x + 10, y, x + 20, y + 10], fill=tuple(int(c * 0.6) for c in col))
    return img


# =====================================================================
# Hoja de reglas
# =====================================================================
REGLAS = ["1. No apagues la lámpara.", "2. No le abras la puerta a nadie.", "3. Si el radio te llama, no contestes.",
          "4. Si pasa un carro sin conductor,", "    cóbrale igual. NO ACEPTES EL CAMBIO.",
          "5. No cuentes la caja en voz alta.", "6. Termina tu turno. Siempre."]
HOJA = (214, 540, 974, 1196)           # caja de la hoja en el lienzo
R4_Y = 880


def _hoja(grande=False):
    """La hoja de cuaderno (RGBA del tamaño de HOJA) con las seis reglas y la firma."""
    w, h = HOJA[2] - HOJA[0], HOJA[3] - HOJA[1]
    im = Image.new("RGBA", (w, h), PAPEL + (255,))
    d = ImageDraw.Draw(im)
    for y in range(70, h, 66):
        d.line([(0, y), (w, y)], fill=(150, 170, 210, 255), width=2)
    d.line([(80, 0), (80, h)], fill=(210, 90, 90, 255), width=3)
    for y in range(30, h, 54):
        d.ellipse([18, y, 40, y + 22], fill=(40, 44, 40, 255))
    escribir(d, 110, 12, "REGLAS DE LA CASETA", 44, TINTA, 2)
    ys = [80, 146, 212, 278, 326, 410, 476]
    for k, (txt, y) in enumerate(zip(REGLAS, ys)):
        escribir(d, 96, y, txt, 37, TINTA, 10 + k)
    d.line([(150, 372), (720, 370)], fill=TINTA, width=3)                 # regla 4 subrayada dos veces
    d.line([(150, 380), (720, 379)], fill=TINTA, width=2)
    x = escribir(d, 470, 548, "Efraín", 58, TINTA, 40)
    d.line([(450, 612), (x + 10, 606)], fill=TINTA, width=3)
    # arrugas suaves
    a = np.asarray(im, np.float32)
    g = np.asarray(S.noise_layer(w, h, 90, 30, 7), np.float32) / 255 - 0.5
    a[..., :3] *= (1 + 0.16 * g)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    for (x0, y0, x1, y1) in ((-20, -10, 120, 40), (w - 120, -10, w + 20, 40), (-20, h - 40, 120, h + 10), (w - 120, h - 40, w + 20, h + 10)):
        d.rectangle([x0, y0, x1, y1], fill=(220, 210, 150, 150))           # cinta
    return im


def caseta_reglas(arg=""):
    img = pared_metal((92, 112, 98), 3)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1250, W2, H2], fill=(30, 36, 32))                     # mostrador
    img = S.iluminar(img, S.mapa_luz(0.2, [(560, 200, 700, 900, 1.1)]))   # tubo fluorescente arriba
    img = tinte(img, (0.86, 1.08, 0.92))
    hoja = _hoja()
    hoja_l = Image.fromarray(np.clip(np.asarray(hoja, np.float32) * np.array([0.82, 0.98, 0.86, 1.0]) *
                                     S.mapa_luz(0.5, [(560, 200, 700, 900, 0.6)])[HOJA[1]:HOJA[3], HOJA[0]:HOJA[2], None].clip(0, 1.15) *
                                     np.array([1, 1, 1, 0]) + np.array([0, 0, 0, 1]) * np.asarray(hoja, np.float32)[..., 3:4], 0, 255).astype(np.uint8), "RGBA")
    sombra = Image.new("RGBA", (hoja.width + 60, hoja.height + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rectangle([30, 30, hoja.width + 30, hoja.height + 30], fill=(0, 0, 0, 150))
    sombra = sombra.filter(ImageFilter.GaussianBlur(16))
    img.paste(sombra, (HOJA[0] - 18, HOJA[1] - 14), sombra)
    # capa cercana: la caja registradora abajo a la izquierda y el marco de la ventanilla a la derecha
    parts = []
    c = S.capa(parts, (34, 40, 38))
    c.polygon([(-20, 1330), (520, 1290), (600, 1500), (600, H2), (-20, H2)], fill=255)
    c.rectangle([60, 1150, 420, 1320], fill=255)                           # pantalla de la caja
    v = S.capa(parts, (20, 24, 24))
    v.rectangle([1060, 0, W2, H2], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.6, [(500, 300, 700, 900, 0.6)]), (150, 235, 170), (0.3, -1), 6, 0.9)
    dl = ImageDraw.Draw(lay)
    dl.rectangle([90, 1180, 390, 1290], fill=(10, 40, 20))
    dl.text((110, 1200), "$ 52.00", font=S.font("DejaVuSansMono-Bold.ttf", 56), fill=(80, 230, 120))
    for i in range(4):
        for j in range(3):
            dl.rounded_rectangle([90 + i * 90, 1420 + j * 80, 160 + i * 90, 1475 + j * 80], 8, fill=(60, 66, 64))
    capa = a_rgba(lay, m)
    return img, {"capas": [(capa, 0.7)], "hoja": hoja_l, "neon": (560, 280)}


def reglas_siete(arg=""):
    """Primer plano del final de la hoja: reglas 5 y 6, la firma y la séptima, con tinta fresca."""
    img = Image.new("RGB", (W2, H2), PAPEL)
    d = ImageDraw.Draw(img)
    for y in range(470, H2, 118):
        d.line([(0, y), (W2, y)], fill=(150, 170, 210), width=4)
    d.line([(110, 0), (110, H2)], fill=(210, 90, 90), width=5)
    escribir(d, 150, 380, "5. No cuentes la caja en voz alta.", 62, TINTA, 15)
    escribir(d, 150, 498, "6. Termina tu turno. Siempre.", 62, TINTA, 16)
    x = escribir(d, 560, 620, "Efraín", 92, TINTA, 40)
    d.line([(530, 722), (x + 14, 714)], fill=TINTA, width=5)
    a = np.asarray(img, np.float32)
    g = np.asarray(S.noise_layer(W2, H2, 140, 50, 9), np.float32) / 255 - 0.5
    a *= (1 + 0.2 * g)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    img = S.iluminar(img, S.mapa_luz(0.3, [(600, 300, 800, 900, 0.85)]))
    img = tinte(img, (0.78, 1.0, 0.84))
    # la séptima regla (tinta fresca, brillante): capa aparte para escribirse sola
    m, dm = mascara()
    escribir(dm, 150, 852, "7. El cambio es el turno.", 66, 255, 70)
    escribir(dm, 190, 966, "Quien lo acepta, maneja.", 66, 255, 71)
    r7 = Image.new("RGB", (W2, H2), (12, 14, 40))
    r7 = a_rgba(r7, m)
    # capa cercana: el borde de la caja registradora desenfocado abajo
    c, dc = mascara()
    dc.polygon([(-20, 1700), (700, 1640), (900, H2), (-20, H2)], fill=255)
    capa = silueta(c, (24, 30, 28), (150, 235, 170), (0.3, -1), 8, 0.8)
    return img, {"capas": [(capa, 0.85)], "r7": r7, "r7m": m}


# =====================================================================
# El supervisor en la puerta, con su café
# =====================================================================
SUP_BOCA = (600, 830)
CAFE = (790, 1080)


def supervisor(arg=""):
    img = S.vgrad(W2, H2, (40, 22, 10), (16, 9, 5))              # afuera: neblina de sodio
    img = halo(img, 900, 420, 120, (120, 60, 20), 1.0)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1500, W2, H2], fill=(10, 8, 7))
    parts = []
    cx = 600
    sh = S.capa(parts, CAMISA_S)
    sh.polygon([(cx - 230, 1010), (cx - 120, 960), (cx + 120, 960), (cx + 230, 1010), (cx + 300, 1240), (cx + 260, H2), (cx - 260, H2), (cx - 300, 1240)], fill=255)
    sh.ellipse([cx - 290, 1100, cx + 300, 1600], fill=255)        # panza
    sh.polygon([(cx - 230, 1010), (cx - 300, 1040), (cx - 330, 1230), (cx - 250, 1240)], fill=255)    # manga
    sh.polygon([(cx + 230, 1010), (cx + 300, 1040), (cx + 320, 1180), (cx + 240, 1190)], fill=255)
    pi = S.capa(parts, (150, 110, 84))
    pi.polygon([(cx - 330, 1230), (cx - 252, 1240), (cx - 270, 1430), (cx - 330, 1430)], fill=255)    # antebrazo
    pi.polygon([(cx + 240, 1190), (cx + 318, 1180), (CAFE[0] + 20, CAFE[1] + 60), (CAFE[0] - 40, CAFE[1] + 70)], fill=255)
    pi.ellipse([cx - 60, 900, cx + 60, 990], fill=255)            # cuello
    pi.ellipse([cx - 120, 660, cx + 120, 940], fill=255)          # cabeza
    pi.ellipse([cx - 138, 770, cx - 100, 840], fill=255); pi.ellipse([cx + 100, 770, cx + 138, 840], fill=255)
    pe = S.capa(parts, (150, 150, 146))                            # canas a los lados
    pe.chord([cx - 126, 650, cx + 126, 860], 180, 360, fill=255)
    pi2 = S.capa(parts, (150, 110, 84))
    pi2.ellipse([cx - 92, 672, cx + 92, 790], fill=255)           # calva
    pa = S.capa(parts, (34, 34, 40))
    pa.rectangle([cx - 270, 1540, cx + 270, H2], fill=255)
    cin = S.capa(parts, (20, 18, 18))
    cin.rectangle([cx - 290, 1520, cx + 290, 1560], fill=255)
    cin.rounded_rectangle([cx + 150, 1490, cx + 230, 1640], 10, fill=255)   # radio
    cin.line([(cx + 200, 1490), (cx + 200, 1400)], fill=255, width=8)
    vas = S.capa(parts, (232, 230, 222))
    vas.polygon([(CAFE[0] - 44, CAFE[1] - 60), (CAFE[0] + 44, CAFE[1] - 60), (CAFE[0] + 34, CAFE[1] + 60), (CAFE[0] - 34, CAFE[1] + 60)], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.14, [(420, 500, 500, 700, 1.05)]), (255, 150, 60), None, 7, 1.0)
    d = ImageDraw.Draw(lay)
    for ex in (cx - 50, cx + 50):                                   # ojos chicos, cansados
        d.ellipse([ex - 14, 790, ex + 14, 806], fill=(30, 20, 16)); d.line([(ex - 20, 782), (ex + 18, 780)], fill=(60, 40, 30), width=4)
    d.polygon([(cx - 8, 800), (cx + 10, 860), (cx - 16, 862)], fill=(110, 76, 58))
    d.chord([cx - 80, 850, cx + 80, 910], 180, 360, fill=(196, 194, 186))   # bigote canoso
    d.rounded_rectangle([cx - 200, 1060, cx - 120, 1120], 10, fill=(220, 190, 60))   # logo de la autopista
    d.text((cx - 160, 1090), "AP", font=S.font("DejaVuSans-Bold.ttf", 34), fill=(40, 60, 120), anchor="mm")
    for k in range(5): d.ellipse([cx - 6, 990 + k * 110, cx + 6, 1002 + k * 110], fill=(30, 50, 90))
    d.rectangle([CAFE[0] - 40, CAFE[1] - 40, CAFE[0] + 40, CAFE[1] - 30], fill=(190, 186, 176))
    img.paste(lay, (0, 0), m)
    img = S.iluminar(img, S.mapa_luz(0.5, [(420, 500, 700, 900, 0.7)]))
    img = tinte(img, (0.9, 1.08, 0.95))
    u = np.asarray(m, np.float32) / 255
    img = S.borde(img, u, (1, -0.2), (255, 150, 60), 8, 1.0, 3)       # contraluz de sodio
    # capa: el marco de la puerta de la caseta
    c, dc = mascara()
    dc.rectangle([0, 0, 170, H2], fill=255); dc.rectangle([1030, 0, W2, H2], fill=255); dc.rectangle([0, 0, W2, 330], fill=255)
    capa = silueta(c, (24, 30, 28), (150, 235, 170), (1, 1), 8, 0.7)
    return img, {"capas": [(capa, 0.7)], "cafe": CAFE, "boca": SUP_BOCA, "radio": (cx + 190, 1510)}


# =====================================================================
# El Tsuru (de lado) en la ventanilla: noche / amanecer
# =====================================================================
def _tsuru_lado(d, x0=-60, y0=640, s=1.0):
    """Tsuru de lado (morro a la izquierda), en máscara."""
    def P(x, y): return (x0 + x * s, y0 + y * s)
    d.polygon([P(0, 300), P(40, 210), P(300, 180), P(420, 30), P(860, 20), P(1020, 190), P(1260, 210), P(1300, 300),
               P(1300, 520), P(0, 520)], fill=255)


def _tsuru_detalles(img, x0=-60, y0=640, s=1.0, noche=True):
    def P(x, y): return (x0 + x * s, y0 + y * s)
    d = ImageDraw.Draw(img)
    vid = (14, 16, 20) if noche else (60, 72, 90)
    d.polygon([P(450, 50), P(600, 46), P(600, 190), P(330, 196)], fill=vid)          # ventanilla del conductor
    d.polygon([P(640, 44), P(845, 40), P(990, 188), P(640, 190)], fill=vid)          # trasera
    d.line([P(620, 40), P(620, 520)], fill=(40, 42, 46), width=10)                   # poste B
    d.line([P(330, 200), P(330, 520)], fill=(60, 62, 66), width=4)                   # filo de la puerta
    d.line([P(900, 200), P(900, 520)], fill=(60, 62, 66), width=4)
    d.line([P(20, 330), P(1290, 330)], fill=(190, 192, 196) if not noche else (120, 110, 100), width=3)   # moldura
    d.arc([*P(400, 240), *P(560, 360)], 200, 340, fill=(70, 72, 76), width=6)       # abolladura en la puerta
    d.rectangle([*P(540, 270), *P(590, 284)], fill=(50, 50, 54))                     # manija
    for wx in (200, 1080):
        d.ellipse([*P(wx - 120, 400), *P(wx + 120, 640)], fill=(8, 8, 9))
        d.ellipse([*P(wx - 60, 460), *P(wx + 60, 580)], fill=(80, 82, 86))


TS_MANO = (520, 1010)


MANO_K, MANO_DX, MANO_DY = 1.3, -150, 30


def _mp(x, y):
    """Coordenadas del dibujo de la mano -> lienzo (escala alrededor de la manga y corrimiento a la ventanilla)."""
    return (560 + (x - 560) * MANO_K + MANO_DX, 780 + (y - 780) * MANO_K + MANO_DY)


MONEDAS_E = [_mp(x, y) for x, y in ((480, 990), (520, 1000), (500, 1024))]


def _mano_efrain():
    """Mano y antebrazo de Efraín saliendo de la ventanilla, con monedas (RGBA recortado + offset)."""
    P = _mp
    def R(x0, y0, x1, y1): return [*P(x0, y0), *P(x1, y1)]
    parts = []
    ch = S.capa(parts, CHALECO)
    ch.polygon([P(560, 740), P(700, 760), P(650, 960), P(520, 930)], fill=255)      # manga del chaleco
    rf = S.capa(parts, (150, 152, 140))
    rf.polygon([P(540, 860), P(680, 880), P(670, 912), P(530, 892)], fill=255)      # reflejante sucio
    pi = S.capa(parts, PIEL_E)
    pi.polygon([P(530, 920), P(640, 950), P(600, 1000), P(500, 990)], fill=255)      # muñeca
    pi.ellipse(R(420, 960, 620, 1070), fill=255)                                     # palma hacia arriba
    for k in range(4):
        pi.rounded_rectangle(R(360 - k * 6, 968 + k * 24, 470, 994 + k * 24), 14, fill=255)   # dedos
    pi.ellipse(R(560, 940, 640, 1010), fill=255)                                     # pulgar
    an = S.capa(parts, ORO)
    an.rounded_rectangle(R(430, 990, 448, 1022), 4, fill=255)                        # argolla gastada
    lay, m = figura(parts, None, S.mapa_luz(0.3, [(900, 400, 700, 600, 0.9)]), (255, 160, 70), (1, -1), 5, 1.0)
    d = ImageDraw.Draw(lay)
    for x, y in MONEDAS_E:                                                           # monedas
        r = 26 * MANO_K
        d.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55], fill=(170, 172, 168)); d.ellipse([x - r * 0.7, y - r * 0.35, x + r * 0.7, y + r * 0.27], outline=(220, 222, 214), width=3)
    for y in range(990, 1060, 22):
        d.line([P(370, y), P(460, y + 4)], fill=(70, 46, 32), width=2)
    out = a_rgba(lay, m)
    x0, y0 = P(330, 720); x1, y1 = P(720, 1090)
    box = (int(x0), int(y0), int(x1), int(y1))
    return out.crop(box), box


def tsuru_mano(arg=""):
    img = S.vgrad(W2, H2, (14, 10, 10), (30, 18, 10))
    img = halo(img, 1000, 350, 90, (180, 90, 30), 1.0)                # lámpara de sodio (único foco)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1160, W2, H2], fill=(18, 14, 12))                 # asfalto mojado
    for x in range(-100, W2, 260): d.rectangle([x, 1240, x + 140, 1256], fill=(70, 60, 40))
    m, dm = mascara()
    _tsuru_lado(dm)
    img.paste(Image.new("RGB", (W2, H2), TSURU), (0, 0), m)
    _tsuru_detalles(img)
    luz = S.mapa_luz(0.1, [(1000, 380, 520, 520, 0.6)])
    img = Image.composite(tinte(S.iluminar(img, luz), (1.1, 0.92, 0.75)), img, m)
    img = S.borde(img, np.asarray(m, np.float32) / 255, (0.6, -1), (255, 160, 70), 7, 1.1, 3)
    # reflejo del auto en el asfalto mojado
    refl = img.crop((0, 900, W2, 1160)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(8))
    img.paste(Image.blend(img.crop((0, 1160, W2, 1420)), refl, 0.25), (0, 1160))
    img = halo(img, 30, 1000, 40, (255, 220, 140), 0.9)                # faro (de lado)
    # capa: marco de la ventanilla de la caseta (verde por dentro) y repisa con charola de monedas
    c, dc = mascara()
    dc.rectangle([0, 0, W2, 380], fill=255); dc.rectangle([0, 0, 90, H2], fill=255); dc.rectangle([1100, 0, W2, H2], fill=255)
    dc.rectangle([0, 1440, W2, H2], fill=255)
    capa = silueta(c, (26, 34, 30), (150, 235, 170), (0, 1), 9, 0.8)
    dcc = ImageDraw.Draw(capa)
    dcc.rounded_rectangle([380, 1480, 800, 1560], 20, fill=(40, 48, 46, 255))
    mano, box = _mano_efrain()
    return img, {"capas": [(capa, 0.75)], "mano": mano, "box": box, "humo": (1180, 1100), "faro": (30, 1000)}


def tsuru_amanecer(arg=""):
    img = S.vgrad(W2, H2, (60, 84, 120), (170, 150, 140))           # amanecer pálido
    img = halo(img, 200, 900, 160, (140, 110, 90), 0.8)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1160, W2, H2], fill=(44, 46, 52))
    m, dm = mascara()
    _tsuru_lado(dm)
    car = S.iluminar(Image.new("RGB", (W2, H2), TSURU), S.mapa_luz(0.45, [(200, 700, 700, 700, 0.5)]))
    img.paste(car, (0, 0), m)
    _tsuru_detalles(img, noche=False)
    img = S.borde(img, np.asarray(m, np.float32) / 255, (-1, -1), (230, 220, 210), 6, 0.8, 3)
    img = S.iluminar(img, S.mapa_luz(0.55, [(200, 800, 900, 900, 0.5)]))
    c, dc = mascara()
    dc.rectangle([0, 0, W2, 380], fill=255); dc.rectangle([0, 0, 90, H2], fill=255); dc.rectangle([1100, 0, W2, H2], fill=255)
    dc.rectangle([0, 1440, W2, H2], fill=255)
    capa = silueta(c, (30, 34, 34), (200, 200, 200), (0, 1), 8, 0.5)
    return img, {"capas": [(capa, 0.75)]}


# =====================================================================
# El Tsuru de frente entre la neblina, sin nadie al volante
# =====================================================================
TV_C = (600, 960)


def _tsuru_frente():
    parts = []
    cx = 600
    b = S.capa(parts, TSURU)
    b.polygon([(cx - 300, 980), (cx - 250, 920), (cx + 250, 920), (cx + 300, 980), (cx + 330, 1060), (cx + 330, 1180), (cx - 330, 1180), (cx - 330, 1060)], fill=255)
    b.polygon([(cx - 240, 925), (cx - 190, 760), (cx + 190, 760), (cx + 240, 925)], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.25, [(600, 400, 700, 600, 0.8)]), (255, 160, 70), (0, -1), 6, 1.0)
    d = ImageDraw.Draw(lay)
    d.polygon([(cx - 222, 915), (cx - 176, 778), (cx + 176, 778), (cx + 222, 915)], fill=(30, 30, 34))   # parabrisas
    # interior: asiento del conductor vacío (a la derecha, desde afuera) y el volante
    d.rounded_rectangle([cx + 60, 830, cx + 160, 915], 16, fill=(52, 52, 56))      # respaldo vacío
    d.rounded_rectangle([cx + 84, 800, cx + 138, 838], 10, fill=(58, 58, 62))      # cabecera
    d.ellipse([cx + 40, 870, cx + 180, 940], outline=(14, 14, 16), width=10)       # volante
    d.rounded_rectangle([cx - 160, 830, cx - 60, 915], 16, fill=(44, 44, 48))      # copiloto
    d.line([(cx - 176, 790), (cx + 60, 900)], fill=(120, 110, 100), width=3)       # reflejo en el vidrio
    d.rectangle([cx - 150, 1080, cx + 150, 1130], fill=(20, 20, 22))               # parrilla (sin placa)
    for sx in (-1, 1):
        d.rounded_rectangle([cx + sx * 300 - 70, 1000, cx + sx * 300 + 70, 1060], 14, fill=(240, 220, 150))
    a = a_rgba(lay, m)
    box = (240, 740, 960, 1200)
    return a.crop(box), box


def tsuru_vacio(arg=""):
    img = S.vgrad(W2, H2, (8, 10, 12), (24, 18, 14))
    img = halo(img, 600, 300, 160, (130, 70, 26), 0.9)                 # techo de la plaza de cobro
    d = ImageDraw.Draw(img)
    d.polygon([(560, 820), (640, 820), (1300, H2), (-100, H2)], fill=(16, 14, 13))
    for k in range(10):                                                  # rayas del carril
        y0 = 840 + k * k * 14; y1 = y0 + 20 + k * 8
        d.polygon([(596 - k * 2, y0), (604 + k * 2, y0), (606 + k * 3, y1), (594 - k * 3, y1)], fill=(90, 80, 50))
    d.rectangle([0, 600, W2, 620], fill=(30, 22, 16))
    car, box = _tsuru_frente()
    # capa: la caseta a la izquierda con su semáforo rojo; la pluma rayada abajo
    c, dc = mascara()
    dc.rectangle([0, 380, 240, H2], fill=255); dc.rectangle([0, 360, 300, 420], fill=255)
    capa = silueta(c, (26, 34, 30), (150, 235, 170), (1, 0), 8, 0.7)
    dcc = ImageDraw.Draw(capa)
    dcc.rectangle([60, 470, 200, 720], fill=(40, 60, 50, 255))           # ventanilla encendida
    dcc.rounded_rectangle([190, 760, 260, 900], 14, fill=(20, 20, 20, 255))
    dcc.ellipse([202, 774, 248, 820], fill=(255, 40, 30, 255)); dcc.ellipse([202, 838, 248, 884], fill=(30, 50, 30, 255))
    c2, dc2 = mascara()
    for k in range(8):
        dc2.polygon([(220 + k * 110, 1560), (300 + k * 110, 1560), (300 + k * 110, 1600), (220 + k * 110, 1600)], fill=255)
    pl = silueta(c2, (200, 30, 30), (255, 200, 200), (0, -1), 3, 0.5)
    c3, dc3 = mascara()
    for k in range(8):
        dc3.rectangle([300 + k * 110 - 30, 1560, 300 + k * 110, 1600], fill=255)
    pl.alpha_composite(silueta(c3, (220, 220, 220)))
    return img, {"capas": [(capa, 0.6), (pl, 0.85)], "car": car, "box": box}


def _circ(x, y, r, col):
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([x - r, y - r, x + r, y + r], fill=col)
    return lay


# =====================================================================
# La ventanilla que baja sola; monedas en la oscuridad, sin mano
# =====================================================================
VB = (220, 560, 1000, 1110)      # hueco de la ventanilla
MONEDAS = ((560, 900), (620, 880), (590, 930))


def ventanilla_baja(arg=""):
    img = S.vgrad(W2, H2, (14, 10, 10), (28, 18, 10))
    img = halo(img, 1050, 250, 90, (180, 90, 30), 0.9)
    d = ImageDraw.Draw(img)
    m, dm = mascara()
    dm.rectangle([0, 470, W2, 1500], fill=255)
    car = tinte(S.iluminar(Image.new("RGB", (W2, H2), TSURU), S.mapa_luz(0.1, [(1000, 300, 560, 700, 0.6)])), (1.1, 0.92, 0.75))
    img.paste(car, (0, 0), m)
    ImageDraw.Draw(img).polygon([(90, 700), (200, 640), (215, 800), (110, 830)], fill=(20, 20, 22))   # espejo lateral
    d = ImageDraw.Draw(img)
    d.rectangle(VB, fill=(2, 2, 3))                                       # interior negro
    d.line([(VB[0] - 30, 1200), (W2, 1200)], fill=(110, 100, 90), width=4)
    d.arc([400, 1220, 700, 1420], 200, 340, fill=(70, 72, 76), width=8)   # abolladura
    d.rectangle([VB[0] - 30, VB[1] - 30, VB[0], 1500], fill=(40, 42, 46))
    img = S.borde(img, np.asarray(m, np.float32) / 255, (0.6, -1), (255, 160, 70), 6, 0.8, 3)
    vidrio = Image.new("RGBA", (VB[2] - VB[0], VB[3] - VB[1]), (24, 26, 32, 255))
    dv = ImageDraw.Draw(vidrio)
    for k in range(3):
        dv.line([(100 + k * 160, 0), (300 + k * 160, VB[3] - VB[1])], fill=(80, 60, 44, 255), width=18 - k * 5)   # reflejo del sodio
    c, dc = mascara()
    dc.rectangle([0, 0, W2, 360], fill=255); dc.rectangle([0, 0, 90, H2], fill=255); dc.rectangle([1100, 0, W2, H2], fill=255)
    dc.rectangle([0, 1540, W2, H2], fill=255)
    capa = silueta(c, (26, 34, 30), (150, 235, 170), (0, 1), 9, 0.8)
    return img, {"capas": [(capa, 0.75)], "vidrio": vidrio}


# =====================================================================
# Dani: cara verde, mirando de reojo la hoja
# =====================================================================
DANI_OJOS = ((540, 800), (680, 806))


def dani_cara(arg=""):
    img = pared_metal((70, 90, 78), 5)
    img = S.iluminar(img, S.mapa_luz(0.25, [(300, 300, 600, 700, 0.7)]))
    parts = []
    cx = 610
    su = S.capa(parts, SUDADERA)
    su.polygon([(cx - 330, 1180), (cx - 120, 1060), (cx + 140, 1060), (cx + 340, 1180), (cx + 400, H2), (cx - 400, H2)], fill=255)
    su.ellipse([cx - 210, 1010, cx + 230, 1130], fill=255)                 # gorro de la sudadera
    ch = S.capa(parts, CHALECO)
    ch.polygon([(cx - 330, 1180), (cx - 150, 1120), (cx - 90, 1400), (cx - 120, H2), (cx - 400, H2)], fill=255)
    ch.polygon([(cx + 340, 1180), (cx + 160, 1120), (cx + 100, 1400), (cx + 130, H2), (cx + 400, H2)], fill=255)
    rf = S.capa(parts, REFLEJ)
    rf.polygon([(cx - 370, 1560), (cx - 100, 1540), (cx - 100, 1590), (cx - 380, 1610)], fill=255)
    rf.polygon([(cx + 380, 1560), (cx + 110, 1540), (cx + 110, 1590), (cx + 390, 1610)], fill=255)
    pe = S.capa(parts, PELO)
    pe.ellipse([cx - 175, 590, cx + 170, 900], fill=255)
    pe.polygon([(cx + 120, 820), (cx + 200, 880), (cx + 230, 1120), (cx + 170, 1130), (cx + 120, 960)], fill=255)   # cola baja
    pi = S.capa(parts, PIEL_D)
    pi.ellipse([cx - 140, 650, cx + 140, 1000], fill=255)
    pi.polygon([(cx - 70, 960), (cx + 80, 960), (cx + 70, 1080), (cx - 60, 1080)], fill=255)
    pe2 = S.capa(parts, PELO)
    pe2.chord([cx - 150, 600, cx + 150, 790], 180, 360, fill=255)          # pelo recogido hacia atrás
    lay, m = figura(parts, None, None)
    d = ImageDraw.Draw(lay)
    for ex, ey in DANI_OJOS:
        d.ellipse([ex - 40, ey - 18, ex + 40, ey + 18], fill=(210, 214, 206))
        d.arc([ex - 44, ey - 44, ex + 44, ey + 10], 210, 330, fill=(14, 10, 10), width=7)     # ceja tensa
    d.polygon([(cx - 6, 820), (cx + 26, 900), (cx - 16, 906)], fill=(130, 92, 70))
    d.line([(cx - 50, 950), (cx + 40, 946)], fill=(90, 50, 46), width=6)                    # boca apretada
    d.line([(cx - 150, 840), (cx - 170, 1000), (cx - 120, 1150)], fill=(230, 230, 230), width=5)   # cable del audífono
    d.ellipse([cx - 140, 1140, cx - 104, 1176], fill=(240, 240, 240))                       # audífono colgando
    d.rounded_rectangle([cx + 150, 1250, cx + 330, 1350], 10, fill=(236, 236, 236))         # gafete
    d.text((cx + 240, 1300), "DANIELA", font=S.font("DejaVuSans-Bold.ttf", 34), fill=(30, 30, 30), anchor="mm")
    lay = S.iluminar(lay, S.mapa_luz(0.12, [(cx - 260, 560, 520, 600, 1.25)]))
    lay = tinte(lay, (0.72, 1.12, 0.82))
    lay = S.borde(lay, np.asarray(m, np.float32) / 255, (-1, -1), (170, 255, 190), 7, 1.0, 3)
    img.paste(lay, (0, 0), m)
    c, dc = mascara()
    dc.polygon([(-20, -20), (260, -20), (180, H2), (-20, H2)], fill=255)
    capa = silueta(c, (16, 22, 20), (150, 235, 170), (1, 0), 8, 0.6)
    return img, {"capas": [(capa, 0.8)]}


# =====================================================================
# Monedas en el bolsillo del chaleco (y luego, con escarcha)
# =====================================================================
BOLSA = (600, 1020)


def _mano_dani(abierta=False):
    parts = []
    su = S.capa(parts, SUDADERA)
    su.polygon([(1200, 820), (980, 860), (900, 1000), (1200, 1050)], fill=255)
    pi = S.capa(parts, PIEL_D)
    if abierta:
        pi.ellipse([700, 860, 940, 1000], fill=255)
        for k in range(4): pi.rounded_rectangle([600 + k * 4, 868 + k * 30, 760, 896 + k * 30], 12, fill=255)
    else:
        pi.ellipse([740, 860, 940, 1010], fill=255)
        for k in range(4): pi.rounded_rectangle([700, 878 + k * 30, 800, 904 + k * 30], 12, fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.3, [(500, 300, 700, 900, 0.9)]))
    lay = tinte(lay, (0.85, 1.05, 0.9))
    lay = S.borde(lay, np.asarray(m, np.float32) / 255, (-0.5, -1), (170, 255, 190), 6, 1.0, 3)
    d = ImageDraw.Draw(lay)
    for x, y in ((650, 900), (700, 930), (670, 958)) if abierta else ((720, 940),):
        d.ellipse([x - 32, y - 18, x + 32, y + 18], fill=(176, 180, 176)); d.ellipse([x - 22, y - 12, x + 22, y + 10], outline=(226, 228, 222), width=3)
    out = a_rgba(lay, m)
    box = (560, 800, W2, 1080)
    return out.crop(box), box


def monedas_bolsillo(arg=""):
    escarcha = arg == "escarcha"
    img = S.vgrad(W2, H2, CHALECO, (150, 60, 10))
    a = np.asarray(img, np.float32)
    g = np.asarray(S.noise_layer(W2, H2, 3, 0.8, 4), np.float32) / 255 - 0.5
    a *= (1 + 0.15 * g)[..., None]                                       # tela de malla
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 640), (W2, 610), (W2, 720), (0, 750)], fill=REFLEJ)                     # reflejante
    d.rectangle([360, 940, 900, 1260], fill=(200, 84, 14))                                 # bolsillo
    d.rectangle([340, 920, 920, 980], fill=(214, 92, 16))                                  # solapa
    d.line([(360, 1260), (900, 1260)], fill=(120, 50, 8), width=6)
    d.rounded_rectangle([120, 500, 400, 640], 12, fill=(236, 236, 236))                    # gafete DANIELA
    d.text((260, 570), "DANIELA", font=S.font("DejaVuSans-Bold.ttf", 46), fill=(30, 30, 30), anchor="mm")
    d.line([(260, 400), (260, 500)], fill=(30, 30, 30), width=6)
    img = S.iluminar(img, S.mapa_luz(0.12, [(500, 300, 640, 900, 0.85)]))
    img = tinte(img, (0.82, 1.0, 0.86))
    mano, box = _mano_dani(abierta=escarcha)
    ex = {"capas": [], "mano": mano, "box": box, "escarcha": escarcha}
    if escarcha:                                                          # escarcha en el bolsillo
        m, dm = mascara()
        rr = random.Random(5)
        for _ in range(500):
            x = rr.gauss(630, 160); y = rr.gauss(960, 60)
            dm.line([(x, y), (x + rr.uniform(-12, 12), y + rr.uniform(-12, 12))], fill=255, width=2)
        img.paste(Image.new("RGB", (W2, H2), (200, 230, 240)), (0, 0), m.point(lambda v: v * 0.6))
    c, dc = mascara()
    dc.polygon([(-20, 1500), (500, 1700), (800, H2), (-20, H2)], fill=255)                 # borde del mostrador
    ex["capas"].append((silueta(c, (24, 30, 28), (150, 235, 170), (0.3, -1), 8, 0.8), 0.85))
    return img, ex


# =====================================================================
# Amanecer: el chaleco naranja vacío en el asiento del copiloto, gafete EFRAÍN
# =====================================================================
GAFETE = (700, 880)


def chaleco_copiloto(arg=""):
    img = S.vgrad(W2, H2, (70, 90, 120), (30, 30, 36))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 380), (W2, 340), (W2, 640), (0, 680)], fill=(140, 150, 170))            # parabrisas al fondo (amanecer)
    d.rectangle([0, 1100, W2, H2], fill=(24, 24, 28))
    parts = []
    a = S.capa(parts, (58, 58, 64))                                                       # asiento del copiloto
    a.rounded_rectangle([420, 620, 960, 1200], 60, fill=255)
    a.rounded_rectangle([560, 480, 820, 640], 40, fill=255)                                # cabecera
    ch = S.capa(parts, CHALECO)                                                           # chaleco vacío, aplastado
    ch.polygon([(500, 760), (640, 720), (760, 720), (900, 760), (930, 1150), (470, 1150)], fill=255)
    hu = S.capa(parts, (40, 40, 46))
    hu.polygon([(640, 720), (760, 720), (720, 880), (680, 880)], fill=255)                 # hueco del cuello: no hay nadie
    rf = S.capa(parts, (170, 172, 160))
    rf.polygon([(480, 980), (920, 960), (924, 1010), (476, 1030)], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.3, [(700, 400, 600, 700, 0.9)]), (220, 225, 240), (0, -1), 6, 0.9)
    d = ImageDraw.Draw(lay)
    gx, gy = GAFETE
    d.rounded_rectangle([gx + 40, gy - 50, gx + 230, gy + 50], 10, fill=(228, 228, 224))
    d.text((gx + 135, gy), "EFRAÍN", font=S.font("DejaVuSans-Bold.ttf", 38), fill=(30, 30, 30), anchor="mm")
    img.paste(lay, (0, 0), m)
    img = S.iluminar(img, S.mapa_luz(0.45, [(700, 450, 700, 700, 0.7)]))
    # capa: el marco de la puerta abierta del conductor y el volante a la izquierda
    c, dc = mascara()
    dc.rectangle([0, 0, W2, 300], fill=255); dc.rectangle([0, 0, 140, H2], fill=255); dc.rectangle([0, 1380, W2, H2], fill=255)
    dc.ellipse([-260, 780, 300, 1340], outline=255, width=46)                              # volante
    capa = silueta(c, (20, 22, 26), (200, 205, 220), (1, -1), 7, 0.6)
    return img, {"capas": [(capa, 0.8)], "gafete": (gx + 135, gy)}


# =====================================================================
# POV desde el asiento del conductor: la caseta vacía y la pluma que sube
# =====================================================================
PLUMA = (470, 1010)


def pov_volante(arg=""):
    img = S.vgrad(W2, H2, (60, 84, 120), (150, 136, 130))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1040, W2, H2], fill=(46, 46, 52))
    d.polygon([(560, 1040), (640, 1040), (900, 1400), (300, 1400)], fill=(56, 56, 62))
    d.rectangle([0, 560, W2, 600], fill=(60, 60, 66))                                      # techo de la plaza
    parts = []
    k = S.capa(parts, (60, 80, 70))
    k.rectangle([200, 600, 470, 1040], fill=255)                                           # la caseta
    k.polygon([(180, 560), (490, 560), (470, 620), (200, 620)], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.5, [(600, 400, 700, 700, 0.4)]), (220, 220, 230), (1, -1), 5, 0.6)
    d = ImageDraw.Draw(lay)
    d.rectangle([240, 680, 430, 880], fill=(120, 210, 150))                                # ventanilla encendida, vacía
    d.rectangle([250, 690, 420, 870], outline=(40, 60, 50), width=6)
    d.rounded_rectangle([445, 900, 500, 1000], 10, fill=(20, 20, 20))
    d.ellipse([455, 910, 490, 945], fill=(255, 50, 40))                                    # semáforo rojo
    img.paste(lay, (0, 0), m)
    img = S.glow(img, _circ(240 + 95, 780, 90, (40, 90, 60)), 60, 0.8)
    # capas: tablero y marco del parabrisas; volante con las manos de Dani (mangas naranjas)
    c, dc = mascara()
    dc.polygon([(-20, -20), (W2 + 20, -20), (W2 + 20, 380), (-20, 420)], fill=255)
    dc.polygon([(-20, -20), (140, -20), (60, 1500), (-20, 1500)], fill=255)
    dc.polygon([(W2 + 20, -20), (1040, -20), (1120, 1500), (W2 + 20, 1500)], fill=255)
    dc.polygon([(-20, 1300), (W2 + 20, 1260), (W2 + 20, H2), (-20, H2)], fill=255)
    capa = silueta(c, (16, 16, 18), (200, 200, 215), (0, -1), 8, 0.6)
    parts = []
    v = S.capa(parts, (12, 12, 14))
    v.ellipse([250, 1320, 950, 1900], outline=255, width=60)
    v.polygon([(560, 1560), (640, 1560), (700, 1900), (500, 1900)], fill=255)
    mg = S.capa(parts, CHALECO)
    mg.polygon([(150, 1700), (270, 1460), (360, 1500), (290, 1760)], fill=255)
    mg.polygon([(1050, 1700), (930, 1460), (840, 1500), (910, 1760)], fill=255)
    pi = S.capa(parts, PIEL_D)
    pi.ellipse([250, 1400, 360, 1500], fill=255); pi.ellipse([840, 1400, 950, 1500], fill=255)
    lay, m = figura(parts, None, S.mapa_luz(0.35, [(600, 1000, 700, 600, 0.6)]), (230, 220, 210), (0, -1), 6, 0.8)
    vol = a_rgba(lay, m)
    return img, {"capas": [(capa, 0.7), (vol, 0.9)], "pluma": PLUMA}


ESCENAS = {"caseta_reglas": caseta_reglas, "reglas_cuatro": caseta_reglas, "reglas_firma": caseta_reglas,
           "reglas_siete": reglas_siete, "supervisor": supervisor, "tsuru_mano": tsuru_mano,
           "tsuru_amanecer": tsuru_amanecer, "tsuru_vacio": tsuru_vacio, "ventanilla_baja": ventanilla_baja,
           "dani_cara": dani_cara, "monedas_bolsillo": monedas_bolsillo, "chaleco_copiloto": chaleco_copiloto,
           "pov_volante": pov_volante}

FOCO = {"caseta_reglas": (594, 820), "reglas_cuatro": (560, 1120), "reglas_firma": (760, 1230),
        "reglas_siete": (560, 1100), "supervisor": (600, 900), "tsuru_mano": (420, 1000), "tsuru_amanecer": (500, 900),
        "tsuru_vacio": (700, 900), "ventanilla_baja": (590, 960), "dani_cara": (610, 860), "monedas_bolsillo": (680, 980),
        "chaleco_copiloto": (835, 960), "pov_volante": (340, 800)}


# ---------------- animación ----------------
_SPR = {}


def _spr(nombre, r, col, pot=2.0):
    if nombre not in _SPR: _SPR[nombre] = sprite_glow(r, col, pot)
    return _SPR[nombre]


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    b, _, arg = nombre.partition(":")
    ex = extra if isinstance(extra, dict) else {}
    im = base.copy()
    if b in ("caseta_reglas", "reglas_cuatro", "reglas_firma"):
        ang = -1.2
        if "tiembla" in flags:                     # el aire de un tráiler sacude la hoja
            ang += 1.4 * math.sin(tt * 19) * math.exp(-((p - 0.4) / 0.25) ** 2)
        h = ex["hoja"].rotate(ang, resample=Image.BICUBIC, expand=True)
        im.paste(h, (HOJA[0] - (h.width - ex["hoja"].width) // 2, HOJA[1] - (h.height - ex["hoja"].height) // 2), h)
        sumar(im, _spr("neon", 380, (30, 60, 40), 1.4), *ex["neon"], 0.6 + 0.4 * math.sin(tt * 47) ** 2)
    elif b == "reglas_siete":
        q = 1.0 if "escribe" not in flags else _ease((p - 0.45) / 0.5)
        if q > 0:
            x1 = int(150 + 900 * min(1, q * 2)); x2 = int(190 + 900 * max(0, q * 2 - 1))
            r7 = ex["r7"]
            for (y0, y1, xe) in ((840, 950, x1), (955, 1070, x2)):
                if xe > 150:
                    pz = r7.crop((0, y0, xe, y1)); im.paste(pz, (0, y0), pz)
            # brillo de tinta fresca
            sh = 0.5 + 0.5 * math.sin(tt * 2.2)
            if q >= 1 or "escribe" not in flags:
                sumar(im, _spr("tinta", 60, (60, 70, 120), 2.0), 400 + 300 * sh, 905, 0.8)
            else:   # la punta de la pluma invisible que avanza
                sumar(im, _spr("punta", 40, (40, 50, 140), 2.0), x1 if q < 0.5 else x2, 905 if q < 0.5 else 1020, 1.2)
    elif b == "supervisor":
        d = ImageDraw.Draw(im)
        cx, cy = ex["cafe"]
        for k in range(3):                         # vapor del café
            ph = (tt * 0.6 + k / 3) % 1.0
            y = cy - 70 - ph * 260; x = cx + 18 * math.sin(tt * 2 + k * 2 + ph * 6)
            a = int(60 * math.sin(ph * math.pi))
            reg = im.crop((int(x - 22), int(y - 30), int(x + 22), int(y + 30)))
            im.paste(Image.blend(reg, Image.new("RGB", reg.size, (200, 200, 190)), a / 255), (int(x - 22), int(y - 30)))
        if (tt % 1.2) < 0.25:                      # LED del radio
            rx, ry = ex["radio"]; d.ellipse([rx - 8, ry - 8, rx + 8, ry + 8], fill=(255, 40, 30))
        if "habla" in flags and h0 < ts < h0 + hd and int(ts * 8) % 2 == 0:
            bx, by = ex["boca"]
            d.ellipse([bx - 40, by + 70, bx + 40, by + 92], fill=(30, 14, 12))
            d.chord([bx - 80, by + 30, bx + 80, by + 86], 180, 360, fill=(196, 194, 186))
    elif b == "tsuru_mano":
        if arg == "mano":                          # la mano de Efraín sale de la ventanilla
            q = _ease(p / 0.55) if "mano" in flags else 1.0
            mano = ex["mano"]
            bx0, by0 = ex["box"][:2]
            if q < 1:
                w = max(1, int(mano.width * (0.6 + 0.4 * q))); h = max(1, int(mano.height * (0.6 + 0.4 * q)))
                mm = mano.resize((w, h), Image.BILINEAR)
                a = mm.getchannel("A").point(lambda v: int(v * min(1, q * 2.5)))
                mm.putalpha(a)
                ox = int(bx0 + (mano.width - w) * 0.8 + 60 * (1 - q)); oy = int(by0 + (mano.height - h) * 0.2 - 80 * (1 - q))
                im.paste(mm, (ox, oy), mm)
            else:
                im.paste(mano, (bx0, by0), mano)
                for k, (x, y) in enumerate(MONEDAS_E):
                    if math.sin(tt * 3 + k * 2.1) > 0.85: sumar(im, _spr("brillo", 24, (255, 255, 240), 2.5), x + 10, y - 6, 1.2)
        hx, hy = ex["humo"]                        # humo del escape en ralentí
        for k in range(4):
            ph = (tt * 0.7 + k / 4) % 1.0
            sumar(im, _spr("humo", 90, (60, 56, 54), 1.2), hx - ph * 120, hy - ph * 160, 0.6 * math.sin(ph * math.pi))
        sumar(im, _spr("faro", 150, (255, 220, 140), 1.8), *ex["faro"], 0.8 + 0.08 * math.sin(tt * 30))
    elif b == "tsuru_vacio":                       # el Tsuru se acerca despacio; faros que tiemblan
        car = ex["car"]; bx0, by0, bx1, by1 = ex["box"]
        q = (0.72 + 0.28 * _ease(p)) if "acerca" in flags else (1.0 + 0.04 * p)
        w, h = int(car.width * q), int(car.height * q)
        cc = car.resize((w, h), Image.BILINEAR)
        cx, cy = (bx0 + bx1) / 2, by1 - 60
        ox, oy = int(cx - w / 2), int(cy - (by1 - 60 - by0) * q)
        im.paste(cc, (ox, oy), cc)
        jit = 1 + 0.05 * math.sin(tt * 29)
        for sx in (-1, 1):
            sumar(im, _spr("fv", 170, (255, 220, 140), 1.6), cx + sx * 300 * q, oy + (1030 - by0) * q, 1.0 * jit)
    elif b == "ventanilla_baja":
        q = _ease((p - 0.08) / 0.62) if "baja" in flags else 1.0
        v = ex["vidrio"]
        off = int(q * v.height)
        if off < v.height:
            pz = v.crop((0, 0, v.width, v.height - off))
            im.paste(pz, (VB[0], VB[1] + off), pz)
        if q > 0.35:                                # monedas flotando en lo oscuro, sin mano
            a = min(1.0, (q - 0.35) / 0.4)
            d = ImageDraw.Draw(im)
            for k, (x, y) in enumerate(MONEDAS):
                yy = y + 6 * math.sin(tt * 1.6 + k)
                c = tuple(int(v_ * a) for v_ in (150, 152, 148))
                d.ellipse([x - 30, yy - 16, x + 30, yy + 16], fill=c)
                d.ellipse([x - 20, yy - 10, x + 20, yy + 8], outline=tuple(int(v_ * a) for v_ in (210, 212, 204)), width=3)
                if math.sin(tt * 2.5 + k * 2) > 0.8: sumar(im, _spr("brillo", 24, (255, 255, 240), 2.5), x + 12, yy - 6, a)
    elif b == "dani_cara":
        d = ImageDraw.Draw(im)
        mira = -1.0 if "reojo" not in flags else -_ease((ts - 0.2) / 0.5)
        parp = (tt % 3.1) < 0.12
        for ex_, ey in DANI_OJOS:
            if parp:
                d.ellipse([ex_ - 40, ey - 18, ex_ + 40, ey + 18], fill=(120, 120, 84)); d.line([(ex_ - 38, ey + 2), (ex_ + 38, ey + 2)], fill=(20, 14, 12), width=5)
                continue
            x = ex_ + 22 * mira
            d.ellipse([x - 17, ey - 17, x + 17, ey + 17], fill=(36, 26, 20))
            d.ellipse([x - 8, ey - 8, x + 8, ey + 8], fill=(4, 4, 4))
            d.ellipse([x - 9, ey - 12, x - 3, ey - 6], fill=(230, 255, 235))
    elif b == "monedas_bolsillo":
        mano = ex["mano"]; bx0, by0 = ex["box"][:2]
        if ex["escarcha"]:                          # saca las monedas: frías, con escarcha
            q = _ease(p / 0.4)
            im.paste(mano, (bx0, int(by0 + 120 * (1 - q))), mano)
            d = ImageDraw.Draw(im)
            rr = random.Random(int(tt * 8))
            for (x, y) in ((650, 900), (700, 930), (670, 958)):
                y += int(120 * (1 - q))
                for _ in range(6):
                    a = rr.uniform(0, 6.28); r = rr.uniform(4, 26)
                    d.line([(x + r * math.cos(a), y + r * math.sin(a) * 0.6), (x + (r + 8) * math.cos(a), y + (r + 8) * math.sin(a) * 0.6)], fill=(230, 245, 255), width=2)
                if math.sin(tt * 3 + x) > 0.7: sumar(im, _spr("hielo", 30, (220, 240, 255), 2.5), x, y - 8, 1.0)
        else:                                       # mete las monedas al bolsillo
            q = _ease((p - 0.15) / 0.6) if "guarda" in flags else 0.0
            pz = mano
            if q > 0.55:                            # la mano entra en el bolsillo: se recorta por la solapa
                corte = int((q - 0.55) / 0.45 * 120)
                pz = mano.crop((0, 0, mano.width, mano.height - corte))
            im.paste(pz, (bx0 - int(80 * q), int(by0 + 40 + 160 * q)), pz)
            if q > 0.55:                            # la solapa queda encima de la mano
                im.paste(base.crop((340, 920, 921, 981)), (340, 920))
    elif b == "tsuru_amanecer":
        if "abre" in flags:                         # la puerta del conductor se abre sola
            q = _ease((p - 0.3) / 0.5)
            if q > 0:
                d = ImageDraw.Draw(im)
                x0, y0 = -60 + 330, 640 + 200       # bisagra delantera
                x1 = -60 + 900
                d.rectangle([x0, 640 + 46, x1 - 290, 640 + 520], fill=(18, 18, 22))      # hueco oscuro
                d.polygon([(x0 + 140, 640 + 330), (x0 + 260, 640 + 300), (x0 + 270, 640 + 420), (x0 + 130, 640 + 430)], fill=(140, 62, 14))   # algo naranja en el asiento
                fx = x0 + (x1 - 290 - x0) * (1 - q) - 160 * q
                d.polygon([(x0, 640 + 40 - 30 * q), (fx, 640 + 40 - 90 * q), (fx, 640 + 520 + 100 * q), (x0, 640 + 520 + 20 * q)], fill=(128, 132, 138))
                d.line([(fx, 640 + 40 - 90 * q), (fx, 640 + 520 + 100 * q)], fill=(220, 220, 225), width=4)
        if "pajaros" in flags:
            d = ImageDraw.Draw(im)
            for k in range(3):
                x = (200 + k * 260 + tt * 60) % (W2 + 100); y = 450 + 40 * k + 10 * math.sin(tt * 6 + k)
                w = 14 * math.sin(tt * 12 + k)
                d.line([(x - 18, y - w), (x, y), (x + 18, y - w)], fill=(30, 34, 44), width=4)
    elif b == "chaleco_copiloto":
        gx, gy = ex["gafete"]
        sumar(im, _spr("gaf", 70, (255, 255, 240), 2.2), gx - 60 + 120 * ((tt * 0.4) % 1.0), gy - 20, 0.5)
    elif b == "pov_volante":
        if "barrera" in flags:                      # la pluma sube sola
            q = _ease((p - 0.15) / 0.6)
            a = math.radians(-80 * q)
            d = ImageDraw.Draw(im)
            px, py = ex["pluma"]
            L = 640
            for k in range(8):
                t0, t1 = k / 8, (k + 1) / 8
                x0, y0 = px + L * t0 * math.cos(a), py + L * t0 * math.sin(a)
                x1, y1 = px + L * t1 * math.cos(a), py + L * t1 * math.sin(a)
                d.line([(x0, y0), (x1, y1)], fill=(210, 30, 30) if k % 2 == 0 else (235, 235, 235), width=22)
            d.ellipse([px - 26, py - 26, px + 26, py + 26], fill=(40, 40, 44))
        else:
            d = ImageDraw.Draw(im)
            px, py = ex["pluma"]
            for k in range(8):
                d.line([(px + k * 80, py), (px + (k + 1) * 80, py)], fill=(210, 30, 30) if k % 2 == 0 else (235, 235, 235), width=22)
    return im


# ---------------- sonidos ----------------
def _env(n, a=0.01, r=0.05, SR=44100):
    e = np.ones(n)
    na, nr = max(1, min(n, int(a * SR))), max(1, min(n, int(r * SR)))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _filtro(x, lo, hi, SR=44100):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def sx_zumbido(SR, rng, dur):
    """Zumbido de lámpara fluorescente (120 Hz con armónicos) y chasquidos del balastro."""
    n = int((dur + 0.4) * SR); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * 120 * k * t) / k ** 1.2 for k in range(1, 8)) * 0.05
    y *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t)
    for _ in range(int(dur * 1.5)):
        i0 = int(rng.uniform(0, dur) * SR); L = int(0.03 * SR)
        y[i0:i0 + L] += _filtro(rng.normal(0, 1, L), 2000, 9000, SR)[:n - i0] * 0.08
    return y * _env(n, 0.2, 0.3, SR)


def _motor(SR, rng, dur, rpm=760, amp=0.4):
    n = int((dur + 0.4) * SR); t = np.arange(n) / SR
    f = rpm / 60 * 2 * (1 + 0.02 * np.sin(2 * np.pi * 0.7 * t))
    ph = np.cumsum(f) / SR
    pulsos = np.maximum(0, np.sin(2 * np.pi * ph)) ** 6
    y = _filtro(pulsos + 0.4 * rng.normal(0, 1, n) * pulsos, 20, 500, SR) * 2.5
    y += _filtro(rng.normal(0, 1, n), 30, 150, SR) * 0.3
    return y * amp


def sx_motor(SR, rng, dur):
    n = int((dur + 0.4) * SR)
    return _motor(SR, rng, dur) * _env(n, 0.3, 0.4, SR) * 0.6


def sx_motor_lento(SR, rng, dur):
    """Motor que se acerca despacio."""
    n = int((dur + 0.4) * SR); t = np.arange(n) / SR
    return _motor(SR, rng, dur, 700, 0.5) * np.clip(0.2 + 0.8 * t / max(dur, 0.1), 0, 1) * _env(n, 0.2, 0.4, SR)


def sx_monedas(SR, rng, dur):
    n = int(1.4 * SR); y = np.zeros(n)
    for k in range(5):
        t0 = 0.05 + k * rng.uniform(0.06, 0.16); L = int(0.5 * SR); tk = np.arange(L) / SR
        c = sum(np.sin(2 * np.pi * f * tk) * np.exp(-tk * rng.uniform(9, 16)) for f in (rng.uniform(3000, 5200), rng.uniform(6000, 8200)))
        i0 = int(t0 * SR); y[i0:i0 + L] += c[:n - i0] * 0.18 * rng.uniform(0.6, 1)
    return y


def sx_caja(SR, rng, dur):
    """Monedas que caen en la caja, una por una (cierre)."""
    n = int((dur + 0.5) * SR); y = np.zeros(n)
    for t0 in np.arange(0.4, dur - 0.5, 0.75):
        L = int(0.6 * SR); tk = np.arange(L) / SR
        c = sum(np.sin(2 * np.pi * f * tk) * np.exp(-tk * 12) for f in (rng.uniform(2800, 4200), rng.uniform(5500, 7600)))
        c[int(0.07 * SR):] += 0.5 * c[:L - int(0.07 * SR)] * 0.5               # rebote
        i0 = int(t0 * SR); y[i0:i0 + L] += c[:n - i0] * 0.16
    return y


def sx_ventanilla(SR, rng, dur):
    """Motor eléctrico de la ventanilla bajando."""
    L = min(int(dur * 0.7 * SR), int(2.4 * SR)); t = np.arange(L) / SR
    f = 190 + 30 * np.sin(2 * np.pi * 0.8 * t)
    y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + _filtro(rng.normal(0, 1, L), 600, 2400, SR) * 0.5
    y = _filtro(y, 100, 3000, SR) * 0.12 * _env(L, 0.05, 0.05, SR)
    pad = int(0.25 * SR)
    k = np.arange(int(0.08 * SR)) / SR
    golpe = np.sin(2 * np.pi * 90 * k) * np.exp(-k * 40) * 0.3
    return np.concatenate([np.zeros(pad), y, golpe])


def sx_radio(SR, rng, dur):
    """Radio con interferencia (squelch)."""
    L = int(1.6 * SR); t = np.arange(L) / SR
    y = _filtro(rng.normal(0, 1, L), 500, 3000, SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 7 * t + 2 * np.sin(2 * np.pi * 1.3 * t))))
    y *= 0.14 * _env(L, 0.01, 0.1, SR)
    bl = int(0.06 * SR); y[:bl] += 0.25 * np.sin(2 * np.pi * 1400 * np.arange(bl) / SR)
    return y


def sx_pluma(SR, rng, dur):
    """Rasgueo de pluma que escribe sola (a partir de la mitad del segmento)."""
    n = int((dur + 0.2) * SR); y = np.zeros(n)
    t = dur * 0.45
    while t < dur - 0.1:
        L = int(rng.uniform(0.08, 0.22) * SR)
        s = _filtro(rng.normal(0, 1, L), 2500, 9000, SR) * np.sin(np.pi * np.arange(L) / L) * 0.22
        i0 = int(t * SR); y[i0:i0 + L] += s[:n - i0]
        t += L / SR + rng.uniform(0.02, 0.08)
    return y


def sx_trailer(SR, rng, dur):
    """Tráiler que pasa (zumbido grave que crece y se va) + papel que tiembla."""
    n = int((dur + 0.4) * SR); t = np.arange(n) / SR
    c = dur * 0.4
    env = np.exp(-((t - c) / 0.8) ** 2)
    y = _filtro(rng.normal(0, 1, n), 40, 400, SR) * env * 0.5
    pap = _filtro(rng.normal(0, 1, n), 1500, 7000, SR) * env * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * t))) * 0.1
    return y + pap


def sx_puerta(SR, rng, dur):
    """Seguro de la puerta y bisagra que rechina."""
    k = np.arange(int(0.12 * SR)) / SR
    clac = (_filtro(rng.normal(0, 1, len(k)), 300, 4000, SR) * np.exp(-k * 50) + np.sin(2 * np.pi * 120 * k) * np.exp(-k * 30)) * 0.5
    L = int(1.0 * SR); t = np.arange(L) / SR
    f = 600 + 400 * t + 60 * np.sin(2 * np.pi * 9 * t)
    ch = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / 1.0) * 0.12
    ch *= 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 26 * t))
    return np.concatenate([clac, np.zeros(int(0.1 * SR)), ch])


def sx_barrera(SR, rng, dur):
    L = int(1.6 * SR); t = np.arange(L) / SR
    y = _filtro(np.sign(np.sin(2 * np.pi * 95 * t)) + 0.3 * rng.normal(0, 1, L), 60, 1500, SR) * 0.1 * _env(L, 0.05, 0.1, SR)
    k = np.arange(int(0.2 * SR)) / SR
    return np.concatenate([y, np.sin(2 * np.pi * 70 * k) * np.exp(-k * 25) * 0.4])


def sx_arranque(SR, rng, dur):
    """Marcha que intenta y el motor que prende."""
    L = int(1.0 * SR); t = np.arange(L) / SR
    marcha = _filtro(np.maximum(0, np.sin(2 * np.pi * 9 * t)) ** 3 * rng.normal(0, 1, L) + 0.5 * np.maximum(0, np.sin(2 * np.pi * 9 * t)), 40, 1200, SR) * 0.4
    mot = _motor(SR, rng, 2.5, 1100, 0.5)
    mot *= np.concatenate([np.linspace(1.4, 0.8, int(0.5 * SR)), np.full(len(mot) - int(0.5 * SR), 0.8)])
    return np.concatenate([marcha, mot * _env(len(mot), 0.02, 0.6, SR)])


def sx_pajaros(SR, rng, dur):
    """Pájaros lejanos del amanecer (se cortan en el siguiente segmento con `mudo`)."""
    n = int((dur + 0.5) * SR); y = np.zeros(n)
    t = 0.2
    while t < dur:
        L = int(rng.uniform(0.08, 0.16) * SR); tk = np.arange(L) / SR
        f0 = rng.uniform(2800, 4200)
        c = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(np.pi * tk / tk[-1])) / SR) * np.sin(np.pi * tk / tk[-1]) * 0.06
        i0 = int(t * SR); y[i0:i0 + L] += c[:n - i0]
        t += rng.uniform(0.15, 0.6)
    return y


def sx_lluvia(SR, rng, dur):
    n = int((dur + 0.5) * SR)
    y = _filtro(rng.normal(0, 1, n), 800, 9000, SR) * 0.05
    gotas = (rng.random(n) < 0.0006) * rng.normal(0, 1, n)
    y += _filtro(gotas, 1500, 8000, SR) * 0.8
    return y * _env(n, 0.3, 0.4, SR)


SONIDOS = {"zumbido": sx_zumbido, "motor": sx_motor, "motor_lento": sx_motor_lento, "monedas": sx_monedas, "caja": sx_caja,
           "ventanilla": sx_ventanilla, "radio": sx_radio, "pluma": sx_pluma, "trailer": sx_trailer, "puerta": sx_puerta,
           "barrera": sx_barrera, "arranque": sx_arranque, "pajaros": sx_pajaros, "lluvia": sx_lluvia}
