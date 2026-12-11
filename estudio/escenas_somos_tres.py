"""Escenas, animación y sonidos de "Somos tres" (módulo propio; no toca escenas.py ni render.py).

Personajes (siempre iguales):
  Lucía (narra): pelo castaño oscuro ondulado a los hombros, pijama de franela a cuadros rojo/azul marino,
                 un solo arete de aro dorado en la oreja izquierda.
  Andrés / "el invitado": pelo negro corto, barba recortada, camiseta gris; reloj plateado (desde el martes,
                 en la muñeca DERECHA).
  Mateo: pelo negro en hongo, pijama azul de dinosaurios (solo dormido, de lejos).
  La bocina: cilindro negro mate con anillo de luz azul arriba (la única luz de color vivo).

El anillo de la bocina se anima en `animar()` con los flags:
  (por defecto) anillo tenue que "respira"; con voz:bocina late al hablar;
  nombres   -> se encienden por tercios (Lucía, Mateo, Andrés) mientras habla;
  invitado  -> los tres tercios encendidos y el cuarto segmento parpadea en rojo-azul;
  sola      -> apagado y se enciende de golpe al 30 % del segmento;  apagada -> sin luz.
El celular y las manos se reutilizan del módulo de "Audio de mañana" (mismo estilo de pantalla).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import escenas as S
import voz as V
import escenas_audio_de_manana as AM

W2, H2 = S.W2, S.H2
AZUL = (70, 150, 255)
PELO_L = (46, 32, 24)
PIEL_L = (156, 120, 104)
NAVY = (26, 30, 58)
ROJO_P = (118, 30, 34)
PELO_A = (10, 10, 12)
PIEL_A = (146, 112, 92)
GRIS = (78, 80, 88)
ORO = (210, 170, 70)
f = AM.f
rgba = AM.rgba
_ease = AM._ease


def cuadros(img, mask_box, escala=1.0):
    """Franela a cuadros rojo/azul marino dentro de una caja (sobre la máscara de la figura)."""
    x0, y0, x1, y1 = mask_box
    t = Image.new("RGB", (x1 - x0, y1 - y0), NAVY); d = ImageDraw.Draw(t)
    p = int(70 * escala)
    for x in range(0, t.width, p):
        d.rectangle([x, 0, x + p * 0.35, t.height], fill=ROJO_P)
    for y in range(0, t.height, p):
        d.rectangle([0, y, t.width, y + p * 0.35], fill=(80, 28, 40))
    for x in range(0, t.width, p):
        d.line([(x + p * 0.7, 0), (x + p * 0.7, t.height)], fill=(60, 66, 100), width=3)
    return t


# ---------------------------------------------------------------- bocina
def _bocina(d, cx, top, w, h, col=(14, 14, 17)):
    d.rectangle([cx - w / 2, top, cx + w / 2, top + h], fill=col)
    d.ellipse([cx - w / 2, top + h - w * 0.18, cx + w / 2, top + h + w * 0.18], fill=col)
    d.ellipse([cx - w / 2, top - w * 0.18, cx + w / 2, top + w * 0.18], fill=(22, 22, 26))
    for k in range(1, 9):   # tela de la bocina
        y = top + h * k / 9
        d.line([(cx - w / 2 + 4, y), (cx + w / 2 - 4, y)], fill=(18, 18, 22), width=2)


def _anillo_img(cx, cy, rx, ry, grosor, segs_on, color=AZUL, nseg=12, alt=None):
    """Capa RGB del anillo con los segmentos encendidos (lista de intensidades 0–1)."""
    lay = Image.new("RGB", (W2, H2), 0); d = ImageDraw.Draw(lay)
    for i in range(nseg):
        a0, a1 = 360 * i / nseg + 3, 360 * (i + 1) / nseg - 3
        k = segs_on[i]
        if k <= 0: continue
        c = alt[i] if (alt and alt[i]) else color
        d.arc([cx - rx, cy - ry, cx + rx, cy + ry], a0, a1, fill=tuple(int(v * k) for v in c), width=grosor)
    return lay


BOC = {"sala": (594, 700, 220, 330), "cerca": (594, 900, 760, 1300), "buro": (760, 760, 190, 300),
       "cafe": (860, 860, 170, 260), "fin": (594, 700, 300, 0)}


def bocina(arg=""):
    v = arg or "sala"
    cx, top, w, h = BOC[v]
    capas = []
    if v == "sala":
        img = S.vgrad(W2, H2, (8, 10, 18), (3, 3, 6)); d = ImageDraw.Draw(img)
        d.rectangle([120, 260, 1068, 1700], fill=(9, 9, 13))                 # librero
        for y in (560, 1030, 1500):
            d.rectangle([120, y, 1068, y + 26], fill=(16, 16, 22))
        r = random.Random(2)
        for y0, y1 in ((300, 560), (1100, 1500)):
            x = 150
            while x < 1040:
                bw = r.randint(26, 60); bh = r.randint(int((y1 - y0) * 0.6), y1 - y0 - 10)
                if not (y0 == 1100 and 430 < x < 760):
                    d.rectangle([x, y1 - bh, x + bw, y1], fill=(r.randint(12, 20), r.randint(12, 18), r.randint(16, 26)))
                x += bw + r.randint(2, 8)
        d.rectangle([140, 820, 400, 1030], fill=(12, 12, 16))               # marco de foto
        d.rectangle([160, 840, 380, 1010], fill=(20, 22, 30))
        for k, (x, s) in enumerate(((210, 1.0), (270, 1.1), (330, 0.7))):   # los tres de la foto
            d.ellipse([x - 22 * s, 880, x + 22 * s, 924], fill=(30, 32, 42)); d.rectangle([x - 26 * s, 930, x + 26 * s, 1010], fill=(30, 32, 42))
        _bocina(d, cx, top, w, h)
        cerca = rgba(); cd = ImageDraw.Draw(cerca)    # brazo del sillón y planta en primer plano
        cd.rounded_rectangle([-200, 1650, 520, 2300], 120, fill=(4, 4, 6, 255))
        rr = random.Random(9)
        for _ in range(9):
            a = rr.uniform(-1.9, -0.6); L = rr.uniform(300, 600)
            x0, y0 = 1080, 1900
            cd.polygon([(x0, y0), (x0 + L * math.cos(a) - 40, y0 + L * math.sin(a)), (x0 + L * math.cos(a) + 30, y0 + L * math.sin(a) + 20)], fill=(5, 6, 8, 255))
        capas = [(cerca, 0.75)]
        ring = (cx, top, w / 2 - 6, w * 0.16, 14)
    elif v == "cerca":
        img = S.vgrad(W2, H2, (6, 7, 12), (2, 2, 4)); d = ImageDraw.Draw(img)
        d.rectangle([cx - w / 2, top, cx + w / 2, H2], fill=(12, 12, 15))
        d.ellipse([cx - w / 2, top - w * 0.2, cx + w / 2, top + w * 0.2], fill=(20, 20, 24))
        d.ellipse([cx - w / 2 + 70, top - w * 0.2 + 30, cx + w / 2 - 70, top + w * 0.2 - 30], fill=(15, 15, 18))
        for k in range(12):
            y = top + 120 + k * 90
            d.line([(cx - w / 2 + 6, y), (cx + w / 2 - 6, y)], fill=(17, 17, 21), width=3)
        ring = (cx, top, w / 2 - 40, w * 0.2 - 15, 26)
    elif v == "buro":
        img = S.vgrad(W2, H2, (7, 8, 14), (3, 3, 5)); d = ImageDraw.Draw(img)
        d.rectangle([520, 1060, 1188, 1700], fill=(13, 12, 16))             # buró
        d.rectangle([520, 1060, 1188, 1090], fill=(20, 19, 24))
        d.ellipse([920, 860, 1080, 900], fill=(16, 15, 18)); d.rectangle([990, 700, 1010, 880], fill=(16, 15, 18))   # lámpara apagada
        d.polygon([(900, 560), (1100, 560), (1140, 720), (860, 720)], fill=(20, 18, 20))
        _bocina(d, cx, top, w, h)
        cama = rgba(); cd = ImageDraw.Draw(cama)       # orilla de la cama y almohada en primer plano
        cd.polygon([(0, 900), (460, 960), (520, H2), (0, H2)], fill=(10, 11, 18, 255))
        cd.ellipse([-200, 760, 380, 1000], fill=(16, 18, 28, 255))
        capas = [(cama, 0.6)]
        ring = (cx, top, w / 2 - 6, w * 0.16, 13)
    elif v == "cafe":
        return cafe_bocina("")
    else:   # fin: solo el anillo en la oscuridad
        img = AM.humo(S.dark(), 23, (18, 24, 44), 100, 0.4)
        ring = (cx, top, w / 2, w * 0.16, 16)
    rx, ry = ring[2], ring[3]
    an = _anillo_img(ring[0], ring[1], rx, ry, ring[4], [1] * 12)
    glow_full = S.glow(S.glow(Image.new("RGB", (W2, H2), 0), an, 90 if v != "cerca" else 160, 1.8), an, 380, 2.2)
    luz = np.asarray(glow_full).astype(np.float32)
    rr_ = max(rx, 120)   # luz azul que baña el cuarto (un solo foco: el anillo)
    luz += S.mapa_luz(0.0, [(ring[0], ring[1] + 40, rr_ * 2.2, rr_ * 2.0, 1.0), (ring[0], ring[1] + 200, rr_ * 6, rr_ * 5, 0.35)])[..., None] * np.array([30, 70, 160], np.float32)
    if v == "cerca": luz *= 0.45
    if v in ("sala", "buro"):   # filo de luz azul en la tapa y el costado de la bocina
        d = ImageDraw.Draw(img)
        d.arc([cx - w / 2, top - w * 0.18, cx + w / 2, top + w * 0.18], 0, 180, fill=(40, 70, 120), width=5)
        d.line([(cx - w / 2 + 2, top), (cx - w / 2 + 2, top + h)], fill=(26, 40, 70), width=4)
        d.line([(cx + w / 2 - 2, top), (cx + w / 2 - 2, top + h)], fill=(26, 40, 70), width=4)
    return img, {"capas": capas, "ring": ring, "luz": luz}


def cafe_bocina(arg=""):
    img = S.vgrad(W2, H2, (34, 38, 46), (12, 13, 16)); d = ImageDraw.Draw(img)   # mañana gris
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([140, 300, 640, 820], fill=(70, 78, 92))   # ventana gris (única luz)
    img = S.glow(ImageChops.add(img, lay), lay, 90, 0.6); d = ImageDraw.Draw(img)
    d.line([(390, 300), (390, 820)], fill=(20, 22, 28), width=10); d.line([(140, 560), (640, 560)], fill=(20, 22, 28), width=10)
    d.rectangle([0, 1080, W2, H2], fill=(16, 16, 20)); d.rectangle([0, 1080, W2, 1110], fill=(30, 31, 36))   # barra
    _bocina(d, 860, 860, 170, 220)
    parts = []
    cx = 430
    c = S.capa(parts, GRIS)       # Andrés de perfil (mira a la derecha, hacia la bocina)
    c.polygon([(cx - 200, 1000), (cx - 130, 860), (cx + 90, 860), (cx + 170, 980), (cx + 200, H2), (cx - 230, H2)], fill=255)
    c.polygon([(cx + 120, 930), (cx + 280, 1010), (cx + 270, 1060), (cx + 100, 1010)], fill=255)   # brazo con la taza
    cu = S.capa(parts, (110, 84, 70)); cu.rectangle([cx - 50, 780, cx + 50, 880], fill=255)
    ca = S.capa(parts, PIEL_A)
    ca.ellipse([cx - 95, 560, cx + 105, 800], fill=255)
    ca.polygon([(cx + 95, 650), (cx + 130, 720), (cx + 98, 730)], fill=255)    # nariz
    b = S.capa(parts, (30, 24, 22))    # barba recortada
    b.polygon([(cx - 60, 700), (cx + 100, 740), (cx + 90, 790), (cx + 20, 815), (cx - 70, 780)], fill=255)
    p = S.capa(parts, PELO_A)
    p.chord([cx - 105, 540, cx + 105, 720], 180, 360, fill=255); p.rectangle([cx - 105, 610, cx - 40, 690], fill=255)
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx + 250, 960, cx + 330, 1070], 14, fill=(200, 200, 205))   # taza
    d.ellipse([cx + 40, 670, cx + 62, 684], fill=(20, 16, 16))
    img = S.iluminar(img, S.mapa_luz(0.22, [(390, 560, 480, 480, 0.75)]))
    img = S.borde(img, u, (-1, -1), (150, 160, 180), 6, 0.9, 3)
    ring = (860, 860, 80, 27, 11)
    luz = np.asarray(S.glow(Image.new("RGB", (W2, H2), 0), _anillo_img(860, 860, 80, 27, 11, [1] * 12), 80, 1.5)).astype(np.float32)
    marco = rgba(); md = ImageDraw.Draw(marco)
    md.rectangle([1080, 0, 1188, H2], fill=(6, 6, 8, 255)); md.line([(1080, 0), (1080, H2)], fill=(50, 54, 62, 255), width=5)
    return img, {"capas": [(marco, 0.7)], "ring": ring, "luz": luz, "vapor": (cx + 290, 950)}


def _anillo_estado(flags, ts, p, tt, h0, hd):
    """Intensidad de cada uno de los 12 segmentos del anillo y colores alternos."""
    hab = h0 <= ts <= h0 + hd
    q = (ts - h0) / max(hd, 0.1)
    if "apagada" in flags: return [0] * 12, None
    if "sola" in flags:
        if p < 0.3: return [0] * 12, None
        k = 1.0 if (p - 0.3) > 0.08 else (1 if int(ts * 30) % 2 else 0.3)
        return [k] * 12, None
    if "nombres" in flags:   # Lucía, Mateo, Andrés: un tercio por nombre
        n = 0 if ts < h0 else min(3, 1 + int(q * 3))
        return [1.0 if i < n * 4 else 0.08 for i in range(12)], None
    if "invitado" in flags:
        base = [1.0] * 12
        fl = 1.0 if int(tt * 8) % 2 else 0.25
        return [1.0] * 9 + [fl] * 3, [None] * 9 + [(255, 60, 60)] * 3
    if "voz:bocina" in flags and hab:
        k = 0.65 + 0.35 * abs(math.sin(tt * 9))
        return [k] * 12, None
    if "escucha" in flags:   # gira: escuchando
        i0 = int(tt * 14) % 12
        return [1.0 if (i - i0) % 12 < 3 else 0.12 for i in range(12)], None
    k = 0.55 + 0.15 * math.sin(tt * 1.6)
    return [k] * 12, None


# ---------------------------------------------------------------- pasillo de la casa (Mateo dormido / baño con vapor)
def pasillo_casa(arg=""):
    img = Image.new("RGB", (W2, H2), (4, 4, 7)); d = ImageDraw.Draw(img)
    vx, vy = 640, 840
    dx0, dy0, dx1, dy1 = vx - 100, vy - 220, vx + 100, vy + 200
    d.polygon([(0, 0), (dx0, dy0), (dx0, dy1), (0, H2)], fill=(10, 10, 16))
    d.polygon([(W2, 0), (dx1, dy0), (dx1, dy1), (W2, H2)], fill=(8, 8, 13))
    d.polygon([(0, H2), (dx0, dy1), (dx1, dy1), (W2, H2)], fill=(6, 6, 10))
    d.polygon([(0, 0), (dx0, dy0), (dx1, dy0), (W2, 0)], fill=(3, 3, 5))
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)          # baño al fondo: luz cálida y vapor
    ld.rectangle([dx0 + 30, dy0 + 10, dx1 - 10, dy1], fill=(240, 180, 110))
    ld.polygon([(dx0, dy1), (dx1, dy1), (dx1 + 260, dy1 + 420), (dx0 - 160, dy1 + 420)], fill=(46, 32, 18))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(4))); img = S.glow(img, lay, 60, 0.8)
    d = ImageDraw.Draw(img)
    d.polygon([(dx0, dy0), (dx0 + 30, dy0 + 10), (dx0 + 30, dy1), (dx0, dy1)], fill=(30, 22, 14))   # puerta entreabierta
    # puerta de Mateo a la izquierda, entreabierta: luz de noche tenue
    pts = [(170, 560), (380, 690), (380, 1300), (170, 1440)]
    d.polygon(pts, fill=(16, 18, 30))
    d.polygon([(200, 640), (360, 730), (360, 1270), (200, 1360)], fill=(22, 26, 44))
    d.polygon([(215, 1080), (350, 1110), (350, 1250), (215, 1290)], fill=(34, 42, 76))   # camita
    d.ellipse([230, 1040, 300, 1100], fill=(12, 12, 16))                                  # pelo en hongo
    d.ellipse([244, 1062, 296, 1108], fill=(120, 98, 92))
    for x, y in ((280, 1160), (320, 1200), (250, 1220)):
        d.polygon([(x, y), (x + 14, y - 8), (x + 22, y + 4), (x + 8, y + 10)], fill=(70, 100, 150))   # dinosaurios
    d.polygon([(380, 690), (470, 640), (470, 1350), (380, 1300)], fill=(12, 12, 18))     # hoja de la puerta
    marco = rgba(); md = ImageDraw.Draw(marco)
    md.rectangle([1030, 0, 1188, H2], fill=(3, 3, 5, 255)); md.line([(1030, 0), (1030, H2)], fill=(60, 48, 36, 255), width=6)
    md.rectangle([0, 0, 60, H2], fill=(3, 3, 5, 255))
    return img, {"capas": [(marco, 0.7)], "puerta": (dx0, dy0, dx1, dy1)}


# ---------------------------------------------------------------- búsqueda con la linterna del celular (POV)
def busqueda(arg=""):
    v = arg or "closet"
    img = Image.new("RGB", (W2, H2), (10, 10, 14)); d = ImageDraw.Draw(img)
    if v == "closet":
        d.rectangle([140, 300, 1040, 1700], fill=(18, 18, 24))
        d.rectangle([140, 380, 1040, 400], fill=(60, 60, 66))                      # tubo
        r = random.Random(4)
        x = 170
        while x < 1000:
            w = r.randint(70, 140)
            col = r.choice([(46, 40, 44), (40, 46, 60), (60, 52, 40), (30, 30, 36), (70, 44, 44)])
            d.line([(x + w / 2, 390), (x + w / 2, 430)], fill=(90, 90, 96), width=4)
            d.polygon([(x, 440), (x + w, 440), (x + w + 10, 440 + r.randint(500, 900)), (x - 10, 440 + r.randint(500, 900))], fill=col)
            x += w + r.randint(4, 14)
        d.rectangle([140, 1500, 1040, 1700], fill=(24, 22, 26))
        for k in range(4): d.rectangle([200 + k * 210, 1560, 340 + k * 210, 1660], fill=(40, 34, 30))   # zapatos/cajas
    elif v == "cama":
        d.rectangle([0, 300, W2, 640], fill=(26, 30, 46))                          # orilla de la cama vista desde el piso
        d.polygon([(0, 640), (W2, 640), (W2, 700), (0, 700)], fill=(18, 20, 30))
        d.rectangle([0, 700, W2, 1250], fill=(6, 6, 9))                             # hueco bajo la cama
        d.rectangle([0, 1250, W2, H2], fill=(28, 24, 22))
        for x in range(0, W2, 90): d.line([(x, 1250), (x - 200, H2)], fill=(22, 19, 18), width=3)
        d.rectangle([700, 1080, 860, 1180], fill=(40, 36, 34)); d.ellipse([300, 1120, 380, 1190], fill=(60, 50, 40))   # caja, pelota
        d.rectangle([60, 640, 110, 1250], fill=(20, 22, 32)); d.rectangle([1080, 640, 1130, 1250], fill=(20, 22, 32))
    else:   # cochera vacía, cortina metálica
        d.rectangle([0, 1300, W2, H2], fill=(26, 26, 28))
        d.rectangle([120, 360, 1068, 1300], fill=(36, 38, 42))
        for y in range(380, 1300, 34): d.line([(120, y), (1068, y)], fill=(24, 25, 28), width=6)
        d.rectangle([60, 300, 1128, 360], fill=(18, 18, 20))
        d.polygon([(200, 1700), (980, 1700), (1060, 1900), (120, 1900)], fill=(20, 20, 22))   # mancha de aceite donde va el coche
        d.rectangle([900, 1000, 1040, 1300], fill=(30, 28, 26)); d.rectangle([920, 960, 1020, 1000], fill=(44, 40, 36))  # repisa
    lit = Image.fromarray(np.clip(np.asarray(img).astype(np.float32) * 3.2 + np.array([22, 22, 18]), 0, 255).astype(np.uint8))
    dark = S.iluminar(img, S.mapa_luz(0.14, []))
    # cono de la linterna (máscara grande, se desplaza en animar)
    m = Image.new("L", (W2 * 2, H2 * 2), 0)
    ImageDraw.Draw(m).ellipse([W2 - 380, H2 - 440, W2 + 380, H2 + 440], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(120))
    mask = np.asarray(m).astype(np.float32)[..., None] / 255
    # mano de Lucía con la manga de franela y el celular (capa cercana)
    mano = rgba(); md = ImageDraw.Draw(mano)
    md.polygon([(1188, 1500), (880, 1760), (930, 1880), (1188, 1700)], fill=PIEL_L + (255,))
    md.rounded_rectangle([760, 1600, 960, 1900], 30, fill=(10, 10, 12, 255), outline=(60, 62, 70, 255), width=4)
    md.ellipse([790, 1620, 830, 1660], fill=(255, 250, 230, 255))                     # flash encendido
    t = cuadros(None, (0, 0, 420, 600), 0.8); mk = Image.new("L", t.size, 0)
    ImageDraw.Draw(mk).polygon([(120, 0), (420, 0), (420, 600), (0, 600), (0, 300)], fill=255)
    mano.paste(t, (900, 1700), mk)
    return dark, {"capas": [(mano, 0.55)], "lit": np.asarray(lit).astype(np.float32), "dark": np.asarray(dark).astype(np.float32),
                  "mask": mask, "v": v}


# ---------------------------------------------------------------- silueta tras el cristal empañado
def bano_vapor(arg=""):
    img = S.vgrad(W2, H2, (120, 90, 60), (40, 30, 22)); d = ImageDraw.Draw(img)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([400, 240, 800, 560], fill=(200, 150, 90))   # foco cálido del baño
    img = S.glow(img, lay, 260, 0.9); d = ImageDraw.Draw(img)
    # silueta de Andrés quieto detrás del vidrio
    parts = []
    s = S.capa(parts, (14, 10, 9))
    s.ellipse([500, 520, 690, 760], fill=255)
    s.polygon([(470, 780), (720, 780), (800, 860), (820, 1700), (370, 1700), (390, 860)], fill=255)
    s.rectangle([555, 740, 635, 800], fill=255)
    img, u = S.rellenar(img, parts)
    img = img.filter(ImageFilter.GaussianBlur(14))                                  # cristal empañado
    vap = S.noise_layer(W2, H2, 90, 30, 5).point(lambda v: int(max(0, v - 120) * 0.8))
    img = Image.composite(Image.new("RGB", (W2, H2), (130, 108, 88)), img, vap)
    d = ImageDraw.Draw(img)
    for x in (130, 1058): d.rectangle([x - 12, 0, x + 12, H2], fill=(70, 66, 62))  # perfiles del cancel
    r = random.Random(6)
    gotas = [(r.uniform(150, 1040), r.uniform(200, 1900), r.uniform(2, 6)) for _ in range(70)]
    for x, y, q in gotas:
        d.line([(x, y - q * 4), (x, y)], fill=(100, 82, 66), width=2); d.ellipse([x - q, y - q, x + q, y + q], fill=(110, 92, 74)); d.ellipse([x - q * 0.4, y - q * 0.6, x, y - q * 0.2], fill=(200, 180, 150))
    cerca = rgba(); cd = ImageDraw.Draw(cerca)       # marco de la puerta del baño y toalla en primer plano
    cd.rectangle([0, 0, 110, H2], fill=(6, 5, 5, 255)); cd.line([(110, 0), (110, H2)], fill=(90, 70, 50, 255), width=5)
    cd.rounded_rectangle([900, 1200, 1188, 2200], 40, fill=(18, 14, 12, 255)); cd.line([(900, 1260), (900, 2100)], fill=(80, 64, 50, 255), width=4)
    return img, {"capas": [(cerca, 0.7)]}


# ---------------------------------------------------------------- Andrés en la puerta bajo la lluvia (recuerdo)
def _cara_andres(d, cx, cy, s=1.0, sonrie=True, ojos=1.0):
    def P(x, y): return (cx + x * s, cy + y * s)
    for k in (-1, 1):
        ex = cx + k * 52 * s; ey = cy - 10 * s
        if ojos > 0.3:
            d.ellipse([ex - 26 * s, ey - 13 * s, ex + 26 * s, ey + 13 * s], fill=(190, 192, 198))
            d.ellipse([ex - 12 * s, ey - 12 * s, ex + 12 * s, ey + 12 * s], fill=(14, 12, 12))
            d.ellipse([ex - 5 * s, ey - 8 * s, ex + 1 * s, ey - 2 * s], fill=(230, 235, 245))
        else:
            d.arc([ex - 26 * s, ey - 14 * s, ex + 26 * s, ey + 8 * s], 15, 165, fill=(30, 22, 20), width=int(5 * s))
        d.line([(ex - 30 * s, ey - 38 * s), (ex + 30 * s, ey - 42 * s)], fill=(14, 12, 12), width=int(10 * s))
    d.polygon([P(-4, 0), P(14, 60), P(-18, 64)], fill=(118, 88, 72))
    if sonrie:
        d.arc([*P(-50, 74), *P(50, 120)], 15, 165, fill=(60, 30, 30), width=int(7 * s))


def puerta_lluvia(arg=""):
    img = S.vgrad(W2, H2, (6, 8, 14), (2, 3, 5)); d = ImageDraw.Draw(img)
    d.rectangle([220, 340, 970, 1800], fill=(10, 12, 20))                   # vano de la puerta: noche afuera
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([520, 300, 670, 380], fill=(255, 220, 160))   # foco del porche
    img = S.glow(ImageChops.add(img, lay), lay, 120, 1.0); d = ImageDraw.Draw(img)
    d.rectangle([200, 320, 240, 1800], fill=(24, 20, 18)); d.rectangle([950, 320, 990, 1800], fill=(24, 20, 18))
    parts = []
    cx, cy = 594, 700
    t = S.capa(parts, (52, 54, 60))     # camiseta gris empapada
    t.polygon([(cx - 250, 1000), (cx - 150, 880), (cx + 150, 880), (cx + 250, 1000), (cx + 270, 1800), (cx - 270, 1800)], fill=255)
    t.polygon([(cx - 210, 960), (cx - 300, 800), (cx - 250, 780), (cx - 160, 920)], fill=255)      # brazo derecho (izq. del cuadro) arriba, al marco
    t.polygon([(cx + 250, 1000), (cx + 300, 1350), (cx + 240, 1360), (cx + 200, 1050)], fill=255)
    br = S.capa(parts, PIEL_A)
    br.polygon([(cx - 300, 800), (cx - 330, 700), (cx - 290, 690), (cx - 250, 780)], fill=255)    # antebrazo
    br.ellipse([cx - 360, 640, cx - 290, 720], fill=255)                                          # mano en el marco
    br.ellipse([cx + 232, 1340, cx + 300, 1420], fill=255)
    cu = S.capa(parts, (108, 82, 68)); cu.rectangle([cx - 52, 800, cx + 52, 900], fill=255)
    ca = S.capa(parts, PIEL_A); ca.ellipse([cx - 120, cy - 160, cx + 120, cy + 160], fill=255)
    ca.ellipse([cx - 138, cy - 20, cx - 110, cy + 40], fill=255); ca.ellipse([cx + 110, cy - 20, cx + 138, cy + 40], fill=255)
    b = S.capa(parts, (28, 22, 20))
    b.polygon([(cx - 120, cy + 10), (cx - 80, cy + 110), (cx - 30, cy + 150), (cx + 30, cy + 150), (cx + 80, cy + 110), (cx + 120, cy + 10),
               (cx + 112, cy + 70), (cx + 60, cy + 70), (cx, cy + 62), (cx - 60, cy + 70), (cx - 112, cy + 70)], fill=255)
    p = S.capa(parts, PELO_A)
    p.chord([cx - 126, cy - 180, cx + 126, cy - 10], 180, 360, fill=255)
    p.polygon([(cx - 126, cy - 95), (cx - 110, cy - 20), (cx - 100, cy - 95)], fill=255)
    for x in (-70, -20, 30, 80):   # mechones mojados pegados a la frente
        p.polygon([(cx + x, cy - 110), (cx + x + 30, cy - 110), (cx + x + 12, cy - 60)], fill=255)
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    _cara_andres(d, cx, cy, 1.0, True)
    d.rounded_rectangle([cx - 310, 770, cx - 252, 812], 8, fill=(200, 205, 215), outline=(240, 244, 250), width=3)   # reloj plateado: muñeca DERECHA
    for k in range(9):    # tela empapada pegada al cuerpo: pliegues oscuros
        x = cx - 200 + k * 50
        d.line([(x, 900 + (k % 3) * 30), (x + 18, 1700)], fill=(40, 42, 48), width=10)
    img = S.iluminar(img, S.mapa_luz(0.25, [(594, 380, 380, 600, 1.2)]))
    img = S.borde(img, u, (0, -1), (230, 200, 150), 7, 1.0, 3)
    cerca = rgba(); cd = ImageDraw.Draw(cerca)       # hoja de la puerta abierta en primer plano (der.)
    cd.polygon([(1000, 0), (1188, 0), (1188, H2), (1040, H2)], fill=(8, 7, 7, 255))
    cd.ellipse([1030, 1050, 1070, 1090], fill=(60, 50, 36, 255))
    return img, {"capas": [(cerca, 0.7)], "gotas": [(cx - 90, cy - 70), (cx + 40, cy - 80), (cx + 100, cy - 60)]}


# ---------------------------------------------------------------- cama vista desde la puerta: dos almohadas iguales
def cama_almohadas(arg=""):
    img = S.vgrad(W2, H2, (14, 11, 10), (5, 4, 4)); d = ImageDraw.Draw(img)
    d.rectangle([0, 1250, W2, H2], fill=(8, 7, 7))
    d.rectangle([220, 520, 970, 820], fill=(22, 16, 14))                       # cabecera
    d.polygon([(160, 820), (1030, 820), (1140, 1400), (60, 1400)], fill=(46, 40, 44))   # cama
    d.polygon([(60, 1400), (1140, 1400), (1140, 1460), (60, 1460)], fill=(30, 26, 28))
    for x0 in (250, 620):   # dos almohadas idénticas
        d.rounded_rectangle([x0, 760, x0 + 330, 900], 50, fill=(150, 140, 130))
        d.line([(x0 + 40, 830), (x0 + 290, 830)], fill=(120, 110, 100), width=3)
    d.polygon([(140, 980), (1050, 980), (1110, 1400), (90, 1400)], fill=(70, 46, 52))   # cobija doblada
    d.rectangle([1000, 900, 1188, 1250], fill=(18, 14, 12))                             # buró
    d.polygon([(1040, 700), (1160, 700), (1180, 800), (1020, 800)], fill=(200, 160, 110)) # pantalla de lámpara
    d.rectangle([1095, 800, 1105, 900], fill=(30, 24, 20))
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).polygon([(1040, 700), (1160, 700), (1180, 800), (1020, 800)], fill=(150, 100, 50))
    img = S.glow(img, lay, 200, 1.4)
    marco = rgba(); md = ImageDraw.Draw(marco)
    md.rectangle([0, 0, 120, H2], fill=(3, 3, 4, 255)); md.line([(120, 0), (120, H2)], fill=(70, 54, 40, 255), width=6)
    md.rectangle([0, 0, W2, 160], fill=(3, 3, 4, 255))
    return img, {"capas": [(marco, 0.75)]}


# ---------------------------------------------------------------- historial de la app (genérica)
def app_historial(arg=""):
    fondo = AM.fondo_cuarto(41)
    sc = Image.new("RGB", (AM.SW, AM.SH), (12, 14, 20)); d = ImageDraw.Draw(sc)
    d.rectangle([0, 0, AM.SW, 130], fill=(20, 24, 34))
    d.text((40, 80), "‹  Actividad · Sala", font=f(40), fill=(225, 230, 240), anchor="lm")
    # lista larga (se desplaza en animar)
    filas = [("Martes · 11:14 p. m.", "", True)]
    ordenes = ["apaga la luz", "pon música", "alarma 6:30", "¿qué hora es?", "apaga la luz", "sube el volumen", "buenos días",
               "pon las noticias", "apaga la luz", "alarma 6:30", "¿qué hora es?", "buenos días", "apaga la luz", "pon música"]
    for k, o in enumerate(ordenes):
        dia = ["Mié", "Jue", "Vie", "Sáb", "Dom"][min(4, k // 3)]
        filas.append((f"{dia} · Invitado", f"«{o}»", False))
    lista = Image.new("RGB", (AM.SW, 150 * len(filas) + 1700), (12, 14, 20)); ld = ImageDraw.Draw(lista)
    for i, (a, b, primera) in enumerate(filas):
        y = 300 + i * 150
        ld.rounded_rectangle([24, y, AM.SW - 24, y + 132], 22, fill=(40, 16, 20) if primera else (22, 26, 36))
        ld.ellipse([44, y + 36, 104, y + 96], fill=(200, 50, 50) if primera else (60, 70, 90))
        ld.text((74, y + 66), "?", font=f(36), fill=(255, 255, 255), anchor="mm")
        ld.text((130, y + 42), a.replace("Invitado", ""), font=f(28, False), fill=(150, 158, 170), anchor="lm")
        if not primera:
            ld.text((130 + f(28, False).getlength(a.replace("Invitado", "")), y + 42), "INVITADO", font=f(28), fill=(235, 60, 60), anchor="lm")
        if primera:
            ld.text((130, y + 78), "Voz no reconocida.", font=f(28), fill=(240, 200, 200), anchor="lm")
            ld.text((130, y + 112), "Registrada como invitado.", font=f(28), fill=(255, 120, 120), anchor="lm")
        else:
            ld.text((130, y + 92), b, font=f(30, False), fill=(215, 220, 228), anchor="lm")
    tel = AM.cuerpo_tel(sc)
    tel = AM.halo_rgba(tel, [AM.TEL[0] - 120, AM.TEL[1] - 80, AM.TEL[2] + 120, AM.TEL[1] + 1200], (60, 80, 120), 120, 70)
    mano = AM.mano_tel(sueter=NAVY, unas=(150, 110, 100))
    return fondo, {"capas": [(tel, 0.18), (mano, 0.45)], "tel": tel, "mano": mano, "lista": lista}


# ---------------------------------------------------------------- celular de Andrés cargando en el buró
def celular_buro(arg=""):
    img = S.vgrad(W2, H2, (6, 7, 12), (2, 2, 4)); d = ImageDraw.Draw(img)
    d.polygon([(0, 1000), (1188, 940), (1188, H2), (0, H2)], fill=(14, 12, 14))      # superficie del buró
    d.polygon([(0, 1000), (1188, 940), (1188, 960), (0, 1022)], fill=(24, 20, 22))
    x0, y0, x1, y1 = 330, 420, 860, 1020                                             # celular recargado en la lámpara
    d.rounded_rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], 50, fill=(40, 42, 48))
    sc = S.vgrad(x1 - x0, y1 - y0, (40, 52, 80), (16, 20, 34)); sd = ImageDraw.Draw(sc)
    sd.text(((x1 - x0) // 2, 110), "11:58", font=f(110), fill=(235, 240, 250), anchor="mm")
    sd.text(((x1 - x0) // 2, 190), "martes", font=f(30, False), fill=(190, 200, 220), anchor="mm")
    # foto de bloqueo: los tres (Lucía, Mateo, Andrés) en silueta clara
    for (cx, r, top) in ((150, 42, 330), (265, 30, 380), (380, 46, 320)):
        sd.ellipse([cx - r, top, cx + r, top + 2 * r], fill=(120, 130, 160))
        sd.rounded_rectangle([cx - r * 1.5, top + 2 * r + 6, cx + r * 1.5, 600], 30, fill=(100, 110, 140))
    sd.text(((x1 - x0) // 2, 540), "⚡ Cargando · 80 %", font=f(28), fill=(150, 230, 170), anchor="mm")
    m = Image.new("L", sc.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, sc.width - 1, sc.height - 1], 44, fill=255)
    img.paste(sc, (x0, y0), m)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(30, 40, 70))
    img = S.glow(img, lay, 140, 1.0); d = ImageDraw.Draw(img)
    d.line([(595, 1030), (600, 1100), (700, 1180), (1188, 1200)], fill=(60, 62, 70), width=6)   # cable
    cerca = rgba(); cd = ImageDraw.Draw(cerca)    # base de la lámpara y orilla de almohada, desenfocadas y cerca
    cd.ellipse([-260, 1500, 420, 2300], fill=(12, 12, 16, 255))
    cd.rectangle([960, 0, 1060, 1300], fill=(8, 8, 10, 255)); cd.ellipse([880, 1240, 1140, 1340], fill=(8, 8, 10, 255))
    cerca = cerca.filter(ImageFilter.GaussianBlur(10))
    return img, {"capas": [(cerca, 0.7)]}


# ---------------------------------------------------------------- plano cenital: los dos en la cama
CEN_A = (400, 720)   # cara de Andrés
CEN_L = (800, 700)   # cara de Lucía


def cama_cenital(arg=""):
    img = S.vgrad(W2, H2, (14, 16, 26), (10, 12, 20)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W2, 360], fill=(10, 8, 8))                                    # cabecera
    for x0 in (180, 600):
        d.rounded_rectangle([x0, 440, x0 + 420, 760], 70, fill=(60, 64, 80))         # almohadas
    parts = []
    ax, ay = CEN_A; lx, ly = CEN_L
    # Andrés (izq.): camiseta gris
    t = S.capa(parts, GRIS); t.polygon([(ax - 200, 900), (ax + 200, 900), (ax + 220, 1100), (ax - 220, 1100)], fill=255)
    pa = S.capa(parts, PELO_A); pa.ellipse([ax - 125, ay - 175, ax + 125, ay + 40], fill=255)
    ca = S.capa(parts, PIEL_A); ca.ellipse([ax - 110, ay - 140, ax + 110, ay + 150], fill=255)
    pf = S.capa(parts, PELO_A); pf.chord([ax - 115, ay - 160, ax + 115, ay - 40], 180, 360, fill=255)
    b = S.capa(parts, (28, 22, 20))
    b.polygon([(ax - 110, ay + 10), (ax - 70, ay + 110), (ax - 25, ay + 148), (ax + 25, ay + 148), (ax + 70, ay + 110), (ax + 110, ay + 10),
               (ax + 100, ay + 70), (ax + 50, ay + 66), (ax, ay + 58), (ax - 50, ay + 66), (ax - 100, ay + 70)], fill=255)
    # Lucía (der.): franela a cuadros, pelo ondulado sobre la almohada
    pl = S.capa(parts, PELO_L)
    r = random.Random(12)
    pl.ellipse([lx - 150, ly - 180, lx + 150, ly + 120], fill=255)
    for _ in range(30):   # ondas sobre la almohada
        a = r.uniform(-math.pi, 0.1); rr = r.uniform(140, 190); x, y = lx + rr * math.cos(a), ly - 20 + rr * math.sin(a) * 0.9; q = r.uniform(26, 42)
        pl.ellipse([x - q, y - q, x + q, y + q], fill=255)
    for k in (-1, 1):
        for j in range(5):
            x, y = lx + k * (140 + j * 6), ly + j * 40; q = 34
            pl.ellipse([x - q, y - q, x + q, y + q], fill=255)
    cl = S.capa(parts, PIEL_L); cl.ellipse([lx - 105, ly - 135, lx + 105, ly + 145], fill=255)
    cl.ellipse([lx + 96, ly - 10, lx + 124, ly + 44], fill=255)
    img, u = S.rellenar(img, parts)
    tela = cuadros(None, (0, 0, 520, 300), 1.0)
    mk = Image.new("L", tela.size, 0); ImageDraw.Draw(mk).polygon([(40, 0), (480, 0), (520, 300), (0, 300)], fill=255)
    img.paste(tela, (lx - 260, 880), mk)
    d = ImageDraw.Draw(img)
    d.polygon([(0, 1000), (W2, 980), (W2, H2), (0, H2)], fill=(52, 44, 60))           # cobija
    for k in range(6): d.line([(0, 1060 + k * 150), (W2, 1040 + k * 160)], fill=(44, 36, 50), width=6)
    # rasgos de Lucía: ojos muy abiertos mirando al techo (a cámara), arete de aro en su oreja izquierda (der. del cuadro)
    for k in (-1, 1):
        ex, ey = lx + k * 46, ly - 12
        d.ellipse([ex - 30, ey - 19, ex + 30, ey + 19], fill=(205, 208, 215))
        d.line([(ex - 32, ey - 44), (ex + 28, ey - 50)], fill=(40, 26, 20), width=8)
    d.polygon([(lx - 4, ly), (lx + 12, ly + 56), (lx - 16, ly + 60)], fill=(128, 98, 84))
    d.line([(lx - 32, ly + 92), (lx + 32, ly + 92)], fill=(90, 46, 46), width=7)
    d.ellipse([lx + 102, ly + 34, lx + 130, ly + 68], outline=ORO, width=5)
    img = S.iluminar(img, S.mapa_luz(0.3, [(1188, 760, 700, 520, 0.6)]))
    img = S.borde(img, u, (1, 0), (90, 150, 255), 7, 1.0, 3)
    return img, {"capas": []}


def _ojos_lucia(d, t, mira=0.0, parp=False):
    lx, ly = CEN_L
    for k in (-1, 1):
        ex, ey = lx + k * 46, ly - 12
        if parp:
            d.ellipse([ex - 30, ey - 19, ex + 30, ey + 19], fill=(110, 86, 76)); d.line([(ex - 30, ey), (ex + 30, ey)], fill=(30, 20, 18), width=5)
            continue
        d.ellipse([ex - 30, ey - 19, ex + 30, ey + 19], fill=(205, 208, 215))
        ix = ex + mira * 14
        d.ellipse([ix - 11, ey - 11, ix + 11, ey + 11], fill=(36, 24, 18)); d.ellipse([ix - 5, ey - 5, ix + 5, ey + 5], fill=(2, 2, 3))
        d.ellipse([ix + 2, ey - 8, ix + 7, ey - 3], fill=(170, 200, 255))


def fin_bocina(arg=""):
    return bocina("fin")


# ---------------------------------------------------------------- animación
def _sumar_luz(im, luz, k, tinte=None):
    if k <= 0.001: return im
    a = np.asarray(im).astype(np.float32) + luz * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    bn = nombre.split(":")[0]
    if bn in ("bocina", "fin_bocina", "cafe_bocina"):
        segs, alt = _anillo_estado(flags, ts, p, tt, h0, hd)
        cx, cy, rx, ry, gr = extra["ring"]
        k = sum(segs) / 12
        im = _sumar_luz(base, extra["luz"], 1.1 * k)
        lay = _anillo_img(cx, cy, rx, ry, gr, segs, alt=alt)
        im = ImageChops.add(im, lay)
        if bn == "cafe_bocina":
            d = ImageDraw.Draw(im); vx, vy = extra["vapor"]
            for j in range(3):   # vapor del café
                ph = (tt * 0.5 + j / 3) % 1.0
                y = vy - 40 - 220 * ph; x = vx + 20 * math.sin(tt * 2 + j * 2)
                d.arc([x - 18, y - 40, x + 18, y + 40], 100 + 60 * j, 260 + 60 * j, fill=(90, 94, 102), width=3)
        return im
    if bn == "pasillo_casa":
        im = base.copy(); d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = extra["puerta"]
        k = 0.92 + 0.08 * math.sin(tt * 2.3) * math.sin(tt * 0.7)   # la luz del baño tiembla con el vapor
        x0, y0, x1, y1 = extra["puerta"]
        a = np.asarray(im.crop((x0 - 200, y0 - 100, x1 + 200, y1 + 400))).astype(np.float32) * k
        im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x0 - 200, y0 - 100))
        return im
    if bn == "busqueda":
        dx = 260 * math.sin(tt * 2.1 + {"closet": 0, "cama": 1.5, "cochera": 3}[extra["v"]]) + 120 * math.sin(tt * 5.3)
        dy = 120 * math.sin(tt * 1.6) - 200
        M = extra["mask"]
        x0 = int(W2 / 2 - dx); y0 = int(H2 / 2 - dy)
        m = M[y0:y0 + H2, x0:x0 + W2]
        out = extra["dark"] + (extra["lit"] - extra["dark"]) * m
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if bn == "bano_vapor":
        return base
    if bn == "puerta_lluvia":
        im = base.copy(); d = ImageDraw.Draw(im)
        for i, (gx, gy) in enumerate(extra["gotas"]):   # gotas que le escurren del pelo
            ph = (tt * 0.9 + i * 0.37) % 1.0
            y = gy + 160 * ph
            d.ellipse([gx - 5, y - 8, gx + 5, y + 8], fill=(170, 190, 220))
        if "trueno" in flags:   # relámpago lejano
            k = math.exp(-abs(ts - 0.9) * 14) + 0.6 * math.exp(-abs(ts - 1.15) * 20)
            if k > 0.02:
                a = np.asarray(im).astype(np.float32); a += k * np.array([90, 100, 130]); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        return im
    if bn == "cama_almohadas":
        k = 1.0 - 0.35 * p                                  # la lámpara se va apagando
        if (tt * 3.1) % 1.0 < 0.05: k *= 0.6
        a = np.asarray(base).astype(np.float32) * k
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if bn == "app_historial":
        lista = extra["lista"]
        q = _ease(p) if "scroll" in flags else 0.0
        off = int(q * (150 * 9 + 280))
        def dib(d, c):
            vis = lista.crop((0, off, AM.SW, off + AM.SH - 160 - 150))
            mk = Image.new("L", vis.size, 255)
            c.paste(vis, (AM.SCR[0], AM.SCR[1] + 150), mk)
        extra["capas"] = [AM._capa_viva(extra, "tel", 0.18, dib), (extra["mano"], 0.45)]
        return base
    if bn == "cama_cenital":
        im = base.copy(); d = ImageDraw.Draw(im)
        ax, ay = CEN_A
        abre = "abrir_ojos" in flags and ts > h0 + hd * 0.55
        sola = "abrir_ojos" in flags
        _cara_andres(d, ax, ay, 0.95, sonrie=False, ojos=1.0 if abre else 0.0)
        habla = "voz:andres" in flags and h0 <= ts <= h0 + hd
        boca = 10 + 12 * abs(math.sin(tt * 13)) if habla else 4
        d.ellipse([ax - 30, ay + 96 - boca / 2, ax + 30, ay + 96 + boca / 2], fill=(50, 22, 24))
        parp = (tt % 4.1) < 0.12 and "respira" not in flags
        _ojos_lucia(d, tt, mira=-0.9 if ("voz:andres" in flags or sola) else 0.0, parp=parp)
        if sola:   # el anillo azul ilumina la recámara y la cara de él
            k = 0.0 if p < 0.15 else min(1.0, (p - 0.15) / 0.05)
            if k > 0:
                if "_azul" not in extra:
                    extra["_azul"] = S.mapa_luz(0.0, [(1188, 720, 900, 700, 0.9), (ax, ay, 260, 260, 0.5)])[..., None] * np.array([60, 120, 255], np.float32)
                a = np.asarray(im).astype(np.float32) * (1 + 0.4 * k) + extra["_azul"] * k * 0.6
                im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        return im
    return base


ESCENAS = {"bocina": bocina, "cafe_bocina": cafe_bocina, "fin_bocina": fin_bocina, "pasillo_casa": pasillo_casa,
           "busqueda": busqueda, "bano_vapor": bano_vapor, "puerta_lluvia": puerta_lluvia, "cama_almohadas": cama_almohadas,
           "app_historial": app_historial, "celular_buro": celular_buro, "cama_cenital": cama_cenital}

FOCO = {"bocina": (594, 780), "cafe_bocina": (640, 760), "fin_bocina": (594, 700), "pasillo_casa": (560, 860),
        "busqueda": (594, 900), "bano_vapor": (594, 700), "puerta_lluvia": (330, 780), "cama_almohadas": (594, 830),
        "app_historial": (594, 800), "celular_buro": (594, 720), "cama_cenital": (600, 720)}


# ---------------------------------------------------------------- sonidos
_t, _filtro = AM._t, AM._filtro


def _nota(SR, fr, secs, dec=6.0):
    t = _t(SR, secs)
    return (np.sin(2 * np.pi * fr * t) + 0.25 * np.sin(4 * np.pi * fr * t)) * np.exp(-t * dec) * np.minimum(1, t * 300)


def s_activa(SR, rng, dur):
    """Tono de activación de bocina genérica: dos notas suaves que suben."""
    y = np.zeros(int(0.9 * SR)); a = _nota(SR, 659.3, 0.6); b = _nota(SR, 987.8, 0.7)
    y[:len(a)] += a; y[int(0.12 * SR):int(0.12 * SR) + len(b)] += b
    return 0.45 * y


def s_bip(SR, rng, dur):
    return 0.35 * _nota(SR, 1318.5, 0.25, 14)


def s_bip_alto(SR, rng, dur):
    y = np.zeros(int(0.5 * SR)); a = _nota(SR, 1975.5, 0.18, 18)
    y[:len(a)] += a; y[int(0.2 * SR):int(0.2 * SR) + len(a)] += a
    return 0.4 * y


def s_niega(SR, rng, dur):
    """Tono de "sin permiso": dos notas que bajan."""
    y = np.zeros(int(0.9 * SR)); a = _nota(SR, 880, 0.5); b = _nota(SR, 587.3, 0.6)
    y[:len(a)] += a; y[int(0.16 * SR):int(0.16 * SR) + len(b)] += b
    return 0.45 * y


def s_regadera(SR, rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    y = _filtro(rng.normal(0, 1, n), SR, 1200, 9000) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.4 * t))
    y += 0.5 * _filtro(rng.normal(0, 1, n), SR, 200, 900)
    return 0.12 * y * np.minimum(1, t / 0.2) * np.minimum(1, (dur - t) / 0.2)


def s_lluvia(SR, rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    y = _filtro(rng.normal(0, 1, n), SR, 800, 7000) * 0.6 + _filtro(rng.normal(0, 1, n), SR, 80, 500)
    gotas = (rng.random(n) < 0.0015) * rng.uniform(0.5, 2, n)
    y += np.convolve(gotas, np.exp(-np.arange(200) / 30) * np.sin(np.arange(200) * 0.9), "same") * 0.3
    return 0.16 * y * np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)


def s_trueno(SR, rng, dur):
    t = _t(SR, 3.0)
    y = _filtro(rng.normal(0, 1, len(t)), SR, 30, 260) * (np.exp(-t * 1.3) * (1 - np.exp(-t * 12)))
    y += 0.5 * _filtro(rng.normal(0, 1, len(t)), SR, 300, 1200) * np.exp(-t * 6)
    return 0.6 * y / (np.abs(y).max() + 1e-9)


def s_closet(SR, rng, dur):
    """Puerta de clóset corrediza + cortina metálica de la cochera (cortes rápidos)."""
    t = _t(SR, 0.7)
    y = _filtro(rng.normal(0, 1, len(t)), SR, 200, 2500) * np.exp(-t * 6) * 0.6
    y += 0.8 * np.sin(2 * np.pi * (90 - 40 * t) * t) * np.exp(-t * 18)
    return 0.6 * y


def s_cortina(SR, rng, dur):
    t = _t(SR, 1.4)
    rat = (np.sin(2 * np.pi * 22 * t) > 0.6).astype(float)
    y = _filtro(rng.normal(0, 1, len(t)) * (0.3 + rat), SR, 300, 5000) * np.exp(-t * 1.5)
    g = AM._golpe_metal(SR, rng, 0.5)[:len(t)]; y[:len(g)] += 0.4 * g
    return 0.4 * y


def s_scroll(SR, rng, dur):
    n = int(dur * SR); y = np.zeros(n); tk = _nota(SR, 3200, 0.03, 120)
    b = 0.1
    while b < dur - 0.1:
        i0 = int(b * SR); y[i0:i0 + len(tk)] += tk[:n - i0]
        b += 0.09 + 0.12 * (b / dur)
    return 0.3 * y


SONIDOS = {"activa": s_activa, "bip": s_bip, "bip_alto": s_bip_alto, "niega": s_niega, "regadera": s_regadera,
           "lluvia": s_lluvia, "trueno": s_trueno, "closet": s_closet, "cortina": s_cortina, "scroll": s_scroll}


# ---------------------------------------------------------------- voz de la bocina: más limpia y "sintética"
def _bocina_voz(x, SR=44100):
    if x is None or len(x) == 0: return x
    y = _filtro(x, SR, 180, 7500)
    d = int(0.0021 * SR)    # peine corto: timbre metálico leve, sin eco
    y = y + 0.35 * np.concatenate([np.zeros(d), y[:-d]])
    return y * (np.abs(x).max() + 1e-9) / (np.abs(y).max() + 1e-9)


if not getattr(V, "_filtro_somos_tres", False):
    _sint2 = V.sintetizar

    def _sintetizar2(segmentos, cfg, modo, cache="voz_cache"):
        clips, msg = _sint2(segmentos, cfg, modo, cache)
        return [(_bocina_voz(c, V.SR) if (c is not None and V.personaje(s) == "bocina") else c) for s, c in zip(segmentos, clips)], msg
    V.sintetizar = _sintetizar2
    V._filtro_somos_tres = True
