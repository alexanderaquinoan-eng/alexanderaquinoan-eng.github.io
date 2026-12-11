"""Escenas, animación y sonidos de "Silba lejos" (el Silbón, llanos).

Personajes (siempre iguales):
  Yuli   = 17 años, piel morena, trenza larga negra, franela blanca holgada, pulsera roja de hilo (muñeca izq.).
  Ramón  = abuelo de 91 años, flaco y encorvado, sombrero de cogollo claro con cinta negra, bigote blanco,
           camisa beige manga larga abotonada hasta arriba, linterna amarilla vieja. Nunca se le ven los ojos.
  Silbón = silueta altísima y flaca, sombrero, saco al hombro. Nunca se ve entero ni con rostro.
Paleta: azul noche, verde negro del monte, ámbar del mechero y la linterna. Un solo foco por escena.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import escenas as S

W2, H2 = S.W2, S.H2

# ---------------- colores fijos ----------------
PAJA = (196, 172, 116)      # sombrero de cogollo
CINTA = (12, 10, 9)
CAMISA = (168, 152, 120)    # camisa beige
PANTALON = (36, 33, 31)
PIEL_A = (128, 92, 66)      # piel del abuelo
BIGOTE = (232, 230, 222)
PIEL_Y = (150, 104, 74)     # piel morena de Yuli
FRANELA = (214, 214, 220)
TRENZA = (10, 8, 8)
PULSERA = (200, 20, 24)
LINT_AM = (214, 178, 40)    # linterna amarilla
AMBAR = (255, 168, 78)
LUNA = (120, 140, 190)
MONTE = (4, 7, 9)


def rgba():
    return Image.new("RGBA", (W2, H2), (0, 0, 0, 0))


def cielo(top=(4, 7, 18), bot=(16, 24, 44), y_hor=1000, suelo=((9, 12, 18), (3, 4, 7))):
    img = S.vgrad(W2, H2, top, bot)
    g = S.vgrad(W2, H2 - y_hor, *suelo)
    img.paste(g, (0, y_hor))
    return img


def nubes(img, y0, y1, seed=3, col=(40, 52, 82), k=0.55):
    n = S.noise_layer(W2, H2, 160, 50, seed).point(lambda v: int(max(0, v - 120) * 2.2 * k))
    m = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(m).rectangle([0, y0, W2, y1], fill=255)
    m = ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(80)), n)
    return Image.composite(Image.new("RGB", (W2, H2), col), img, m)


def halo(img, x, y, r, col, k=1.0):
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([x - r, y - r, x + r, y + r], fill=col)
    return S.glow(img, lay, r * 1.6, k)


def pared(col, seed=1, top=None, bot=None):
    """Pared de bahareque: variación grande suave + grano fino (sin manchas)."""
    img = S.vgrad(W2, H2, top or col, bot or tuple(int(c * 0.55) for c in col))
    a = np.asarray(img, np.float32)
    g1 = np.asarray(S.noise_layer(W2, H2, 140, 40, seed), np.float32) / 255 - 0.5
    g2 = np.asarray(S.noise_layer(W2, H2, 5, 1.2, seed + 1), np.float32) / 255 - 0.5
    a *= (1 + 0.35 * g1 + 0.22 * g2)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def follaje(d, x0, y0, x1, y1, seed, n=60, hoja=(10, 26)):
    """Rama con hojitas finas (en vez de manchas)."""
    rr = random.Random(seed)
    d.line([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 30), (x1, y1)], fill=255, width=18)
    for k in range(n):
        t = rr.random()
        bx = x0 + (x1 - x0) * t; by = y0 + (y1 - y0) * t + 30 * math.sin(t * math.pi)
        a = rr.uniform(0.3, 2.8); L = rr.uniform(60, 190)
        ex_, ey_ = bx + L * math.cos(a) * 0.6, by + L * math.sin(a)
        d.line([(bx, by), (ex_, ey_)], fill=255, width=3)
        for j in range(5):
            u = 0.3 + 0.15 * j
            hx, hy = bx + (ex_ - bx) * u, by + (ey_ - by) * u
            q = rr.uniform(*hoja)
            b = a + rr.uniform(-1.2, 1.2)
            d.polygon([(hx, hy), (hx + q * math.cos(b - 0.35), hy + q * math.sin(b - 0.35) + q * 0.6),
                       (hx + q * 1.4 * math.cos(b), hy + q * 1.4 * math.sin(b) + q), (hx + q * math.cos(b + 0.35), hy + q * math.sin(b + 0.35) + q * 0.6)], fill=255)


def monte(d, y0, seed, x0=-60, x1=W2 + 60, alto=150, paso=(40, 90), r=(50, 120), fondo=H2):
    rr = random.Random(seed)
    x = x0
    while x < x1:
        q = rr.randint(*r)
        yy = y0 - rr.randint(0, alto)
        d.ellipse([x - q, yy - q * 0.8, x + q, yy + q * 0.9], fill=255)
        d.rectangle([x - q, yy, x + q, fondo], fill=255)
        x += rr.randint(*paso)


def palma(d, x, ybase, ytop, seed, ancho=16, r=150):
    """Palma de moriche: tronco fino un poco curvo y copa de hojas en abanico que caen."""
    rr = random.Random(seed)
    curva = rr.uniform(-40, 40)
    pts = []
    for k in range(21):
        t = k / 20
        pts.append((x + curva * math.sin(t * math.pi * 0.8), ybase + (ytop - ybase) * t))
    for k in range(20):
        w = int(ancho * (1 - 0.4 * k / 20)) + 2
        d.line([pts[k], pts[k + 1]], fill=255, width=w)
    cx, cy = pts[-1]
    for k in range(16):
        a = -math.pi + k * math.pi / 15 + rr.uniform(-0.1, 0.1)
        L = r * rr.uniform(0.7, 1.05)
        prev = (cx, cy)
        for j in range(1, 9):
            t = j / 8
            px = cx + math.cos(a) * L * t
            py = cy + math.sin(a) * L * t * 0.7 + (L * 0.55) * t * t   # cae hacia afuera
            d.line([prev, (px, py)], fill=255, width=max(2, int(12 * (1 - t)) + 2))
            if j > 2:
                for sgn in (-1, 1):
                    d.line([(px, py), (px + sgn * 10 * (1 - t) + math.cos(a) * 8, py + 22 * (1 - t * 0.5))], fill=255, width=2)
            prev = (px, py)
    d.ellipse([cx - 22, cy - 16, cx + 22, cy + 20], fill=255)


def pasto(d, ybase, seed, n=160, x0=-20, x1=W2 + 20, alto=(80, 260), grosor=(5, 14)):
    rr = random.Random(seed)
    for _ in range(n):
        x = rr.uniform(x0, x1); h = rr.uniform(*alto); g = rr.uniform(*grosor)
        lean = rr.uniform(-0.45, 0.45) * h
        yb = ybase + rr.uniform(0, 60)
        d.polygon([(x - g, yb), (x + g, yb), (x + lean * 0.55 + g * 0.3, yb - h * 0.6), (x + lean, yb - h)], fill=255)
    d.rectangle([x0, ybase + 40, x1, H2], fill=255)


def silueta(m, color, rim=None, luz=(1, -1), k=6, fuerza=1.0, blur=3, luzmap=None):
    """Capa RGBA de una silueta (máscara L) con su color y borde de luz."""
    img = Image.new("RGB", (W2, H2), color)
    u = np.asarray(m, np.float32) / 255
    if luzmap is not None: img = S.iluminar(img, luzmap)
    if rim: img = S.borde(img, u, luz, rim, k, fuerza, blur)
    out = img.convert("RGBA"); out.putalpha(m)
    return out


def mascara():
    m = Image.new("L", (W2, H2), 0)
    return m, ImageDraw.Draw(m)


def techo_palma(d, y1, seed, x0=-20, x1=W2 + 20):
    """Alero de techo de palma visto desde abajo: flecos colgando."""
    rr = random.Random(seed)
    d.rectangle([x0, 0, x1, y1 - 60], fill=255)
    for x in range(int(x0), int(x1), 9):
        L = rr.randint(30, 110)
        d.line([(x, y1 - 70), (x + rr.randint(-12, 12), y1 - 70 + L)], fill=255, width=rr.randint(4, 9))


def horcon(d, x, w=110, y0=0, y1=H2, seed=1):
    rr = random.Random(seed)
    pts_l = [(x - w / 2 + rr.uniform(-8, 8), y) for y in range(y0, y1 + 1, 120)]
    pts_r = [(x + w / 2 + rr.uniform(-8, 8), y) for y in range(y1, y0 - 1, -120)]
    d.polygon(pts_l + pts_r, fill=255)


def chinchorro_cuerdas(d, x0, y0, x1, y1, n=14, comba=120):
    for k in range(n):
        t = k / (n - 1)
        d.line([(x0, y0), ((x0 + x1) / 2 + (t - 0.5) * 140, (y0 + y1) / 2 + comba * 0.3), (x1 + (t - 0.5) * 260, y1 + t * 30)], fill=255, width=3)


def mechero(d, x, y, s=1.0):
    """Mechero de lata (cuerpo) en la máscara d. La llama se pinta aparte."""
    d.rounded_rectangle([x - 26 * s, y, x + 26 * s, y + 60 * s], 8, fill=255)
    d.rectangle([x - 6 * s, y - 16 * s, x + 6 * s, y], fill=255)
    d.line([(x, y + 60 * s), (x, y + 90 * s)], fill=255, width=4)


def llama(lay_d, x, y, s=1.0):
    lay_d.ellipse([x - 13 * s, y - 62 * s, x + 13 * s, y + 4 * s], fill=AMBAR)
    lay_d.ellipse([x - 6 * s, y - 34 * s, x + 6 * s, y], fill=(255, 238, 190))


def con_llama(img, x, y, s=1.0, k=1.0, r=260):
    lay = Image.new("RGB", (W2, H2), 0)
    llama(ImageDraw.Draw(lay), x, y, s)
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(2)))
    img = S.glow(img, lay, 26, 1.0 * k)
    return S.glow(img, lay, r, 1.5 * k)


def sprite_glow(r, col, pot=2.0):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    d = np.clip(1 - np.sqrt(x * x + y * y) / r, 0, 1) ** pot
    return d[..., None] * np.array(col, np.float32)


def sumar(im, spr, x, y, k):
    """Suma un sprite (float HxWx3) centrado en (x, y) a la imagen PIL (in place) con intensidad k."""
    h, w = spr.shape[:2]
    x0, y0 = int(x - w // 2), int(y - h // 2)
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W2, x0 + w), min(H2, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0 or k == 0: return
    reg = np.asarray(im.crop((ax0, ay0, ax1, ay1)), np.float32)
    reg += spr[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] * k
    im.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8)), (ax0, ay0))


# ---------------- el abuelo (de espaldas) ----------------
def abuelo_espalda(parts, cx, top, s=1.0, brazo="boca"):
    """Abuelo Ramón de espaldas: sombrero de cogollo con cinta negra, flaco, encorvado, camisa beige."""
    def P(x, y): return (cx + x * s, top + y * s)
    sh = S.capa(parts, CAMISA)
    sh.polygon([P(-140, 290), P(-60, 232), P(60, 232), P(150, 292), P(168, 720), P(-160, 720)], fill=255)
    sh.ellipse([*P(-150, 235), *P(150, 400)], fill=255)          # joroba
    if brazo == "boca":      # brazo derecho levantado, la mano en la boca (oculta por la cabeza)
        sh.polygon([P(110, 282), P(160, 292), P(262, 372), P(232, 410)], fill=255)    # brazo hacia afuera
        sh.polygon([P(232, 410), P(270, 366), P(118, 214), P(84, 248)], fill=255)     # antebrazo hacia la boca
        sh.ellipse([*P(222, 352), *P(280, 414)], fill=255)                             # codo
    elif brazo == "linterna":   # brazo derecho estirado hacia el monte
        sh.polygon([P(120, 292), P(160, 296), P(370, 395), P(352, 432)], fill=255)
    else:                     # brazo derecho colgando
        sh.polygon([P(118, 296), P(165, 300), P(190, 640), P(140, 648)], fill=255)
    sh.polygon([P(-125, 296), P(-165, 302), P(-188, 640), P(-140, 650)], fill=255)    # brazo izquierdo colgando
    pi = S.capa(parts, PIEL_A)
    pi.rectangle([*P(-34, 190), *P(34, 248)], fill=255)          # nuca
    pi.ellipse([*P(-64, 100), *P(64, 222)], fill=255)            # cabeza (atrás)
    pi.ellipse([*P(-195, 630), *P(-135, 700)], fill=255)          # mano izquierda
    if brazo == "boca": pi.ellipse([*P(58, 214), *P(112, 262)], fill=255)
    elif brazo == "linterna": pi.ellipse([*P(345, 385), *P(395, 435)], fill=255)
    else: pi.ellipse([*P(140, 630), *P(198, 700)], fill=255)
    cu = S.capa(parts, (150, 136, 106))
    cu.rectangle([*P(-46, 226), *P(46, 252)], fill=255)          # cuello de la camisa abotonada
    pa = S.capa(parts, PANTALON)
    pa.polygon([P(-160, 712), P(168, 712), P(150, 1500), P(10, 1500), P(0, 900), P(-10, 1500), P(-150, 1500)], fill=255)
    h = S.capa(parts, PAJA)
    h.ellipse([*P(-196, 84), *P(196, 136)], fill=255)            # ala
    h.rounded_rectangle([*P(-78, 0), *P(78, 104)], int(40 * s), fill=255)   # copa
    c = S.capa(parts, CINTA)
    c.rectangle([*P(-78, 70), *P(78, 94)], fill=255)


def linterna(d, x, y, s=1.0, ang=0.0):
    """Linterna de mano amarilla (vieja), dibujada en la máscara d. ang: hacia dónde apunta (rad)."""
    ca, sa = math.cos(ang), math.sin(ang)
    def R(px, py): return (x + px * ca - py * sa, y + px * sa + py * ca)
    d.polygon([R(-70 * s, -22 * s), R(30 * s, -22 * s), R(30 * s, 22 * s), R(-70 * s, 22 * s)], fill=255)
    d.polygon([R(30 * s, -34 * s), R(62 * s, -40 * s), R(62 * s, 40 * s), R(30 * s, 34 * s)], fill=255)


# =====================================================================
# 1. Sabana de noche: la casa del hato a lo lejos, corredor iluminado
# =====================================================================
SAB_LAMP = (600, 842)


def sabana_noche(arg=""):
    img = cielo((3, 6, 16), (18, 27, 50), 900)
    img = nubes(img, 150, 700, 3)
    img = halo(img, 930, 300, 70, (40, 50, 80), 0.8)          # luna tapada por nubes (luz secundaria)
    m, d = mascara()
    monte(d, 860, 5, alto=90, r=(40, 90))
    palma(d, 210, 880, 610, 1, 14, 120); palma(d, 1010, 880, 650, 2, 12, 110); palma(d, 330, 880, 700, 9, 10, 80)
    img.paste(silueta(m, MONTE, (60, 78, 120), (0.4, -1), 5, 0.9), (0, 0), m)
    # casa de bahareque con techo de palma y corredor
    m2, d2 = mascara()
    d2.polygon([(400, 800), (600, 712), (800, 800), (790, 820), (410, 820)], fill=255)   # techo de palma
    d2.rectangle([430, 812, 770, 905], fill=255)
    img.paste(silueta(m2, (16, 13, 12), (150, 110, 70), (0, 1), 4, 0.6), (0, 0), m2)
    d = ImageDraw.Draw(img)
    for x in (440, 520, 680, 760): d.rectangle([x - 5, 818, x + 5, 905], fill=(5, 4, 4))   # horcones
    d.rectangle([540, 828, 660, 905], fill=(46, 30, 18))     # corredor encendido
    d.rectangle([700, 832, 740, 900], fill=(4, 3, 3))         # puerta oscura
    d.line([(400, 800), (600, 712), (800, 800)], fill=(70, 55, 40), width=3)
    img = con_llama(img, SAB_LAMP[0], SAB_LAMP[1] + 20, 0.6, 0.9, 140)
    # sabana: camino hacia la casa y pasto
    d = ImageDraw.Draw(img)
    d.polygon([(585, 905), (615, 905), (760, H2), (420, H2)], fill=(14, 15, 18))
    m3, d3 = mascara()
    pasto(d3, 940, 3, 260, alto=(15, 60), grosor=(2, 4))
    img.paste(silueta(m3, (5, 7, 8)), (0, 0), m3)
    # capas cercanas: pasto alto abajo y una rama arriba a la izquierda
    c1, dc1 = mascara()
    pasto(dc1, 1880, 7, 140, alto=(150, 520), grosor=(6, 16))
    capa1 = silueta(c1, (3, 4, 5), (90, 110, 150), (0.3, -1), 6, 0.55)
    c2, dc2 = mascara()
    follaje(dc2, -60, 120, 420, 230, 4, 50)
    capa2 = silueta(c2, (2, 3, 4), (60, 70, 100), (1, 0.3), 4, 0.5)
    return img, {"capas": [(capa2, 0.55), (capa1, 0.85)], "lamp": SAB_LAMP, "lamp_r": 120}


# =====================================================================
# 2. La casa del hato de cerca: corredor, mechero, chinchorro
# =====================================================================
CASA_LAMP = (430, 760)


def casa_hato(arg=""):
    img = pared((58, 45, 34), 21)
    d = ImageDraw.Draw(img)
    rr = random.Random(5)
    for _ in range(18):
        x = rr.uniform(0, W2); y = rr.uniform(450, 1500)
        d.line([(x, y), (x + rr.uniform(-80, 80), y + rr.uniform(40, 140))], fill=(14, 10, 8), width=3)   # grietas
    for y in range(480, 1520, 170):
        d.line([(0, y), (W2, y + 6)], fill=(36, 28, 20), width=6)                                         # varas
    d.rectangle([700, 560, 930, 1420], fill=(5, 4, 4))           # puerta oscura (adentro)
    d.rectangle([690, 550, 940, 566], fill=(30, 22, 16))
    d.rectangle([0, 1500, W2, H2], fill=(22, 17, 13))            # piso de tierra
    # chinchorro colgado y recogido (a la derecha)
    m, dm = mascara()
    dm.line([(1000, 330), (1000, 470)], fill=255, width=6)
    for k in range(7):
        dm.line([(1000, 470), (1000 + k * 12 - 36, 640)], fill=255, width=3)
    dm.polygon([(950, 630), (1060, 630), (1110, 900), (1090, 1250), (1040, 1270), (990, 900)], fill=255)
    img.paste(silueta(m, (120, 104, 86), None), (0, 0), m)
    mm, dmm = mascara()
    mechero(dmm, *CASA_LAMP, 1.2)
    img.paste(silueta(mm, (60, 50, 36), (220, 160, 90), (0, -1), 3, 0.8), (0, 0), mm)
    img = S.iluminar(img, S.mapa_luz(0.22, [(CASA_LAMP[0], CASA_LAMP[1] + 100, 520, 650, 1.1)]))
    img = con_llama(img, CASA_LAMP[0], CASA_LAMP[1] - 16, 1.2, 1.0, 230)
    # capas: alero de palma arriba y horcón a la izquierda
    c1, d1 = mascara()
    techo_palma(d1, 360, 8)
    capa1 = silueta(c1, (10, 8, 7), (230, 150, 80), (0, 1), 7, 0.9)
    c2, d2 = mascara()
    horcon(d2, 120, 150, 0, H2, 3)
    capa2 = silueta(c2, (8, 6, 5), (230, 150, 80), (1, 0), 7, 0.9)
    return img, {"capas": [(capa1, 0.5), (capa2, 0.8)], "lamp": (CASA_LAMP[0], CASA_LAMP[1] - 40), "lamp_r": 260, "polilla": True}


# =====================================================================
# 3. Reloj de pared de madera (11:40) con péndulo
# =====================================================================
RELOJ_C = (594, 800)
PEND = (594, 1000)


def reloj_pared(arg="11:40"):
    hh, mm = (int(v) for v in (arg or "11:40").split(":"))
    img = pared((64, 50, 38), 31)
    d = ImageDraw.Draw(img)
    cx, cy = RELOJ_C
    d.rounded_rectangle([cx - 230, 570, cx + 230, 1220], 60, fill=(52, 30, 16))      # caja de madera
    d.pieslice([cx - 230, 540, cx + 230, 900], 180, 360, fill=(52, 30, 16))
    d.rounded_rectangle([cx - 200, 600, cx + 200, 1195], 40, outline=(80, 50, 26), width=6)
    d.ellipse([cx - 175, cy - 175, cx + 175, cy + 175], fill=(70, 46, 24))
    d.ellipse([cx - 160, cy - 160, cx + 160, cy + 160], fill=(196, 182, 150))       # carátula
    for k in range(60):
        a = k * math.pi / 30
        r0 = 140 if k % 5 else 122
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + 152 * math.sin(a), cy - 152 * math.cos(a))], fill=(30, 22, 16), width=3 if k % 5 else 7)
    fnum = S.font("DejaVuSerif-Bold.ttf", 34)
    for k in range(1, 13):
        a = k * math.pi / 6
        d.text((cx + 100 * math.sin(a), cy - 100 * math.cos(a)), str(k), font=fnum, fill=(30, 22, 16), anchor="mm")
    am = (mm / 60) * 2 * math.pi; ah = ((hh % 12) + mm / 60) / 12 * 2 * math.pi
    d.line([(cx, cy), (cx + 128 * math.sin(am), cy - 128 * math.cos(am))], fill=(14, 10, 8), width=8)
    d.line([(cx, cy), (cx + 82 * math.sin(ah), cy - 82 * math.cos(ah))], fill=(14, 10, 8), width=13)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(14, 10, 8))
    d.rectangle([cx - 150, 990, cx + 150, 1180], fill=(10, 7, 5))                    # ventana del péndulo
    img = S.iluminar(img, S.mapa_luz(0.16, [(250, 820, 560, 700, 1.15)]))            # mechero fuera de cuadro, a la izquierda
    # capa: el sombrero del abuelo colgado de un clavo, en primer plano a la derecha
    parts = []
    h = S.capa(parts, PAJA)
    h.ellipse([830, 860, 1260, 1000], fill=255)
    h.rounded_rectangle([930, 720, 1160, 900], 70, fill=255)
    c = S.capa(parts, CINTA)
    c.rectangle([930, 840, 1160, 878], fill=255)
    lay, u = S.rellenar(Image.new("RGB", (W2, H2), 0), parts)
    lay = S.iluminar(lay, S.mapa_luz(0.25, [(700, 900, 500, 400, 0.6)]))
    lay = S.borde(lay, u, (-1, -0.4), (255, 190, 110), 7, 1.0, 3)
    capa = lay.convert("RGBA"); capa.putalpha(Image.fromarray((u * 255).astype(np.uint8)))
    return img, {"capas": [(capa, 0.7)]}


# =====================================================================
# 4. El monte visto desde el corredor (variante "silbon": algo altísimo entre los árboles)
# =====================================================================
def _silbon(d, cx, top, s=1.0):
    """Silueta altísima y flaca con sombrero y saco al hombro. Sin rostro."""
    def P(x, y): return (cx + x * s, top + y * s)
    d.ellipse([*P(-110, 60), *P(110, 96)], fill=255)                  # ala del sombrero
    d.rounded_rectangle([*P(-48, 0), *P(48, 80)], int(22 * s), fill=255)
    d.ellipse([*P(-34, 74), *P(34, 160)], fill=255)                    # cabeza
    d.polygon([P(-22, 150), P(22, 150), P(70, 210), P(60, 760), P(-60, 760), P(-70, 210)], fill=255)   # torso flaco
    d.polygon([P(-66, 220), P(-50, 214), P(-120, 820), P(-138, 818)], fill=255)    # brazo larguísimo
    d.polygon([P(60, 214), P(76, 222), P(96, 520), P(80, 522)], fill=255)
    d.polygon([P(-55, 750), P(-10, 750), P(-30, 1700), P(-58, 1700)], fill=255)   # piernas
    d.polygon([P(10, 750), P(55, 750), P(60, 1700), P(32, 1700)], fill=255)
    # el saco colgando del hombro (a la espalda)
    d.line([P(40, 200), P(170, 330)], fill=255, width=max(3, int(10 * s)))
    d.ellipse([*P(110, 300), *P(260, 560)], fill=255)
    d.polygon([P(150, 300), P(200, 280), P(230, 330)], fill=255)


def monte_noche(arg=""):
    img = cielo((5, 9, 22), (30, 42, 74), 1000)
    img = nubes(img, 200, 860, 7, (54, 68, 104), 0.7)
    img = halo(img, 900, 470, 70, (70, 84, 126), 1.2)
    extra = {"capas": []}
    m, d = mascara()
    monte(d, 920, 11, alto=120, r=(50, 110))
    palma(d, 380, 940, 720, 3, 13, 105); palma(d, 980, 940, 760, 4, 11, 95)
    if arg == "silbon":                      # detrás de los árboles: el monte le tapa las piernas
        ms, ds = mascara()
        _silbon(ds, 760, 500, 0.7)
        ms = ImageChops.subtract(ms, m)
        extra["silbon"] = silueta(ms, (3, 4, 7), (50, 62, 96), (0.5, -1), 3, 0.7)
    img.paste(silueta(m, MONTE, (70, 90, 135), (0.4, -1), 5, 0.9), (0, 0), m)
    m3, d3 = mascara()
    pasto(d3, 1080, 13, 260, alto=(20, 90), grosor=(2, 5))
    d3.rectangle([0, 1120, W2, H2], fill=255)
    img.paste(silueta(m3, (6, 8, 10), (40, 50, 70), (0, -1), 3, 0.5), (0, 0), m3)
    # capas: horcones y alero del corredor (con luz ámbar del mechero que queda detrás de cámara)
    c1, d1 = mascara()
    techo_palma(d1, 300, 21)
    horcon(d1, 70, 150, 0, H2, 5); horcon(d1, 1130, 140, 0, H2, 6)
    d1.rectangle([0, 1700, W2, H2], fill=255)              # piso del corredor
    extra["capas"].append((silueta(c1, (9, 7, 6), (200, 130, 70), (0, 1), 8, 0.7), 0.75))
    c2, d2 = mascara()
    chinchorro_cuerdas(d2, 130, 700, -40, 1500, 10, 90)
    extra["capas"].append((silueta(c2, (14, 12, 10), (160, 110, 60), (1, 0), 3, 0.6), 0.9))
    return img, extra


# =====================================================================
# 5. El abuelo de espaldas silbando hacia el monte
# =====================================================================
AB_LAMP = (300, 540)


def abuelo_silba(arg=""):
    img = cielo((3, 6, 16), (20, 28, 52), 1080)
    img = nubes(img, 250, 900, 8)
    m, d = mascara()
    monte(d, 1050, 15, alto=110)
    palma(d, 900, 1060, 780, 7, 12, 100)
    img.paste(silueta(m, MONTE, (60, 78, 120), (0.3, -1), 5, 0.8), (0, 0), m)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1450, W2, H2], fill=(20, 15, 12))        # piso del corredor
    parts = []
    abuelo_espalda(parts, 600, 600, 1.05, "boca" if arg != "baja" else "abajo")
    img, u = S.rellenar(img, parts)
    mm, dmm = mascara()
    dmm.line([(AB_LAMP[0], 0), (AB_LAMP[0], AB_LAMP[1])], fill=255, width=4)
    mechero(dmm, AB_LAMP[0], AB_LAMP[1], 1.0)
    img.paste(silueta(mm, (50, 40, 30), (230, 160, 90), (0, -1), 3, 0.8), (0, 0), mm)
    img = S.iluminar(img, S.mapa_luz(0.1, [(AB_LAMP[0], AB_LAMP[1] + 60, 300, 420, 0.95)]))
    img = S.borde(img, u, (-1, -0.5), (255, 170, 90), 8, 1.2, 3)
    img = con_llama(img, AB_LAMP[0], AB_LAMP[1] - 12, 1.0, 1.0, 220)
    c1, d1 = mascara()
    techo_palma(d1, 330, 31)
    horcon(d1, 1100, 150, 0, H2, 9)
    capa1 = silueta(c1, (9, 7, 6), (230, 150, 80), (-1, 1), 8, 0.8)
    c2, d2 = mascara()
    chinchorro_cuerdas(d2, -20, 380, 300, 1500, 12, 140)
    capa2 = silueta(c2, (24, 20, 16), (220, 150, 80), (0, -1), 3, 0.6)
    return img, {"capas": [(capa1, 0.6), (capa2, 0.9)], "lamp": (AB_LAMP[0], AB_LAMP[1] - 40), "lamp_r": 240, "hombros": (600, 900)}


# =====================================================================
# 6. El abuelo de frente (3/4): "Así lo espanto, mija". Ojos siempre en la sombra del sombrero.
# =====================================================================
CARA_BOCA = (640, 940)


def abuelo_cara(arg=""):
    img = S.vgrad(W2, H2, (14, 11, 10), (6, 5, 5))
    d = ImageDraw.Draw(img)
    d.rectangle([880, 300, 1188, 1500], fill=(8, 12, 22))     # el monte por la puerta, al fondo
    parts = []
    cx = 620
    sh = S.capa(parts, CAMISA)
    sh.polygon([(cx - 300, 1130), (cx - 110, 1030), (cx + 120, 1030), (cx + 330, 1140), (cx + 380, H2), (cx - 360, H2)], fill=255)
    pi = S.capa(parts, PIEL_A)
    pi.polygon([(cx - 62, 960), (cx + 72, 960), (cx + 66, 1060), (cx - 54, 1060)], fill=255)   # cuello flaco
    pi.ellipse([cx - 120, 700, cx + 130, 1010], fill=255)         # cara (3/4)
    pi.ellipse([cx + 98, 800, cx + 150, 880], fill=255)           # oreja
    cu = S.capa(parts, (150, 136, 106))
    cu.polygon([(cx - 80, 1030), (cx, 1080), (cx + 92, 1030), (cx + 70, 1000), (cx, 1040), (cx - 60, 1000)], fill=255)
    h = S.capa(parts, PAJA)
    h.ellipse([cx - 330, 690, cx + 340, 800], fill=255)
    h.rounded_rectangle([cx - 150, 520, cx + 150, 740], 80, fill=255)
    c = S.capa(parts, CINTA)
    c.rectangle([cx - 150, 690, cx + 150, 730], fill=255)
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    # sombra del ala sobre los ojos (nunca se ven)
    d.polygon([(cx - 125, 790), (cx + 135, 790), (cx + 128, 880), (cx - 118, 872)], fill=(18, 12, 9))
    # nariz, arrugas, bigote blanco
    d.polygon([(cx + 16, 840), (cx + 52, 905), (cx + 20, 915)], fill=(100, 70, 50))
    for k in range(3):
        d.arc([cx - 110 + k * 8, 880 + k * 18, cx - 10, 990 + k * 10], 120, 200, fill=(80, 56, 40), width=3)
    d.chord([cx - 50, 900, cx + 110, 975], 180, 360, fill=BIGOTE)
    d.polygon([(cx - 50, 938), (cx - 70, 965), (cx - 30, 950)], fill=BIGOTE)
    d.polygon([(cx + 110, 938), (cx + 125, 965), (cx + 90, 950)], fill=BIGOTE)
    for k in range(4):                                         # botones hasta arriba
        d.ellipse([cx - 6, 1080 + k * 110, cx + 6, 1092 + k * 110], fill=(90, 80, 60))
    LAMPC = (180, 1180)
    img = S.iluminar(img, S.mapa_luz(0.07, [(LAMPC[0] + 260, LAMPC[1] - 260, 330, 380, 1.0)]))
    img = S.borde(img, u, (-1, 0.2), (255, 170, 90), 8, 1.2, 3)
    img = con_llama(img, LAMPC[0], LAMPC[1], 0.9, 0.8, 200)
    c1, d1 = mascara()
    chinchorro_cuerdas(d1, -40, 1500, 520, 2200, 16, 60)
    d1.polygon([(-20, 1780), (400, 1900), (700, H2), (-20, H2)], fill=255)
    capa = silueta(c1, (196, 194, 200), None)                  # borde del chinchorro de Yuli (cerca)
    capa = Image.fromarray((np.asarray(capa).astype(np.float32) * np.array([0.25, 0.22, 0.2, 1])).astype(np.uint8), "RGBA")
    return img, {"capas": [(capa, 0.9)], "lamp": (LAMPC[0], LAMPC[1] - 30), "lamp_r": 200, "boca": CARA_BOCA}


# =====================================================================
# 7. El chinchorro en el corredor, de cara al monte ("yuli": ella acostada, ojos abiertos)
# =====================================================================
CH_ANCLA = (594, 640)
YULI_OJO = (440, 905)


def _hamaca(con_yuli):
    """Chinchorro (con o sin Yuli) en capa RGBA recortada, para balancearlo en animar."""
    parts = []
    t = S.capa(parts, (182, 176, 170))
    t.line([(130, 650), (300, 900)], fill=255, width=6); t.line([(1060, 650), (890, 900)], fill=255, width=6)
    for k in range(9):                                       # cuerdas (brazos del chinchorro)
        t.line([(130, 650), (260 + k * 8, 880 + k * 6)], fill=255, width=2)
        t.line([(1060, 650), (930 - k * 8, 880 + k * 6)], fill=255, width=2)
    t.chord([240, 760, 950, 1160], 0, 180, fill=255)
    t.polygon([(240, 900), (950, 900), (950, 960), (240, 960)], fill=255)
    if con_yuli:
        cx = 430
        fr = S.capa(parts, FRANELA)
        fr.ellipse([500, 880, 820, 1010], fill=255)
        tr = S.capa(parts, TRENZA)
        tr.ellipse([cx - 92, 830, cx + 70, 960], fill=255)               # pelo
        for k in range(10):                                              # trenza colgando fuera del chinchorro
            y = 960 + k * 36
            tr.ellipse([cx - 60 + 6 * math.sin(k), y, cx - 18 + 6 * math.sin(k), y + 44], fill=255)
        pi = S.capa(parts, PIEL_Y)
        pi.ellipse([cx - 60, 850, cx + 90, 975], fill=255)               # cara (de lado, mirando al monte)
        pi.polygon([(cx + 86, 900), (cx + 116, 930), (cx + 84, 940)], fill=255)   # nariz
        pi.polygon([(560, 960), (600, 960), (612, 1150), (575, 1152)], fill=255)  # brazo izquierdo colgando
        pi.ellipse([560, 1140, 620, 1200], fill=255)
        pu = S.capa(parts, PULSERA)
        pu.rectangle([570, 1118, 614, 1132], fill=255)
        bo = S.capa(parts, (182, 176, 170))                              # tela del chinchorro que la envuelve
        bo.chord([300, 930, 960, 1110], 0, 180, fill=255)
        bo.polygon([(640, 900), (950, 900), (950, 960), (640, 975)], fill=255)
    lay, u = S.rellenar(Image.new("RGB", (W2, H2), 0), parts)
    lay = S.iluminar(lay, S.mapa_luz(0.2, [(900, 600, 420, 500, 0.35)]))
    lay = Image.fromarray(np.clip(np.asarray(lay, np.float32) * np.array([0.85, 0.92, 1.12]), 0, 255).astype(np.uint8))
    lay = S.borde(lay, u, (1, -1), (150, 170, 220), 6, 1.0, 3)
    d = ImageDraw.Draw(lay)
    if con_yuli:
        ex, ey = YULI_OJO
        d.ellipse([ex - 22, ey - 12, ex + 26, ey + 12], fill=(205, 205, 215))
        d.ellipse([ex + 2, ey - 10, ex + 22, ey + 10], fill=(18, 12, 10))
        d.ellipse([ex + 10, ey - 7, ex + 16, ey - 1], fill=(240, 240, 255))
        d.arc([ex - 26, ey - 24, ex + 30, ey + 4], 200, 340, fill=(10, 8, 8), width=4)   # ceja
        d.line([(380 + 20, 958), (440, 952)], fill=(70, 40, 30), width=3)                  # boca
    a = Image.fromarray((u * 255).astype(np.uint8))
    out = lay.convert("RGBA"); out.putalpha(a)
    box = (60, 560, 1130, 1500)
    return out.crop(box), box


def chinchorro_corredor(arg=""):
    img = cielo((3, 6, 16), (20, 30, 56), 1020)
    img = nubes(img, 200, 820, 9)
    img = halo(img, 950, 420, 64, (60, 72, 110), 1.0)          # luna (único foco)
    m, d = mascara()
    monte(d, 980, 19, alto=120, r=(50, 110))
    palma(d, 880, 1000, 760, 6, 12, 100)
    img.paste(silueta(m, MONTE, (70, 90, 135), (0.4, -1), 5, 0.9), (0, 0), m)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1300, W2, H2], fill=(12, 11, 12))         # piso del corredor
    hamaca, box = _hamaca(arg == "yuli")
    c1, d1 = mascara()
    techo_palma(d1, 300, 41)
    horcon(d1, 90, 150, 0, H2, 11); horcon(d1, 1100, 150, 0, H2, 12)
    capa1 = silueta(c1, (8, 8, 9), (90, 110, 160), (1, 0.2), 7, 0.7)
    return img, {"capas": [(capa1, 0.65)], "hamaca": hamaca, "box": box, "yuli": arg == "yuli"}


# =====================================================================
# 8. La pared de fotos: siete entierros, una vela y un clavo vacío
# =====================================================================
FOTOS = [(250, 730, "h"), (470, 720, "h"), (700, 732, "h"), (920, 724, "h"),
         (330, 975, "a"), (560, 967, "h"), (790, 979, "m")]
CLAVO = (1000, 960)
VELA = (594, 1110)


def _retrato(w, h, tipo, seed):
    rr = random.Random(seed)
    im = Image.new("RGB", (w, h), (128, 110, 84))
    d = ImageDraw.Draw(im)
    cx = w // 2 + rr.randint(-8, 8)
    c = (52, 42, 32)
    d.ellipse([cx - 40, 46, cx + 40, 140], fill=c)
    d.polygon([(cx - 95, h), (cx - 80, 160), (cx + 80, 160), (cx + 95, h)], fill=c)
    d.rectangle([cx - 20, 130, cx + 20, 170], fill=c)
    if tipo == "h":                 # hermanos: sombrero llanero
        d.ellipse([cx - 78, 50, cx + 78, 78], fill=(40, 32, 24)); d.rounded_rectangle([cx - 38, 14, cx + 38, 64], 14, fill=(40, 32, 24))
    elif tipo == "a":               # abuela: moño
        d.ellipse([cx - 26, 22, cx + 26, 66], fill=c)
    else:                           # mamá: pelo largo
        d.polygon([(cx - 48, 70), (cx + 48, 70), (cx + 62, 200), (cx - 62, 200)], fill=c)
    im = Image.fromarray(np.clip(np.asarray(im, np.float32) * (0.85 + 0.3 * np.asarray(S.noise_layer(w, h, 12, 2, seed), np.float32)[..., None] / 255), 0, 255).astype(np.uint8))
    return im


def fotos_pared(arg=""):
    img = pared((62, 48, 36), 41)
    d = ImageDraw.Draw(img)
    marcos = []
    for k, (x, y, tipo) in enumerate(FOTOS):
        w, h = 170, 220
        d.rectangle([x - w // 2 - 16, y - h // 2 - 16, x + w // 2 + 16, y + h // 2 + 16], fill=(34, 22, 12))
        img.paste(_retrato(w, h, tipo, k + 3), (x - w // 2, y - h // 2))
        d.polygon([(x + w // 2 - 50, y - h // 2 - 16), (x + w // 2 + 16, y - h // 2 - 16), (x + w // 2 + 16, y - h // 2 + 50)], fill=(4, 3, 3))   # cinta de luto
        d.line([(x, y - h // 2 - 16), (x, y - h // 2 - 60)], fill=(20, 14, 10), width=3)
        marcos.append((x - w // 2 - 16, y - h // 2 - 16, x + w // 2 + 16, y + h // 2 + 16))
    d.ellipse([CLAVO[0] - 7, CLAVO[1] - 7, CLAVO[0] + 7, CLAVO[1] + 7], fill=(90, 80, 70))   # el clavo vacío
    d.rectangle([150, 1160, 1040, 1190], fill=(30, 20, 12))                                   # repisa
    d.rectangle([VELA[0] - 26, VELA[1], VELA[0] + 26, 1162], fill=(190, 176, 150))            # vela
    img = S.iluminar(img, S.mapa_luz(0.14, [(VELA[0], VELA[1] - 200, 520, 520, 1.2)]))
    img = con_llama(img, VELA[0], VELA[1] - 4, 0.75, 1.0, 230)
    c1, d1 = mascara()
    chinchorro_cuerdas(d1, -30, 200, 160, 2200, 12, 40)
    d1.polygon([(1110, 0), (W2, 0), (W2, H2), (1080, H2)], fill=255)
    capa = silueta(c1, (16, 12, 10), (220, 150, 80), (1, 0), 4, 0.6)
    return img, {"capas": [(capa, 0.85)], "lamp": (VELA[0], VELA[1] - 30), "lamp_r": 230, "marcos": marcos}


# =====================================================================
# 9. El abuelo en la orilla del corredor con la linterna hacia el monte
# =====================================================================
LP_MANO = (800, 1030)


def abuelo_puerta(arg=""):
    img = cielo((3, 6, 16), (18, 26, 50), 1080)
    img = nubes(img, 250, 900, 12)
    m, d = mascara()
    monte(d, 1060, 23, alto=110)
    palma(d, 1000, 1070, 800, 8, 12, 100)
    img.paste(silueta(m, MONTE, (60, 78, 120), (0.3, -1), 5, 0.8), (0, 0), m)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1460, W2, H2], fill=(14, 12, 11))
    parts = []
    abuelo_espalda(parts, 430, 620, 1.0, "linterna")
    img, u = S.rellenar(img, parts)
    ml, dl = mascara()
    linterna(dl, *LP_MANO, 1.0, -0.2)
    img.paste(silueta(ml, LINT_AM, (255, 230, 120), (1, 0), 3, 0.9), (0, 0), ml)
    img = S.iluminar(img, S.mapa_luz(0.09, [(LP_MANO[0] - 120, LP_MANO[1] - 40, 300, 320, 0.8)]))
    img = S.borde(img, u, (1, -0.3), (255, 220, 140), 8, 1.2, 3)
    c1, d1 = mascara()
    techo_palma(d1, 320, 51)
    horcon(d1, 80, 150, 0, H2, 13)
    capa1 = silueta(c1, (9, 7, 6), (180, 140, 80), (1, 1), 8, 0.6)
    return img, {"capas": [(capa1, 0.7)], "mano": LP_MANO}


# =====================================================================
# 10. POV desde el chinchorro: la linterna directo a la cámara
# =====================================================================
POV_LUZ = (610, 880)


def linterna_pov(arg=""):
    img = S.vgrad(W2, H2, (6, 8, 16), (3, 3, 6))
    parts = []
    abuelo_espalda(parts, 600, 560, 1.12, "abajo")   # de frente parece igual: sombrero y silueta, sin cara
    img, u = S.rellenar(img, parts)
    img = Image.fromarray((np.asarray(img, np.float32) * 0.18).astype(np.uint8))
    img = S.borde(img, u, None, (255, 220, 150), 6, 0.9, 4)
    ml, dl = mascara()
    linterna(dl, POV_LUZ[0] - 30, POV_LUZ[1], 0.9, 0.0)
    img.paste(silueta(ml, (60, 50, 14), None), (0, 0), ml)
    c1, d1 = mascara()
    d1.chord([-500, 1640, 1700, 2900], 180, 360, fill=255)            # borde del chinchorro (POV)
    chinchorro_cuerdas(d1, 1250, 300, 900, 1720, 12, 60)
    capa = silueta(c1, (22, 20, 20), (255, 225, 160), (0, -1), 9, 1.1)
    dc = ImageDraw.Draw(capa)
    for x in range(-200, 1400, 26):                                   # hilos del tejido
        dc.line([(x, 1700), (x + 120, H2)], fill=(34, 31, 30, 255), width=4)
    capa.putalpha(c1)
    return img, {"capas": [(capa, 0.9)]}


# =====================================================================
# 11. El Silbón entre los árboles (más alto que la palma, con el saco)
# =====================================================================
SILBON = (640, 650)


def silbon_monte(arg=""):
    img = cielo((4, 7, 18), (30, 40, 70), 1500)
    img = nubes(img, 300, 1300, 13, (54, 66, 100), 0.8)
    img = halo(img, 640, 820, 160, (40, 50, 84), 0.9)            # cielo un poco más claro detrás de él
    m, d = mascara()
    _silbon(d, SILBON[0], SILBON[1], 0.9)
    img.paste(silueta(m, (2, 3, 5), (70, 84, 130), (0, -1), 3, 0.8), (0, 0), m)
    m2, d2 = mascara()
    monte(d2, 1400, 33, alto=260, r=(80, 160), paso=(70, 140))
    palma(d2, 300, 1500, 900, 5, 18, 150); palma(d2, 960, 1500, 980, 14, 16, 130)
    img.paste(silueta(m2, MONTE, (60, 76, 120), (0.3, -1), 6, 0.7), (0, 0), m2)
    c1, d1 = mascara()
    pasto(d1, 1900, 17, 150, alto=(200, 620), grosor=(6, 18))
    capa1 = silueta(c1, (3, 4, 5), (70, 90, 140), (0, -1), 6, 0.5)
    c2, d2 = mascara()
    follaje(d2, W2 + 60, 110, 760, 260, 6, 55)
    capa2 = silueta(c2, (2, 3, 4), (60, 70, 100), (-1, 0.3), 4, 0.5)
    return img, {"capas": [(capa2, 0.5), (capa1, 0.85)]}


# =====================================================================
# 12. El abuelo de espaldas contra el mechero, apaga la linterna
# =====================================================================
AP_LAMP = (760, 640)
AP_LINT = (775, 1350)


def abuelo_apaga(arg=""):
    img = cielo((3, 5, 14), (14, 20, 40), 1080)
    m, d = mascara()
    monte(d, 1050, 41, alto=110)
    img.paste(silueta(m, MONTE, (50, 64, 100), (0.3, -1), 4, 0.7), (0, 0), m)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1450, W2, H2], fill=(14, 11, 9))
    mm, dmm = mascara()
    dmm.line([(AP_LAMP[0], 0), (AP_LAMP[0], AP_LAMP[1])], fill=255, width=4)
    mechero(dmm, AP_LAMP[0], AP_LAMP[1], 1.0)
    img.paste(silueta(mm, (50, 40, 30), (230, 160, 90), (0, -1), 3, 0.8), (0, 0), mm)
    img = S.iluminar(img, S.mapa_luz(0.25, [(AP_LAMP[0], AP_LAMP[1] + 120, 420, 560, 1.0)]))
    img = con_llama(img, AP_LAMP[0], AP_LAMP[1] - 12, 1.0, 1.0, 240)
    parts = []
    abuelo_espalda(parts, 560, 560, 1.18, "abajo")
    lay, u = S.rellenar(Image.new("RGB", (W2, H2), 0), parts)
    lay = Image.fromarray((np.asarray(lay, np.float32) * 0.07).astype(np.uint8))   # contraluz: casi negro
    lay = S.borde(lay, u, None, (255, 170, 90), 7, 1.1, 4)
    ab = lay.convert("RGBA"); ab.putalpha(Image.fromarray((u * 255).astype(np.uint8)))
    ml, dl = mascara()
    linterna(dl, *AP_LINT, 0.9, math.pi / 2)
    ab.paste(silueta(ml, (70, 58, 14), (255, 200, 90), (1, -1), 3, 0.6), (0, 0), ml)
    c1, d1 = mascara()
    techo_palma(d1, 300, 61)
    capa1 = silueta(c1, (9, 7, 6), (230, 150, 80), (0, 1), 8, 0.9)
    return img, {"capas": [(ab, 0.35), (capa1, 0.7)], "lamp": (AP_LAMP[0], AP_LAMP[1] - 40), "lamp_r": 240, "lint": AP_LINT}


ESCENAS = {"sabana_noche": sabana_noche, "casa_hato": casa_hato, "reloj_pared": reloj_pared, "monte_noche": monte_noche,
           "abuelo_silba": abuelo_silba, "abuelo_cara": abuelo_cara, "chinchorro_corredor": chinchorro_corredor,
           "fotos_pared": fotos_pared, "abuelo_puerta": abuelo_puerta, "linterna_pov": linterna_pov,
           "silbon_monte": silbon_monte, "abuelo_apaga": abuelo_apaga}

FOCO = {"sabana_noche": (600, 830), "casa_hato": (430, 760), "reloj_pared": (594, 800), "monte_noche": (760, 700),
        "abuelo_silba": (620, 760), "abuelo_cara": (630, 880), "chinchorro_corredor": (470, 900),
        "fotos_pared": CLAVO, "abuelo_puerta": (700, 940), "linterna_pov": POV_LUZ, "silbon_monte": (660, 760),
        "abuelo_apaga": (620, 760)}
LINTERNA = {"linterna_pov": (POV_LUZ, 40)}


# ---------------- animación ----------------
_SPR = {}


def _spr(nombre, r, col, pot=2.0):
    if nombre not in _SPR: _SPR[nombre] = sprite_glow(r, col, pot)
    return _SPR[nombre]


def _parpadeo(tt, seed=0.0):
    return 0.55 + 0.25 * math.sin(tt * 9.1 + seed) * math.sin(tt * 3.7 + 1.3 * seed) + 0.2 * math.sin(tt * 17.3 + seed)


def _cocuyos(im, tt, zona, n=14, seed=5):
    rr = random.Random(seed)
    spr = _spr("cocuyo", 16, (170, 230, 110), 2.4)
    x0, y0, x1, y1 = zona
    for k in range(n):
        x = rr.uniform(x0, x1) + 30 * math.sin(tt * 0.4 + k); y = rr.uniform(y0, y1) + 18 * math.sin(tt * 0.6 + k * 2)
        ph = (tt * rr.uniform(0.25, 0.5) + rr.random()) % 1.0
        if ph < 0.22: sumar(im, spr, x, y, math.sin(ph / 0.22 * math.pi))


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    base_n = nombre.split(":")[0]
    im = base.copy()
    ex = extra if isinstance(extra, dict) else {}
    # mechero / vela vivos (la luz respira y tiembla)
    if "lamp" in ex:
        k = _parpadeo(tt, len(base_n))
        sumar(im, _spr(("lamp", ex["lamp_r"]), ex["lamp_r"], (90, 50, 18), 1.6), *ex["lamp"], k)
    if base_n == "sabana_noche":
        _cocuyos(im, tt, (60, 930, 1130, 1500), 18, 3)
    elif base_n == "casa_hato":            # una polilla da vueltas alrededor del mechero
        lx, ly = CASA_LAMP
        a = tt * 5.3
        x, y = lx + 120 * math.cos(a) + 20 * math.sin(tt * 13), ly - 60 + 70 * math.sin(a * 1.3)
        ImageDraw.Draw(im).ellipse([x - 7, y - 5, x + 7, y + 5], fill=(12, 9, 7))
    elif base_n == "reloj_pared":          # el péndulo
        d = ImageDraw.Draw(im)
        a = 0.22 * math.sin(2 * math.pi * tt / 1.6)
        px, py = PEND
        bx, by = px + 150 * math.sin(a), py + 150 * math.cos(a)
        d.line([(px, py - 10), (bx, by)], fill=(90, 70, 30), width=6)
        d.ellipse([bx - 34, by - 34, bx + 34, by + 34], fill=(150, 112, 44))
        d.ellipse([bx - 18, by - 20, bx + 4, by - 2], fill=(210, 170, 90))
    elif base_n in ("monte_noche",):
        if "silbon" in ex:                 # aparece despacio entre los árboles
            a = 0.15 + 0.85 * _ease(p * 1.4)
            sil = ex["silbon"]
            if a < 0.99:
                sil = sil.copy(); sil.putalpha(sil.getchannel("A").point(lambda v: int(v * a)))
            im.paste(sil, (0, 0), sil)
        _cocuyos(im, tt, (150, 1000, 1050, 1350), 10, 9)
    elif base_n == "abuelo_silba" and "sfx:dos_notas" in " ".join(flags):
        pass
    elif base_n == "abuelo_cara":         # el bigote se mueve al hablar
        hablando = h0 < ts < h0 + hd
        if hablando and int(ts * 9) % 2 == 0:
            bx, by = CARA_BOCA
            d = ImageDraw.Draw(im)
            d.ellipse([bx - 50, by + 22, bx + 50, by + 40], fill=(14, 8, 6))
            d.chord([bx - 70, by - 40, bx + 90, by + 30], 180, 360, fill=(170, 166, 158))
    elif base_n == "chinchorro_corredor":   # el chinchorro se mece; Yuli abre los ojos
        ham = ex["hamaca"]
        bx0, by0 = ex["box"][:2]
        if ex["yuli"]:
            ham = ham.copy(); d = ImageDraw.Draw(ham)
            exx, eyy = YULI_OJO[0] - bx0, YULI_OJO[1] - by0
            cerrado = ("abre" in flags and ts < max(0.6, h0 + hd * 0.35)) or (tt % 3.3) < 0.13
            mira = 6 * math.tanh(3 * math.sin(tt * 1.7)) if "mira" in flags else 0
            if cerrado:
                d.ellipse([exx - 24, eyy - 14, exx + 28, eyy + 14], fill=(110, 76, 56))
                d.arc([exx - 22, eyy - 6, exx + 26, eyy + 10], 10, 170, fill=(20, 12, 10), width=4)
            elif mira:
                d.ellipse([exx - 22, eyy - 12, exx + 26, eyy + 12], fill=(205, 205, 215))
                d.ellipse([exx + 2 + mira, eyy - 10, exx + 22 + mira, eyy + 10], fill=(18, 12, 10))
        ang = 2.2 * math.sin(2 * math.pi * tt / 3.4)
        r = ham.rotate(ang, resample=Image.BICUBIC, center=(CH_ANCLA[0] - bx0, CH_ANCLA[1] - by0 - 200))
        im.paste(r, (bx0, by0), r)
    elif base_n == "fotos_pared" and "foto_a_foto" in flags:   # cada foto se ilumina con su golpe
        n = len(ex["marcos"])
        k = int(min(n - 1, max(0, (ts - 0.25) / max(0.3, (info["habla"][0] + info["habla"][1]) / n))))
        if ts >= 0.25:
            x0, y0, x1, y1 = ex["marcos"][k]
            reg = np.asarray(im.crop((x0, y0, x1, y1)), np.float32) * 1.7 + 12
            im.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8)), (x0, y0))
    elif base_n == "abuelo_puerta":       # el haz de la linterna: hacia el monte, y con `gira` hacia ti
        mx, my = ex["mano"]
        g = _ease((p - 0.2) / 0.7) if "gira" in flags else 0.0
        ang = -0.32 + g * 2.3                  # de apuntar al monte (derecha) a voltear hacia ella (abajo-izquierda)
        L = 1500 * (1 - 0.85 * g)
        lay = Image.new("RGB", (W2 // 4, H2 // 4), 0)
        dl = ImageDraw.Draw(lay)
        sx, sy = (mx + 60 * math.cos(ang)) / 4, (my + 60 * math.sin(ang)) / 4
        for w, c in ((0.26, 55), (0.16, 95), (0.08, 150)):
            w = w * (1 + 1.5 * g)
            dl.polygon([(sx, sy), (sx + L / 4 * math.cos(ang - w), sy + L / 4 * math.sin(ang - w)),
                        (sx + L / 4 * math.cos(ang + w), sy + L / 4 * math.sin(ang + w))], fill=(c, int(c * 0.92), int(c * 0.7)))
        lay = lay.filter(ImageFilter.GaussianBlur(5)).resize((W2, H2), Image.BILINEAR)
        im = ImageChops.add(im, lay)
        hx, hy = mx + 60 * math.cos(ang), my + 60 * math.sin(ang)
        sumar(im, _spr("lint", 120, (255, 236, 170), 2.0), hx, hy, 1.2 + 1.5 * g)
        if g > 0: sumar(im, _spr("lintg", 420, (255, 240, 200), 1.8), hx, hy, 1.4 * g ** 2)   # casi te da en la cara
    elif base_n == "linterna_pov":
        k = 1.0 + 0.6 * math.exp(-ts * 3) + 0.1 * math.sin(tt * 23)
        sumar(im, _spr("pov", 260, (255, 240, 200), 1.6), *POV_LUZ, k)
    elif base_n == "silbon_monte":        # el saco se mece apenas; la niebla del render hace el resto
        pass
    elif base_n == "abuelo_apaga":
        lx, ly = ex["lint"]
        clic = h0 + hd * 0.32
        if "clic" in flags and ts < clic:
            lay = Image.new("RGB", (W2 // 4, H2 // 4), 0)
            dl = ImageDraw.Draw(lay)
            sx, sy = lx / 4, (ly + 70) / 4
            dl.polygon([(sx, sy), (sx - 90, sy + 150), (sx + 90, sy + 150)], fill=(120, 105, 70))
            lay = lay.filter(ImageFilter.GaussianBlur(8)).resize((W2, H2), Image.BILINEAR)
            im = ImageChops.add(im, lay)
            sumar(im, _spr("lint2", 60, (255, 236, 170), 2.0), lx, ly + 70, 1.2)
    return im


# ---------------- sonidos ----------------
def _env(n, a=0.01, r=0.05, SR=44100):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _filtro(x, lo, hi, SR=44100):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def _eco(x, SR, secs=1.4, mix=0.45, seed=3):
    rng = np.random.default_rng(seed)
    L = int(secs * SR)
    ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR * 3.2)
    n = len(x) + L; nf = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:n]
    y = y / (np.abs(y).max() + 1e-9) * (np.abs(x).max() + 1e-9)
    out = np.concatenate([x, np.zeros(L)]) * (1 - mix) + y * mix
    return out


def _silbo(SR, rng, notas, dur_nota=0.42, glide=0.08, amp=0.5, aire=0.25):
    """Silbido humano: seno con vibrato y aire, que se desliza entre notas."""
    n = int(len(notas) * dur_nota * SR)
    t = np.arange(n) / SR
    f = np.zeros(n)
    for k, m in enumerate(notas):
        i0 = int(k * dur_nota * SR); i1 = min(n, int((k + 1) * dur_nota * SR))
        f0 = 440 * 2 ** ((notas[k - 1] - 69) / 12) if k else 440 * 2 ** ((m - 69) / 12) * 0.94
        f1 = 440 * 2 ** ((m - 69) / 12)
        g = np.clip((t[i0:i1] - k * dur_nota) / glide, 0, 1)
        f[i0:i1] = f0 + (f1 - f0) * g
    f *= 1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tono = np.sin(ph) + 0.08 * np.sin(2 * ph)
    soplo = _filtro(rng.normal(0, 1, n), 1500, 6000, SR) * aire
    env = _env(n, 0.05, 0.04, SR) * (0.8 + 0.2 * np.sin(2 * np.pi * t / dur_nota - 1.5))
    return amp * (tono + soplo) * env


def sx_silbido_lejos(SR, rng, dur):
    """Do-re-mi-fa-sol-la-si subiendo, lejano, con eco; se corta en seco."""
    s = _silbo(SR, rng, [72, 74, 76, 77, 79, 81, 83], 0.36, 0.07, 0.5, 0.15)
    s = _filtro(s, 300, 3200, SR) * 0.55
    s = _eco(s, SR, 1.6, 0.55)
    corte = int(2.6 * SR)
    s = s[:corte]; s[-int(0.005 * SR):] *= np.linspace(1, 0, int(0.005 * SR))
    return s


def sx_silbido_escala(SR, rng, dur):
    """Do, re, mi, fa (al ritmo de la narración), media distancia."""
    s = _silbo(SR, rng, [72, 74, 76, 77], 0.55, 0.08, 0.55, 0.2)
    return _eco(_filtro(s, 300, 5000, SR), SR, 1.4, 0.45) * 0.7


def sx_silbido_debil(SR, rng, dur):
    s = _silbo(SR, rng, [72, 74, 76, 77, 79], 0.4, 0.08, 0.5, 0.1)
    return _eco(_filtro(s, 400, 2000, SR), SR, 2.0, 0.7) * 0.16


def sx_silbido_oido(SR, rng, dur):
    """El último silbido, pegado al oído: seco, cercano, con aire."""
    s = _silbo(SR, rng, [72, 74, 76, 77, 79, 81, 83], 0.26, 0.05, 0.75, 0.5)
    s[-int(0.004 * SR):] *= np.linspace(1, 0, int(0.004 * SR))
    return s


def sx_dos_notas(SR, rng, dur):
    """Las dos notas cortas del abuelo: agudo-grave, como quien llama a un perro."""
    a = _silbo(SR, rng, [86], 0.2, 0.03, 0.6, 0.3)
    b = _silbo(SR, rng, [79], 0.26, 0.03, 0.6, 0.3)
    s = np.concatenate([a, np.zeros(int(0.07 * SR)), b])
    return _eco(s, SR, 0.9, 0.25) * 0.8


def sx_noche(SR, rng, dur):
    """Grillos y viento de sabana."""
    n = int((dur + 0.6) * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for k, (f, per, ph) in enumerate(((4300, 0.9, 0.1), (4700, 1.13, 0.5), (3900, 0.77, 0.3))):
        on = ((t / per + ph) % 1.0) < 0.35
        trino = (np.sin(2 * np.pi * 32 * t) > 0) & on
        y += np.sin(2 * np.pi * f * t) * trino * (0.05 if k else 0.07)
    viento = _filtro(rng.normal(0, 1, n), 80, 700, SR) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 4.5)) * 0.12
    return (y + viento) * _env(n, 0.4, 0.5, SR)


def sx_huesos(SR, rng, dur):
    """Clics secos, rítmicos, como piedritas (o huesos) cayendo en un saco, que se acercan."""
    n = int((dur + 0.4) * SR); y = np.zeros(n)
    t = 0.15
    while t < dur:
        L = int(0.08 * SR); tk = np.arange(L) / SR
        f = rng.uniform(1400, 2600)
        c = (np.sin(2 * np.pi * f * tk) * 0.6 + _filtro(rng.normal(0, 1, L), 900, 5000, SR)) * np.exp(-tk * 90)
        c += 0.5 * np.sin(2 * np.pi * rng.uniform(300, 500) * tk) * np.exp(-tk * 60)   # golpe sordo dentro del saco
        g = 0.15 + 0.85 * (t / dur) ** 1.5
        i0 = int(t * SR); y[i0:i0 + L] += c[:n - i0] * 0.55 * g
        t += 0.5 + rng.uniform(-0.06, 0.08)
    return y


def sx_chinchorro(SR, rng, dur):
    """Cuerdas del chinchorro que crujen al mecerse."""
    n = int((dur + 0.3) * SR); y = np.zeros(n)
    for t0 in np.arange(0.2, dur, 1.7):
        L = int(0.6 * SR); tk = np.arange(L) / SR
        rate = 30 + 60 * tk / 0.6
        imp = (np.diff(np.floor(np.cumsum(rate) / SR), prepend=0) > 0).astype(float)
        k = np.arange(int(0.02 * SR)) / SR
        res = np.sin(2 * np.pi * 420 * k) * np.exp(-k * 160) + 0.5 * np.sin(2 * np.pi * 950 * k) * np.exp(-k * 240)
        c = np.convolve(imp, res)[:L] * np.sin(np.pi * tk / 0.6) * 0.35
        i0 = int(t0 * SR); y[i0:i0 + L] += c[:n - i0]
    return y


def sx_clic(SR, rng, dur):
    L = int(0.12 * SR); tk = np.arange(L) / SR
    c = _filtro(rng.normal(0, 1, L), 1500, 8000, SR) * np.exp(-tk * 160) + np.sin(2 * np.pi * 2200 * tk) * np.exp(-tk * 120) * 0.5
    return 0.8 * c


def sx_golpes_fotos(SR, rng, dur):
    """Un golpe grave suave por cada foto (siete), repartidos en la frase."""
    n = int((dur + 0.5) * SR); y = np.zeros(n)
    for k in range(7):
        t0 = 0.25 + k * (dur - 0.6) / 7
        L = int(0.4 * SR); tk = np.arange(L) / SR
        g = np.sin(2 * np.pi * (58 - 20 * tk) * tk) * np.exp(-tk * 10) * 0.6
        i0 = int(t0 * SR); y[i0:i0 + L] += g[:n - i0]
    return y


def sx_tictac(SR, rng, dur):
    n = int((dur + 0.2) * SR); y = np.zeros(n)
    for k, t0 in enumerate(np.arange(0.05, dur, 0.8)):
        L = int(0.05 * SR); tk = np.arange(L) / SR
        f = 2400 if k % 2 == 0 else 1900
        c = np.sin(2 * np.pi * f * tk) * np.exp(-tk * 200) * 0.3
        i0 = int(t0 * SR); y[i0:i0 + L] += c[:n - i0]
    return y


SONIDOS = {"silbido_lejos": sx_silbido_lejos, "silbido_escala": sx_silbido_escala, "silbido_debil": sx_silbido_debil,
           "silbido_oido": sx_silbido_oido, "dos_notas": sx_dos_notas, "noche": sx_noche, "huesos": sx_huesos,
           "chinchorro": sx_chinchorro, "clic": sx_clic, "golpes_fotos": sx_golpes_fotos, "tictac": sx_tictac}
