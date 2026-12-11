"""Escenas, animación y sonidos de "Reza por mí" (módulo propio, ver README: "Módulo propio por historia").

Personajes fijos (no cambiar entre escenas):
  Itzel (7 años): dos trenzas negras con listones VERDES, pijama LILA de manga larga, ojos SIEMPRE cerrados,
                  abraza el rebozo rojo y morado de la abuela.
  Lucía (mamá):   pelo negro largo, suelto y despeinado; camisón BLANCO hasta la rodilla; descalza;
                  pulsera ROJA de hilo en la muñeca IZQUIERDA. Siempre en silueta (no se le ven los ojos hasta el reflejo final).
  Abuela Chela:   pelo blanco en trenza enrollada, huipil con flores rojas, el mismo rebozo rojo/morado.
  Canelo (perro): mestizo color canela, oreja caída, collar AZUL.
Paleta: noche azul fría; único acento cálido = rebozo (y las veladoras del altar). Reloj en rojo.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import escenas as S
from escenas import W2, H2, vgrad, glow, capa, rellenar, borde, mapa_luz, iluminar, estrella, font

# ---------------- paleta y personajes ----------------
PIEL_I = (150, 112, 92)       # Itzel (morena clara)
PIEL_M = (132, 100, 84)       # Lucía
PIEL_A = (120, 92, 78)        # abuela
PELO = (9, 8, 11)
LILA = (122, 100, 160)
VERDE = (40, 150, 85)
REBOZO = (168, 30, 52)
REBOZO_M = (96, 34, 112)
CAMISON = (150, 156, 172)
CANELA = (160, 106, 58)
COLLAR = (40, 90, 200)
PULSERA = (230, 30, 40)
RIM = (130, 160, 220)


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def a_rgba(img, mask):
    """Imagen RGB + máscara L -> capa RGBA del tamaño del lienzo."""
    out = img.convert("RGBA"); out.putalpha(mask); return out


def capa_silueta(mask, color, luz=(1, -1), rim=RIM, k=8, fuerza=1.2, blur=3):
    """Capa de primer plano: silueta casi negra con borde de luz."""
    im = Image.new("RGB", (W2, H2), color)
    u = np.asarray(mask, np.float32) / 255
    im = borde(im, u, luz, rim, k, fuerza, blur)
    return a_rgba(im, mask)


def oscurecer(img, k):
    return Image.fromarray(np.clip(np.asarray(img, np.float32) * k, 0, 255).astype(np.uint8))


# ---- Itzel (todas las escenas la dibujan con esta función) ----
def itzel(img, hx, hy, s=1.0, luz=(1, -1), amb=0.32, focos=None, apretados=False, rebozo=True, rim=RIM):
    """Dibuja a Itzel sentada (cabeza en hx, hy). Devuelve (img, info) con la boca y el color de piel ya iluminados."""
    parts = []
    S_ = lambda v: v * s
    # pelo de atrás
    p = capa(parts, PELO)
    p.ellipse([hx - S_(122), hy - S_(140), hx + S_(122), hy + S_(70)], fill=255)
    # cuerpo (pijama lila)
    b = capa(parts, LILA)
    b.polygon([(hx - S_(150), hy + S_(175)), (hx + S_(150), hy + S_(175)), (hx + S_(250), hy + S_(330)),
               (hx + S_(270), hy + S_(760)), (hx - S_(270), hy + S_(760)), (hx - S_(250), hy + S_(330))], fill=255)
    b.ellipse([hx - S_(260), hy + S_(170), hx + S_(260), hy + S_(420)], fill=255)
    # cuello y cara
    f = capa(parts, PIEL_I)
    f.rectangle([hx - S_(42), hy + S_(90), hx + S_(42), hy + S_(200)], fill=255)
    f.ellipse([hx - S_(105), hy - S_(120), hx + S_(105), hy + S_(130)], fill=255)
    f.ellipse([hx - S_(122), hy - S_(10), hx - S_(92), hy + S_(45)], fill=255)   # orejas
    f.ellipse([hx + S_(92), hy - S_(10), hx + S_(122), hy + S_(45)], fill=255)
    # pelo de enfrente (raya en medio, bien peinado hacia las trenzas)
    h = capa(parts, PELO)
    h.chord([hx - S_(114), hy - S_(136), hx + S_(114), hy + S_(70)], 180, 360, fill=255)
    h.polygon([(hx - S_(114), hy - S_(30)), (hx - S_(60), hy - S_(70)), (hx - S_(100), hy + S_(30))], fill=255)
    h.polygon([(hx + S_(114), hy - S_(30)), (hx + S_(60), hy - S_(70)), (hx + S_(100), hy + S_(30))], fill=255)
    # trenzas: cuentas alternadas que caen por delante de los hombros
    tr = capa(parts, PELO)
    for sd in (-1, 1):
        x0, y0 = hx + sd * S_(98), hy + S_(40)
        for k in range(9):
            yy = y0 + k * S_(42); xx = x0 + sd * S_(14) * min(k, 4) / 4 + (S_(9) if k % 2 else -S_(9))
            tr.ellipse([xx - S_(26), yy - S_(24), xx + S_(26), yy + S_(26)], fill=255)
    # rebozo abrazado al pecho
    if rebozo:
        r = capa(parts, REBOZO)
        r.rounded_rectangle([hx - S_(210), hy + S_(300), hx + S_(200), hy + S_(560)], int(S_(90)), fill=255)
        r.polygon([(hx - S_(210), hy + S_(400)), (hx - S_(290), hy + S_(700)), (hx - S_(120), hy + S_(700)), (hx - S_(60), hy + S_(520))], fill=255)
    # manitas sobre el rebozo
    m = capa(parts, PIEL_I)
    m.ellipse([hx - S_(140), hy + S_(380), hx - S_(40), hy + S_(460)], fill=255)
    m.ellipse([hx + S_(30), hy + S_(350), hx + S_(130), hy + S_(430)], fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    if rebozo:   # rayas moradas y fleco
        for k in range(-4, 6):
            x = hx + S_(k * 42)
            d.line([(x - S_(60), hy + S_(305)), (x + S_(40), hy + S_(555))], fill=REBOZO_M, width=max(3, int(S_(12))))
        for k in range(14):
            x = hx - S_(280) + S_(k * 12)
            d.line([(x, hy + S_(690)), (x - S_(6), hy + S_(740))], fill=REBOZO, width=max(2, int(S_(5))))
    # mangas lilas sobre el rebozo (brazos que abrazan)
    d.polygon([(hx - S_(250), hy + S_(330)), (hx - S_(150), hy + S_(400)), (hx - S_(120), hy + S_(460)), (hx - S_(270), hy + S_(520))], fill=LILA)
    d.polygon([(hx + S_(250), hy + S_(330)), (hx + S_(140), hy + S_(370)), (hx + S_(110), hy + S_(430)), (hx + S_(270), hy + S_(480))], fill=LILA)
    # listones verdes al final de las trenzas
    for sd in (-1, 1):
        lx, ly = hx + sd * S_(112), hy + S_(40) + 8 * S_(42) + S_(26)
        d.polygon([(lx, ly), (lx - S_(38), ly - S_(22)), (lx - S_(38), ly + S_(22))], fill=VERDE)
        d.polygon([(lx, ly), (lx + S_(38), ly - S_(22)), (lx + S_(38), ly + S_(22))], fill=VERDE)
        d.polygon([(lx - S_(6), ly), (lx - S_(22), ly + S_(60)), (lx - S_(6), ly + S_(55))], fill=VERDE)
        d.polygon([(lx + S_(6), ly), (lx + S_(22), ly + S_(60)), (lx + S_(6), ly + S_(55))], fill=VERDE)
        d.ellipse([lx - S_(10), ly - S_(10), lx + S_(10), ly + S_(10)], fill=(30, 110, 60))
    d.line([(hx, hy - S_(134)), (hx, hy - S_(80))], fill=(40, 38, 46), width=max(2, int(S_(4))))   # raya del pelo
    # ojos cerrados (siempre), cejas, nariz
    ow = max(3, int(S_(7)))
    for sd in (-1, 1):
        ex, ey = hx + sd * S_(42), hy + S_(14)
        if apretados:
            d.line([(ex - S_(30), ey - S_(6)), (ex, ey + S_(4)), (ex + S_(30), ey - S_(6))], fill=(30, 18, 16), width=ow + 2)
            for q in range(3):
                d.line([(ex + sd * S_(32), ey - S_(10) + q * S_(9)), (ex + sd * S_(46), ey - S_(14) + q * S_(12))], fill=(80, 55, 48), width=max(2, int(S_(3))))
            d.line([(ex - S_(32), ey - S_(40)), (ex + S_(30), ey - S_(30) + sd * S_(8))], fill=(25, 18, 16), width=ow + 2)
        else:
            d.arc([ex - S_(30), ey - S_(16), ex + S_(30), ey + S_(14)], 15, 165, fill=(30, 18, 16), width=ow)
            for q in (-1, 0, 1):
                d.line([(ex + q * S_(14), ey + S_(13)), (ex + q * S_(16), ey + S_(22))], fill=(30, 18, 16), width=max(2, int(S_(3))))
            d.arc([ex - S_(34), ey - S_(50), ex + S_(34), ey - S_(18)], 200, 340, fill=(25, 18, 16), width=ow)
    d.line([(hx, hy + S_(30)), (hx - S_(10), hy + S_(62)), (hx + S_(4), hy + S_(66))], fill=(110, 80, 66), width=max(2, int(S_(4))))
    boca = (hx, hy + S_(92))
    d.ellipse([boca[0] - S_(18), boca[1] - S_(5), boca[0] + S_(18), boca[1] + S_(7)], fill=(90, 44, 44))
    fo = focos if focos is not None else [(hx + S_(260), hy - S_(200), S_(500), S_(600), 0.75)]
    mp = mapa_luz(amb, fo)
    img = iluminar(img, mp)
    img = borde(img, u, luz, rim, max(4, int(S_(8))), 1.2, 3)
    k = float(mp[int(boca[1]), int(boca[0])])
    return img, dict(boca=boca, s=s, piel=tuple(int(v * k) for v in PIEL_I), labio=tuple(int(v * k) for v in (90, 44, 44)),
                     oscuro=tuple(int(v * k) for v in (40, 14, 16)))


def boca_rezo(d, info, tt, fuerza=1.0, rapido=1.0):
    """Labios que rezan: abren y cierran a ritmo de sílaba, con pausas de respiración."""
    bx, by = info["boca"]; s = info["s"]
    ph = tt * 6.5 * rapido
    abre = max(0.0, math.sin(ph)) * (0.55 + 0.45 * math.sin(ph * 0.37 + 1)) * fuerza
    if (tt * rapido) % 3.2 > 2.7: abre *= 0.15          # pausa de respiración entre frases
    d.ellipse([bx - 24 * s, by - 9 * s, bx + 24 * s, by + 11 * s], fill=info["piel"])
    h = (3 + 16 * abre) * s
    d.ellipse([bx - (14 + 4 * abre) * s, by - 4 * s, bx + (14 + 4 * abre) * s, by - 4 * s + h + 4 * s], fill=info["labio"])
    if abre > 0.25:
        d.ellipse([bx - 9 * s, by - 1 * s, bx + 9 * s, by - 1 * s + h * 0.7], fill=info["oscuro"])


# ---- llamas de veladora (sprites precalculados) ----
_LL = {}


def _sprite_llama(h):
    if h not in _LL:
        w = int(h * 2.2); hh = int(h * 3)
        lay = Image.new("RGB", (w, hh), 0); d = ImageDraw.Draw(lay)
        cx, cy = w // 2, int(hh * 0.62)
        d.ellipse([cx - h * 0.18, cy - h * 0.55, cx + h * 0.18, cy + h * 0.12], fill=(255, 170, 70))
        d.ellipse([cx - h * 0.09, cy - h * 0.3, cx + h * 0.09, cy + h * 0.1], fill=(255, 245, 200))
        core = lay.filter(ImageFilter.GaussianBlur(max(1, h * 0.04)))
        halo = lay.filter(ImageFilter.GaussianBlur(h * 0.45))
        _LL[h] = (np.asarray(core, np.float32), np.asarray(halo, np.float32), cx, cy)
    return _LL[h]


def llama(im_arr, x, y, h, tt, seed=0, k=1.0):
    """Suma una llama viva (tamaño y brillo que tiemblan) en (x, y) = base de la llama."""
    core, halo, cx, cy = _sprite_llama(h)
    f = k * (0.8 + 0.2 * math.sin(tt * 9.3 + seed) * math.sin(tt * 3.7 + seed * 2) + 0.08 * math.sin(tt * 23 + seed))
    dx = int(3 * math.sin(tt * 5.1 + seed))
    x0, y0 = int(x - cx + dx), int(y - cy)
    hh, w = core.shape[:2]
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W2, x0 + w), min(H2, y0 + hh)
    if ax1 <= ax0 or ay1 <= ay0: return f
    sl = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
    im_arr[ay0:ay1, ax0:ax1] += core[sl] * f + halo[sl] * (1.4 * f)
    return f


def humo(d, x, y, tt, seed=0, alto=420, col=(70, 70, 82)):
    """Hilo de humo que sube y ondula."""
    pts = []
    for k in range(18):
        u = k / 17
        pts.append((x + 26 * u * math.sin(tt * 1.3 + u * 7 + seed) + 40 * u * u * math.sin(seed), y - alto * u))
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=col, width=3)


# =====================================================================
#  1. Itzel reza dormida, sentada en su cama (contraluz de luna)
# =====================================================================
VENTANA = (720, 250, 1040, 700)


def _cuarto_itzel(con_itzel=True, hx=560, hy=760, esc=1.0):
    img = vgrad(W2, H2, (7, 9, 20), (4, 5, 11))
    d = ImageDraw.Draw(img)
    wx0, wy0, wx1, wy1 = VENTANA
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([wx0, wy0, wx1, wy1], fill=(55, 75, 125))
    ld.ellipse([900, 300, 990, 390], fill=(210, 222, 245))
    beam = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(beam).polygon([(wx0, wy1), (wx1, wy1), (760, 1900), (180, 1900)], fill=45)
    lay = Image.composite(Image.new("RGB", (W2, H2), (55, 75, 125)), lay, beam.filter(ImageFilter.GaussianBlur(50)))
    img = glow(ImageChops.add(img, lay), lay, 70, 0.6)
    d = ImageDraw.Draw(img)
    d.rectangle([wx0, wy0, wx1, wy1], outline=(3, 3, 7), width=20)
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=(3, 3, 7), width=14)
    d.line([(wx0, (wy0 + wy1) // 2), (wx1, (wy0 + wy1) // 2)], fill=(3, 3, 7), width=14)
    # cortina de flores del cuarto de niña
    d.polygon([(680, 220), (770, 220), (740, 780), (650, 800)], fill=(10, 10, 20))
    # cabecera de la cama con estrellitas pintadas
    d.rounded_rectangle([200, 820, 960, 1250], 60, fill=(9, 9, 16))
    for (x, y) in ((280, 900), (880, 920), (320, 1150), (860, 1170)):
        estrella(d, x, y, 22, (28, 28, 44))
    # cama y cobija
    d.rectangle([110, 1240, 1080, 1700], fill=(14, 16, 30))
    d.polygon([(110, 1380), (1080, 1330), (1100, 1720), (90, 1740)], fill=(22, 26, 46))
    # buró con veladora apagada y foto chiquita
    d.rectangle([20, 1220, 170, 1700], fill=(6, 6, 10))
    if con_itzel:
        img, info = itzel(img, hx, hy, esc, luz=(1, -1), amb=0.3, focos=[(hx + 300, hy - 300, 600, 700, 0.8), (hx, hy + 40, 220 * esc, 240 * esc, 0.35)])
    else:
        info = None
    return img, info


def _capas_cuarto():
    # marco de la puerta (estamos parados en el umbral) + pie de la cama en primer plano
    m = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(m)
    d.rectangle([0, 0, 120, H2], fill=255)
    d.rectangle([120, 0, 150, H2], fill=180)
    m2 = Image.new("L", (W2, H2), 0); d2 = ImageDraw.Draw(m2)
    d2.rounded_rectangle([60, 1790, 1240, 2160], 40, fill=255)
    for x in (230, 1010):
        d2.rounded_rectangle([x - 26, 1700, x + 26, 1800], 18, fill=255)
    return [(capa_silueta(m2, (6, 7, 13), (0, -1), (110, 140, 200), 8, 1.0), 0.45),
            (capa_silueta(m, (4, 4, 8), (1, 0), (120, 150, 210), 10, 1.2), 0.85)]


def itzel_reza(arg=""):
    img, info = _cuarto_itzel(True, 560, 700, 1.3)
    return img, dict(info=info, capas=_capas_cuarto())


# =====================================================================
#  2. Altar de la abuela Chela (veladoras, cempasúchil, foto)
# =====================================================================
FOTO_A = (380, 560, 810, 1110)
VELAS = [(220, 1170, 46), (410, 1215, 40), (780, 1215, 40), (970, 1170, 46)]


def retrato_abuela(w, h, fondo=(150, 128, 98)):
    """Foto de la abuela Chela: trenza blanca enrollada, huipil con flores rojas, rebozo."""
    im = vgrad(w, h, fondo, tuple(int(v * 0.7) for v in fondo))
    parts = []
    cx, cy, r = w // 2, int(h * 0.36), w * 0.2
    sc = w / 450
    rb = capa_local = None
    hp = Image.new("L", (w, h), 0); hd = ImageDraw.Draw(hp)
    hd.polygon([(cx - 1.9 * r, h), (cx - 1.6 * r, cy + 1.6 * r), (cx, cy + 1.2 * r), (cx + 1.6 * r, cy + 1.6 * r), (cx + 1.9 * r, h)], fill=255)
    im = Image.composite(Image.new("RGB", (w, h), (225, 215, 195)), im, hp)   # huipil blanco
    d = ImageDraw.Draw(im)
    rr = random.Random(4)
    for k in range(14):   # flores rojas bordadas
        x = cx + rr.uniform(-1.3, 1.3) * r; y = cy + rr.uniform(1.6, 2.6) * r
        for a in range(5):
            d.ellipse([x + 10 * sc * math.cos(a * 1.256) - 7 * sc, y + 10 * sc * math.sin(a * 1.256) - 7 * sc,
                       x + 10 * sc * math.cos(a * 1.256) + 7 * sc, y + 10 * sc * math.sin(a * 1.256) + 7 * sc], fill=(180, 30, 40))
        d.ellipse([x - 4 * sc, y - 4 * sc, x + 4 * sc, y + 4 * sc], fill=(230, 190, 60))
    # rebozo sobre los hombros
    d.polygon([(cx - 1.9 * r, cy + 1.8 * r), (cx - 1.5 * r, cy + 1.3 * r), (cx - 0.6 * r, cy + 2.4 * r), (cx - 1.0 * r, h), (cx - 1.9 * r, h)], fill=REBOZO)
    d.polygon([(cx + 1.9 * r, cy + 1.8 * r), (cx + 1.5 * r, cy + 1.3 * r), (cx + 0.6 * r, cy + 2.4 * r), (cx + 1.0 * r, h), (cx + 1.9 * r, h)], fill=REBOZO)
    for k in range(6):
        d.line([(cx - 1.8 * r + k * 14 * sc, cy + 1.7 * r + k * 10 * sc), (cx - 1.2 * r + k * 10 * sc, h)], fill=REBOZO_M, width=int(5 * sc))
        d.line([(cx + 1.8 * r - k * 14 * sc, cy + 1.7 * r + k * 10 * sc), (cx + 1.2 * r - k * 10 * sc, h)], fill=REBOZO_M, width=int(5 * sc))
    # cara y cuello
    d.rectangle([cx - 0.35 * r, cy + 0.8 * r, cx + 0.35 * r, cy + 1.4 * r], fill=PIEL_A)
    d.ellipse([cx - 0.85 * r, cy - r, cx + 0.85 * r, cy + 1.1 * r], fill=PIEL_A)
    # pelo blanco con trenza enrollada arriba
    d.chord([cx - 0.92 * r, cy - 1.08 * r, cx + 0.92 * r, cy + 0.5 * r], 180, 360, fill=(215, 215, 220))
    for k in range(5):
        rr2 = 0.75 * r - k * 0.1 * r
        d.arc([cx - rr2, cy - 1.55 * r - rr2 * 0.3, cx + rr2, cy - 1.55 * r + rr2 * 0.6], 0, 360, fill=(200, 200, 208), width=int(9 * sc))
    d.ellipse([cx - 0.7 * r, cy - 1.7 * r, cx + 0.7 * r, cy - 0.85 * r], outline=(185, 185, 195), width=int(10 * sc))
    # gesto sereno: ojos entrecerrados, arrugas, boca firme
    for sd in (-1, 1):
        ex, ey = cx + sd * 0.35 * r, cy - 0.05 * r
        d.arc([ex - 0.2 * r, ey - 0.08 * r, ex + 0.2 * r, ey + 0.12 * r], 10, 170, fill=(50, 32, 26), width=int(5 * sc))
        d.line([(ex + sd * 0.22 * r, ey), (ex + sd * 0.32 * r, ey + 0.08 * r)], fill=(90, 66, 56), width=int(3 * sc))
    d.line([(cx - 0.25 * r, cy + 0.6 * r), (cx + 0.25 * r, cy + 0.6 * r)], fill=(70, 40, 36), width=int(6 * sc))
    d.arc([cx - 0.55 * r, cy + 0.3 * r, cx - 0.15 * r, cy + 0.8 * r], 120, 200, fill=(95, 70, 60), width=int(3 * sc))
    d.arc([cx + 0.15 * r, cy + 0.3 * r, cx + 0.55 * r, cy + 0.8 * r], 340, 60, fill=(95, 70, 60), width=int(3 * sc))
    d.line([(cx, cy + 0.05 * r), (cx - 0.08 * r, cy + 0.35 * r), (cx + 0.05 * r, cy + 0.38 * r)], fill=(90, 66, 56), width=int(4 * sc))
    return im


def altar(arg=""):
    img = vgrad(W2, H2, (6, 5, 8), (10, 7, 6))
    d = ImageDraw.Draw(img)
    # pared con papel picado colgando
    for k in range(9):
        x = 40 + k * 135
        d.polygon([(x, 190), (x + 110, 190), (x + 110, 320), (x + 55, 345), (x, 320)], fill=(30, 14, 30) if k % 2 else (14, 26, 30))
    d.line([(0, 190), (W2, 190)], fill=(20, 18, 20), width=4)
    # mesa del altar con mantel bordado
    d.rectangle([60, 1230, 1128, 1800], fill=(36, 30, 32))
    d.rectangle([60, 1230, 1128, 1270], fill=(60, 50, 52))
    for k in range(18):
        estrella(d, 100 + k * 58, 1320, 12, (90, 30, 40))
    # foto enmarcada de la abuela
    fx0, fy0, fx1, fy1 = FOTO_A
    d.rectangle([fx0 - 34, fy0 - 34, fx1 + 34, fy1 + 34], fill=(60, 40, 24))
    d.rectangle([fx0 - 12, fy0 - 12, fx1 + 12, fy1 + 12], fill=(30, 20, 12))
    img.paste(retrato_abuela(fx1 - fx0, fy1 - fy0), (fx0, fy0))
    d = ImageDraw.Draw(img)
    d.polygon([(fx1 - 90, fy0 - 34), (fx1 + 34, fy0 - 34), (fx1 + 34, fy0 + 90)], fill=(3, 3, 3))   # moño de luto
    # rebozo doblado colgando del marco
    d.polygon([(fx0 - 40, fy0 + 60), (fx0 + 40, fy0 + 20), (fx0 + 10, fy1 + 60), (fx0 - 70, fy1 + 90)], fill=REBOZO)
    for k in range(5):
        d.line([(fx0 - 50 + k * 18, fy0 + 70), (fx0 - 60 + k * 16, fy1 + 80)], fill=REBOZO_M, width=6)
    # veladoras (vaso) + cempasúchil seco
    for (x, y, h) in VELAS:
        d.rectangle([x - h * 0.7, y, x + h * 0.7, y + h * 2.2], fill=(120, 90, 60))
        d.rectangle([x - h * 0.7, y + h * 0.6, x + h * 0.7, y + h * 1.4], fill=(150, 40, 50))
        d.line([(x, y), (x, y - 14)], fill=(20, 15, 10), width=4)
    rr = random.Random(9)
    for k in range(40):
        x, y = rr.uniform(80, 1110), rr.uniform(1260, 1440)
        r = rr.uniform(16, 30)
        d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=(150, 80, 20) if k % 3 else (110, 55, 15))
    # luz cálida de las veladoras (una sola fuente: el grupo de velas)
    mp = mapa_luz(0.22, [(594, 1130, 520, 520, 1.15), (594, 820, 300, 380, 0.45)])
    img = iluminar(img, mp)
    # primer plano: flores de cempasúchil desenfocadas (bokeh) y una veladora grande
    fl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
    rr = random.Random(3)
    for k in range(26):
        x = rr.choice([rr.uniform(-60, 260), rr.uniform(930, 1250)]); y = rr.uniform(1500, 2150)
        r = rr.uniform(50, 110)
        fd.ellipse([x - r, y - r, x + r, y + r], fill=(170, 85, 15, 255) if k % 2 else (120, 60, 12, 255))
    fl = fl.filter(ImageFilter.GaussianBlur(14))
    vg = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); vd = ImageDraw.Draw(vg)
    vd.rectangle([860, 1480, 1060, 1900], fill=(70, 50, 34, 255))
    vd.rectangle([860, 1600, 1060, 1760], fill=(110, 30, 40, 255))
    vg = vg.filter(ImageFilter.GaussianBlur(5))
    return img, dict(capas=[(vg, 0.6), (fl, 0.9)], velas=VELAS + [(960, 1480, 70)])


# =====================================================================
#  3. Manos de Itzel apretando el rebozo (macro)
# =====================================================================
def manos_rebozo(arg=""):
    img = vgrad(W2, H2, (8, 8, 18), (4, 4, 9))
    d = ImageDraw.Draw(img)
    # pijama lila (pecho) de fondo
    d.rectangle([0, 300, W2, H2], fill=LILA)
    for k in range(6):
        d.arc([-200 + k * 260, 260, 200 + k * 260, 700], 20, 160, fill=(100, 80, 140), width=6)
    # trenza con listón verde que cae del lado izquierdo
    for k in range(9):
        y = 300 + k * 70; x = 230 + (14 if k % 2 else -14)
        d.ellipse([x - 44, y - 40, x + 44, y + 44], fill=PELO)
    lx, ly = 230, 960
    d.polygon([(lx, ly), (lx - 70, ly - 40), (lx - 70, ly + 40)], fill=VERDE)
    d.polygon([(lx, ly), (lx + 70, ly - 40), (lx + 70, ly + 40)], fill=VERDE)
    d.polygon([(lx - 10, ly), (lx - 40, ly + 110), (lx - 10, ly + 100)], fill=VERDE)
    img = iluminar(img, mapa_luz(0.28, [(900, 400, 700, 700, 0.6)]))
    return img, dict(capas=_capa_manos())


def _rebozo_manos(apriete=0.0):
    """Capa del rebozo con las manitas que lo aprietan (se regenera con el apriete)."""
    lay = Image.new("RGB", (W2, H2), 0)
    parts = []
    sq = 26 * apriete
    r = capa(parts, REBOZO)
    r.polygon([(60, 640 + sq), (1130, 600 + sq), (1160, 1280), (30, 1320)], fill=255)
    lay, u = rellenar(lay, parts)
    d = ImageDraw.Draw(lay)
    for k in range(-6, 12):
        x = k * 90
        d.line([(x, 640 + sq), (x + 260, 1300)], fill=REBOZO_M, width=22)
        d.line([(x + 30, 640 + sq), (x + 290, 1300)], fill=(120, 40, 70), width=5)
    for k in range(5):   # la tela se frunce donde la aprietan
        d.arc([330 + k * 90, 830 + sq, 470 + k * 90, 1010 + sq], 200, 340, fill=(90, 16, 30), width=8)
    for k in range(60):  # fleco
        x = 40 + k * 19
        d.line([(x, 1300), (x - 8 + 6 * math.sin(k), 1430)], fill=REBOZO, width=6)
    m = Image.fromarray((u * 255).astype(np.uint8)); md = ImageDraw.Draw(m)
    for k in range(60):
        x = 40 + k * 19
        md.line([(x, 1300), (x - 8 + 6 * math.sin(k), 1430)], fill=255, width=6)
    # manitas: dorso + dedos que se doblan sobre la tela (vista de frente), mangas lilas desde los lados
    PL = (112, 80, 66)
    for (cx, cy, sd) in ((440, 800, -1), (750, 780, 1)):
        cy += sq * 0.6
        hd = ImageDraw.Draw(lay)
        hd.line([(cx + sd * 60, cy - 150), (cx + sd * 420, cy - 420)], fill=LILA, width=210)
        md.line([(cx + sd * 60, cy - 150), (cx + sd * 420, cy - 420)], fill=255, width=210)
        hd.ellipse([cx + sd * 60 - 105, cy - 255, cx + sd * 60 + 105, cy - 45], fill=LILA); md.ellipse([cx + sd * 60 - 105, cy - 255, cx + sd * 60 + 105, cy - 45], fill=255)
        hd.arc([cx + sd * 60 - 105, cy - 255, cx + sd * 60 + 105, cy - 45], 0, 360, fill=(96, 78, 130), width=6)   # puño de la manga
        hand = [(cx - 118, cy - 40), (cx + 118, cy - 40), (cx + 100, cy - 150), (cx - 100, cy - 150)]
        hd.polygon(hand, fill=PIEL_I); md.polygon(hand, fill=255)
        for k in range(4):
            fx = cx - 112 + k * 57 - (3 * apriete if sd < 0 else -3 * apriete)
            box = [fx, cy - 70, fx + 52, cy + 60 - abs(k - 1.5) * 12 + 10 * apriete]
            hd.rounded_rectangle(box, 24, fill=PIEL_I, outline=PL, width=3); md.rounded_rectangle(box, 24, fill=255)
            hd.arc([fx + 8, cy - 62, fx + 44, cy - 38], 200, 340, fill=(185, 150, 135), width=4)   # nudillo
            hd.line([(fx + 12, cy + 2), (fx + 40, cy + 2)], fill=PL, width=3)                       # pliegue
    lay = iluminar(lay, mapa_luz(0.38, [(900, 500, 700, 800, 0.7)]))
    lay = borde(lay, np.asarray(m, np.float32) / 255, (1, -1), (160, 130, 170), 8, 1.0, 3)
    return a_rgba(lay, m)


def _capa_manos():
    return [(_rebozo_manos(0.0), 0.35)]


# =====================================================================
#  4. La mamá en el umbral, vista desde la cama de Itzel
# =====================================================================
PUERTA_U = (400, 330, 790, 1660)


def lucia_silueta(d, cx, top, s=1.0):
    """Lucía de frente: pelo largo suelto y despeinado, camisón hasta la rodilla, descalza (máscara)."""
    S_ = lambda v: v * s
    rr = random.Random(12)
    # pelo (cae hasta media espalda, mechones sueltos)
    d.polygon([(cx - S_(78), top + S_(40)), (cx - S_(120), top + S_(220)), (cx - S_(140), top + S_(470)), (cx - S_(90), top + S_(500)),
               (cx + S_(90), top + S_(500)), (cx + S_(140), top + S_(470)), (cx + S_(120), top + S_(220)), (cx + S_(78), top + S_(40))], fill=255)
    d.ellipse([cx - S_(80), top - S_(10), cx + S_(80), top + S_(170)], fill=255)
    for k in range(16):
        a = -math.pi + k * math.pi / 15
        x0, y0 = cx + S_(78) * math.cos(a), top + S_(70) + S_(85) * math.sin(a)
        d.line([(x0, y0), (x0 + S_(rr.uniform(-40, 40)), y0 - S_(rr.uniform(10, 45)))], fill=255, width=max(2, int(S_(5))))
    for k in range(10):
        x = cx + (-1 if k % 2 else 1) * S_(100 + rr.uniform(0, 45))
        d.line([(x, top + S_(300)), (x + S_(rr.uniform(-25, 25)), top + S_(560))], fill=255, width=max(2, int(S_(6))))
    # cuello, hombros y camisón
    d.rectangle([cx - S_(34), top + S_(150), cx + S_(34), top + S_(230)], fill=255)
    d.polygon([(cx - S_(150), top + S_(240)), (cx + S_(150), top + S_(240)), (cx + S_(175), top + S_(600)),
               (cx + S_(230), top + S_(900)), (cx - S_(230), top + S_(900)), (cx - S_(175), top + S_(600))], fill=255)
    # brazos colgando
    for sd in (-1, 1):
        d.polygon([(cx + sd * S_(140), top + S_(250)), (cx + sd * S_(190), top + S_(280)), (cx + sd * S_(215), top + S_(620)),
                   (cx + sd * S_(205), top + S_(720)), (cx + sd * S_(170), top + S_(720)), (cx + sd * S_(165), top + S_(600))], fill=255)
    # piernas y pies descalzos
    for sd in (-1, 1):
        d.polygon([(cx + sd * S_(40), top + S_(890)), (cx + sd * S_(110), top + S_(890)), (cx + sd * S_(100), top + S_(1170)), (cx + sd * S_(55), top + S_(1170))], fill=255)
        d.ellipse([cx + sd * S_(78) - S_(48), top + S_(1150), cx + sd * S_(78) + S_(48), top + S_(1200)], fill=255)


def mama_umbral(arg=""):
    img = vgrad(W2, H2, (5, 6, 14), (3, 3, 8))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PUERTA_U
    # pared y marco
    d.rectangle([x0 - 50, y0 - 50, x1 + 50, y1], fill=(10, 10, 18))
    # pasillo iluminado (la única luz): cemento pulido, luz fría al fondo
    hall = vgrad(x1 - x0, y1 - y0, (120, 135, 170), (60, 68, 92))
    img.paste(hall, (x0, y0))
    d.polygon([(x0, y1 - 260), (x1, y1 - 260), (x1, y1), (x0, y1)], fill=(80, 88, 112))
    # la hoja de la puerta, abierta hacia dentro, con calcomanías de estrellas
    d.polygon([(x0 - 40, y0 - 40), (x0 - 260, y0 - 140), (x0 - 260, y1 + 140), (x0 - 40, y1 + 10)], fill=(16, 16, 26))
    for (x, y, r) in ((x0 - 150, 600, 30), (x0 - 200, 760, 22), (x0 - 120, 900, 26), (x0 - 180, 1100, 32), (x0 - 110, 1300, 20)):
        estrella(d, x, y, r, (90, 92, 60))
    # piso del cuarto
    d.rectangle([0, y1, W2, H2], fill=(8, 9, 16))
    # Lucía en el umbral (silueta)
    m = Image.new("L", (W2, H2), 0)
    lucia_silueta(ImageDraw.Draw(m), 595, 480, 1.0)
    cam = Image.new("RGB", (W2, H2), (14, 15, 22))
    img = Image.composite(cam, img, m)
    # la luz atraviesa el camisón blanco en el borde (contraluz)
    img = borde(img, np.asarray(m, np.float32) / 255, None, (180, 195, 235), 9, 1.4, 4)
    # luz derramada en el piso del cuarto, con la sombra de Lucía
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.polygon([(x0, y1), (x1, y1), (x1 + 330, H2), (x0 - 330, H2)], fill=(50, 58, 85))
    ld.polygon([(560, y1), (640, y1), (720, H2), (470, H2)], fill=(0, 0, 0))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(18)))
    hl = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(hl).rectangle([x0, y0, x1, y1], fill=(60, 70, 100))
    img = glow(img, hl, 90, 0.7)
    d = ImageDraw.Draw(img)
    # pulsera roja (muñeca izquierda = a la derecha de la imagen), único color
    px, py = 595 + 192, 480 + 680
    d.line([(px - 26, py - 6), (px + 26, py + 6)], fill=PULSERA, width=12)
    pl = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(pl).line([(px - 26, py - 6), (px + 26, py + 6)], fill=(230, 20, 30), width=14)
    img = glow(img, pl, 18, 1.6)
    # primer plano: la cabeza de Itzel (trenzas, listón verde) y la orilla de la cama
    fm = Image.new("L", (W2, H2), 0); fd = ImageDraw.Draw(fm)
    fd.ellipse([-120, 1520, 330, 2000], fill=255)
    for k in range(7):
        y = 1800 + k * 60; x = 290 + (10 if k % 2 else -10)
        fd.ellipse([x - 40, y - 36, x + 40, y + 40], fill=255)
    fd.rectangle([-50, 1950, W2 + 50, H2 + 50], fill=255)
    fc = capa_silueta(fm, (5, 5, 9), (1, -1), (120, 145, 205), 9, 1.1)
    ImageDraw.Draw(fc).polygon([(290, 2000), (240, 1975), (240, 2025)], fill=(30, 110, 60, 255))
    ImageDraw.Draw(fc).polygon([(290, 2000), (340, 1975), (340, 2025)], fill=(30, 110, 60, 255))
    return img, dict(capas=[(fc, 0.8)], pelo=m)


# =====================================================================
#  5. Canelo en el pasillo, gruñéndole a la puerta de la mamá
# =====================================================================
PERRO = dict(x=400, piso=1160)


def perro_pasillo(arg=""):
    img = vgrad(W2, H2, (6, 7, 14), (9, 10, 18))
    d = ImageDraw.Draw(img)
    piso = PERRO["piso"]
    # pared del fondo y piso de cemento pulido
    d.rectangle([0, piso, W2, H2], fill=(20, 22, 30))
    for k in range(6):
        d.line([(0, piso + 60 + k * 150), (W2, piso + 40 + k * 160)], fill=(16, 18, 26), width=3)
    # ventana al fondo (la luna: única luz), a la izquierda
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([60, 420, 250, 800], fill=(60, 80, 130))
    img = glow(ImageChops.add(img, lay), lay, 80, 0.9)
    d = ImageDraw.Draw(img)
    d.rectangle([60, 420, 250, 800], outline=(4, 4, 8), width=16)
    d.line([(155, 420), (155, 800)], fill=(4, 4, 8), width=12)
    # puerta de Itzel (con estrellas), entreabierta al fondo
    d.rectangle([300, 560, 470, piso], fill=(12, 12, 20))
    for (x, y) in ((340, 700), (420, 820), (360, 980)):
        estrella(d, x, y, 14, (50, 52, 40))
    # puerta de la mamá, cerrada, a la derecha (lisa, sin estrellas)
    d.rectangle([820, 330, 1120, piso + 10], fill=(14, 12, 14))
    d.rectangle([845, 360, 1100, piso], fill=(26, 21, 21))
    d.ellipse([865, 800, 900, 835], fill=(70, 62, 46))
    d.rectangle([845, piso - 6, 1100, piso], fill=(5, 5, 7))   # sin luz bajo la puerta de la mamá
    # Canelo de perfil, mirando a la derecha, cabeza baja
    parts = []
    c = capa(parts, CANELA)
    x, y = PERRO["x"], piso
    c.ellipse([x - 260, y - 330, x + 120, y - 130], fill=255)            # cuerpo
    c.ellipse([x + 40, y - 330, x + 220, y - 180], fill=255)             # pecho
    for lx in (x - 220, x - 160, x + 60, x + 130):                       # patas
        c.rounded_rectangle([lx, y - 200, lx + 46, y], 18, fill=255)
    c.ellipse([x + 150, y - 330, x + 330, y - 190], fill=255)            # cabeza baja
    c.polygon([(x + 290, y - 300), (x + 400, y - 260), (x + 395, y - 220), (x + 300, y - 205)], fill=255)   # hocico
    c.polygon([(x - 250, y - 260), (x - 330, y - 330), (x - 350, y - 300), (x - 260, y - 220)], fill=255)   # cola baja
    o = capa(parts, (110, 70, 36))
    o.polygon([(x + 190, y - 320), (x + 240, y - 330), (x + 250, y - 230), (x + 215, y - 210)], fill=255)  # oreja caída
    col = capa(parts, COLLAR)
    col.polygon([(x + 150, y - 300), (x + 175, y - 310), (x + 205, y - 200), (x + 178, y - 195)], fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    # lomo erizado
    eriz = 1.0 if arg == "erizo" else 0.6
    for k in range(24):
        bx = x - 220 + k * 16; by = y - 322 + 0.0006 * (bx - x + 60) ** 2
        d.line([(bx, by + 8), (bx - 6, by - 26 * eriz - 8 * (k % 2))], fill=CANELA, width=7)
    d.ellipse([x + 268, y - 285, x + 284, y - 270], fill=(12, 8, 6))      # ojo
    d.ellipse([x + 386, y - 268, x + 404, y - 250], fill=(10, 8, 8))      # nariz
    mp = mapa_luz(0.33, [(150, 600, 700, 700, 0.6), (x, y - 250, 400, 250, 0.25)])
    img = iluminar(img, mp)
    img = borde(img, u, (-1, -1), (140, 165, 225), 8, 1.3, 3)
    # reflejo del perro en el cemento pulido
    refl = img.crop((x - 360, y - 340, x + 420, y)).transpose(Image.FLIP_TOP_BOTTOM)
    refl = Image.fromarray((np.asarray(refl.filter(ImageFilter.GaussianBlur(6)), np.float32) * 0.3).astype(np.uint8))
    img.paste(ImageChops.add(img.crop((x - 360, y, x + 420, y + 340)), refl), (x - 360, y))
    # primer plano: esquina de la pared y marco de la puerta de la mamá
    m = Image.new("L", (W2, H2), 0); ImageDraw.Draw(m).polygon([(0, 0), (160, 0), (110, H2), (0, H2)], fill=255)
    m2 = Image.new("L", (W2, H2), 0); ImageDraw.Draw(m2).rectangle([1110, 0, W2 + 60, H2], fill=255)
    k = float(mp[y - 270, x + 276])
    return img, dict(capas=[(capa_silueta(m2, (6, 6, 10), (-1, 0), (90, 110, 160), 8, 0.9), 0.4),
                            (capa_silueta(m, (3, 3, 6), (1, 0), (110, 135, 195), 9, 1.1), 0.85)],
                     labio=(x + 330, y - 222), piel=tuple(int(v * k) for v in CANELA))


# =====================================================================
#  6. El celular grabando a Itzel (verde nocturno)
# =====================================================================
CEL_R = (250, 330, 940, 1620)
PANT = (280, 450, 910, 1490)


def _pantalla_itzel(apretados, zoom=1.0):
    k = ("pant", apretados)
    if k not in _LL:
        im, info = _cuarto_itzel(False)
        im, info = itzel(im, 560, 760, 1.0, amb=0.55, focos=[(560, 800, 400, 500, 0.5)], apretados=apretados)
        g = np.asarray(im, np.float32).mean(2, keepdims=True) * 2.3 + 14
        im = Image.fromarray(np.clip(np.concatenate([g * 0.36, g, g * 0.42], 2), 0, 255).astype(np.uint8))
        _LL[k] = (im, info)
    return _LL[k]


def cel_graba(arg=""):
    img = vgrad(W2, H2, (5, 6, 12), (3, 3, 7))
    d = ImageDraw.Draw(img)
    # fondo: el cuarto de Itzel muy desenfocado
    bg = _cuarto_itzel(True)[0].filter(ImageFilter.GaussianBlur(26))
    img = oscurecer(bg, 0.55)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = CEL_R
    d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(10, 10, 12), outline=(50, 52, 60), width=5)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(15, 45, 22))
    img = glow(img, lay, 120, 0.9)
    # mano (izquierda, con la pulsera roja) que sostiene el celular desde abajo
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.polygon([(330, 1500), (560, 1440), (620, 1700), (560, H2 + 40), (200, H2 + 40), (230, 1700)], fill=255)
    for k in range(3):
        md.rounded_rectangle([860, 980 + k * 140, 990, 1090 + k * 140], 40, fill=255)
    md.rounded_rectangle([200, 1100, 300, 1460], 45, fill=255)   # pulgar
    mano = Image.new("RGB", (W2, H2), PIEL_M)
    mano = iluminar(mano, mapa_luz(0.1, [(600, 1100, 450, 450, 0.3)]))
    mano = borde(mano, np.asarray(m, np.float32) / 255, (1, -1), (120, 200, 140), 7, 1.0, 3)
    md2 = ImageDraw.Draw(mano)
    md2.line([(330, 1790), (580, 1740)], fill=PULSERA, width=12)
    mc = a_rgba(mano, m)
    return img, dict(capas=[(mc, 0.35)])


# =====================================================================
#  7. Chat con la tía Rosa (genérico, sin marcas) con el altar desenfocado detrás
# =====================================================================
CHAT = (230, 300, 960, 1700)


def _avatar_huipil(r):
    im = Image.new("RGB", (2 * r, 2 * r), (225, 215, 195)); d = ImageDraw.Draw(im)
    for k in range(5):
        for j in range(5):
            x, y = 10 + k * r * 0.45, 10 + j * r * 0.45
            d.ellipse([x, y, x + r * 0.22, y + r * 0.22], fill=(180, 30, 40) if (k + j) % 2 else (40, 120, 70))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    return im, m


def _chat_capa(estado, puntos=0):
    """El celular con el chat. estado: audio | escribiendo | mensaje."""
    k = ("chat", estado, puntos)
    if k in _LL: return _LL[k]
    x0, y0, x1, y1 = CHAT
    lay = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(10, 10, 12, 255), outline=(50, 52, 60, 255), width=5)
    d.rounded_rectangle([x0 + 20, y0 + 20, x1 - 20, y1 - 20], 52, fill=(14, 20, 22, 255))
    # encabezado: Tía Rosa
    d.rectangle([x0 + 20, y0 + 70, x1 - 20, y0 + 230], fill=(28, 38, 40, 255))
    av, am = _avatar_huipil(52)
    lay.paste(av, (x0 + 60, y0 + 98), am)
    d.text((x0 + 180, y0 + 108), "Tía Rosa", font=font("DejaVuSans-Bold.ttf", 46), fill=(235, 240, 240))
    sub = "en línea" if estado != "escribiendo" else "escribiendo" + "." * (puntos + 1)
    d.text((x0 + 180, y0 + 165), sub, font=font("DejaVuSans.ttf", 32), fill=(120, 210, 160) if estado == "escribiendo" else (150, 160, 160))
    # mensaje enviado: audio de 0:47 con dos palomitas azules
    bx0, by0 = x0 + 200, y0 + 290
    d.rounded_rectangle([bx0, by0, x1 - 50, by0 + 140], 28, fill=(28, 80, 60, 255))
    d.polygon([(bx0 + 40, by0 + 45), (bx0 + 40, by0 + 95), (bx0 + 80, by0 + 70)], fill=(220, 235, 230))
    rr = random.Random(5)
    for k in range(26):
        hgt = rr.uniform(8, 44)
        d.line([(bx0 + 110 + k * 13, by0 + 70 - hgt / 2), (bx0 + 110 + k * 13, by0 + 70 + hgt / 2)], fill=(170, 220, 200), width=6)
    d.text((bx0 + 40, by0 + 102), "0:47", font=font("DejaVuSans.ttf", 26), fill=(190, 220, 210))
    for dx in (0, 16):
        d.line([(x1 - 120 + dx, by0 + 117), (x1 - 110 + dx, by0 + 127), (x1 - 92 + dx, by0 + 105)], fill=(80, 170, 255), width=5)
    d.text((x0 + 260, by0 + 160), "ayer 4:31", font=font("DejaVuSans.ttf", 26), fill=(110, 120, 120))
    d.rounded_rectangle([x0 + 50, y1 - 150, x1 - 160, y1 - 60], 45, fill=(34, 40, 44, 255))
    d.text((x0 + 90, y1 - 122), "Mensaje", font=font("DejaVuSans.ttf", 34), fill=(110, 120, 120))
    d.ellipse([x1 - 140, y1 - 150, x1 - 50, y1 - 60], fill=(30, 130, 90, 255))
    if estado == "mensaje":
        ty = by0 + 230
        d.rounded_rectangle([x0 + 50, ty, x1 - 170, ty + 250], 28, fill=(40, 46, 50, 255))
        f = font("DejaVuSans.ttf", 34)
        for i, ln in enumerate(("Es la oración que", "tu abuela usaba para", "sacar lo que se mete…")):
            d.text((x0 + 80, ty + 30 + i * 62), ln, font=f, fill=(235, 238, 240))
        d.text((x1 - 290, ty + 205), "hoy 4:15", font=font("DejaVuSans.ttf", 24), fill=(130, 140, 140))
    _LL[k] = lay
    return lay


def chat_tia(arg=""):
    bg = altar()[0]
    bg = oscurecer(bg, 0.6)
    estado = arg or "audio"
    return bg, dict(capas=[(_chat_capa(estado), 0.3)], estado=estado)


# =====================================================================
#  8. Itzel dormida de cerca; detrás, la silueta translúcida de la abuela
# =====================================================================
def abuela_sombra(arg=""):
    # fondo (se desenfoca con dof): cuarto oscuro + la abuela translúcida con rebozo
    img = vgrad(W2, H2, (8, 8, 16), (4, 4, 9))
    gl = Image.new("RGB", (W2, H2), 0); gd = ImageDraw.Draw(gl)
    gd.ellipse([340, 120, 860, 560], fill=(150, 120, 95))                         # cabeza/trenza
    gd.ellipse([400, 60, 800, 260], fill=(175, 175, 185))                         # trenza blanca enrollada
    gd.polygon([(240, 520), (960, 520), (1120, H2), (80, H2)], fill=(130, 30, 50))  # rebozo sobre los hombros
    for k in range(9):
        gd.line([(260 + k * 80, 540), (140 + k * 110, H2)], fill=(80, 30, 90), width=26)
    gl = gl.filter(ImageFilter.GaussianBlur(28))
    img = ImageChops.add(img, oscurecer(gl, 0.55))
    img = glow(img, gl, 120, 0.35)
    # Itzel en primer plano (capa nítida)
    cap = Image.new("RGB", (W2, H2), (0, 0, 0))
    cap, info = itzel(cap, 594, 820, 1.55, luz=(1, -1), amb=0.35, focos=[(594, 760, 420, 520, 0.55), (594, 300, 600, 500, 0.4)], rim=(210, 160, 120))
    m = Image.new("L", (W2, H2), 0)
    a = np.asarray(cap, np.float32).max(2) > 2
    m = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    mano = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    md = ImageDraw.Draw(mano)   # mano de la abuela (translúcida, cálida) que baja a la cabeza
    md.ellipse([480, 330, 720, 470], fill=(190, 150, 120, 120))
    for k in range(4):
        md.rounded_rectangle([490 + k * 56, 400, 534 + k * 56, 560 - abs(k - 1.5) * 20], 22, fill=(190, 150, 120, 110))
    md.polygon([(520, 330), (690, 330), (760, 120), (560, 80)], fill=(140, 40, 60, 90))   # manga del rebozo
    mano = mano.filter(ImageFilter.GaussianBlur(6))
    return img, dict(capas=[(a_rgba(cap, m), 0.25)], info=info, mano=mano, cap_m=m, cap=cap)


# =====================================================================
#  9. Cerradura: Lucía cierra su cuarto con llave
# =====================================================================
CERR = (600, 820)


def _llave(tam=1.0, col=(120, 110, 95)):
    w, h = int(520 * tam), int(200 * tam)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    t = tam
    d.ellipse([0, 20 * t, 160 * t, 180 * t], fill=col + (255,))
    d.ellipse([45 * t, 65 * t, 115 * t, 135 * t], fill=(0, 0, 0, 0))
    d.rectangle([150 * t, 88 * t, 470 * t, 112 * t], fill=col + (255,))
    d.rectangle([400 * t, 112 * t, 430 * t, 165 * t], fill=col + (255,))
    d.rectangle([440 * t, 112 * t, 470 * t, 150 * t], fill=col + (255,))
    d.line([(10 * t, 70 * t), (60 * t, 30 * t)], fill=(200, 190, 170, 255), width=max(2, int(5 * t)))
    return im


def cerradura(arg=""):
    img = vgrad(W2, H2, (10, 9, 12), (5, 5, 8))
    d = ImageDraw.Draw(img)
    d.rectangle([150, 0, 1050, H2], fill=(26, 20, 18))      # la puerta del cuarto de Lucía (madera lisa)
    for (a, b, c, e) in ((210, 80, 990, 560), (210, 1100, 990, 2050)):
        d.rectangle([a, b, c, e], outline=(16, 12, 11), width=16)
    cx, cy = CERR
    d.rounded_rectangle([cx - 90, cy - 170, cx + 90, cy + 220], 30, fill=(60, 54, 44))
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(20, 18, 16))
    d.rectangle([cx - 12, cy, cx + 12, cy + 70], fill=(20, 18, 16))
    d.ellipse([cx - 65, cy + 110, cx + 65, cy + 200], fill=(90, 80, 60))
    img = iluminar(img, mapa_luz(0.3, [(cx, cy, 380, 420, 0.8)]))
    # rendija de luz fría a la derecha (la puerta todavía no cierra del todo)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([1050, 0, 1062, H2], fill=(120, 140, 190))
    img = glow(ImageChops.add(img, lay), lay, 30, 0.8)
    return img, dict()


def _mano_llave(q):
    """Mano (dorso, con la pulsera roja en la muñeca izquierda) que gira la llave metida en la cerradura."""
    k = ("mano_llave", round(q * 8) / 8)
    if k in _LL: return _LL[k]
    w, h = 760, 520
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # llave: el arco de la llave visto de lado; al girar se aplasta (gira sobre su eje)
    kx, ky = 560, 260
    sq = max(0.18, abs(math.cos(q * math.pi / 2)))
    d.rectangle([kx - 10, ky - 14, w - 10, ky + 14], fill=(125, 115, 98, 255))
    d.ellipse([kx - 150, ky - 90 * sq, kx + 10, ky + 90 * sq], fill=(125, 115, 98, 255))
    d.ellipse([kx - 105, ky - 35 * sq, kx - 35, ky + 35 * sq], fill=(0, 0, 0, 0))
    # dedos que pellizcan el arco y la mano que sube del borde izquierdo
    ang = -25 * q
    hand = Image.new("RGBA", (w, h), (0, 0, 0, 0)); hd = ImageDraw.Draw(hand)
    hd.polygon([(0, 210), (330, 150), (470, 190), (480, 330), (330, 370), (0, 420)], fill=PIEL_M + (255,))
    hd.rounded_rectangle([380, 150, 560, 225], 36, fill=PIEL_M + (255,), outline=(90, 66, 56, 255), width=3)  # índice
    hd.rounded_rectangle([370, 290, 540, 360], 34, fill=PIEL_M + (255,), outline=(90, 66, 56, 255), width=3)  # pulgar
    hd.line([(110, 190), (130, 420)], fill=PULSERA + (255,), width=18)
    hand = hand.rotate(ang, center=(470, 260), resample=Image.BICUBIC)
    im.alpha_composite(hand)
    a = np.asarray(im, np.float32); a[..., :3] *= 0.55
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    _LL[k] = im
    return im


# =====================================================================
#  10. La mano con la pulsera roja y la llave, temblando
# =====================================================================
def llave_mano(arg=""):
    # fondo: puerta de Itzel con estrellas + resplandor rojo del reloj 4:15 (se desenfoca con dof)
    img = vgrad(W2, H2, (8, 7, 12), (4, 4, 8))
    d = ImageDraw.Draw(img)
    d.rectangle([120, 150, 820, H2], fill=(18, 16, 26))
    for (x, y, r) in ((300, 500, 40), (520, 700, 30), (360, 980, 46), (640, 1150, 34), (260, 1400, 30)):
        estrella(d, x, y, r, (80, 80, 56))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).text((930, 760), "4:15", font=font("DejaVuSansMono-Bold.ttf", 150), fill=(255, 30, 25), anchor="mm")
    img = glow(ImageChops.add(img, lay), lay, 60, 1.2)
    img = iluminar(img, mapa_luz(0.6, [(930, 760, 500, 600, 0.6)]))
    # mano en primer plano (capa): palma hacia arriba, dedos un poco cerrados, la llave atravesada
    parts = []
    hm = capa(parts, PIEL_M)
    hm.polygon([(-80, 1700), (120, 1450), (380, 1240), (520, 1220), (560, 1400), (300, 1600), (60, 1950), (-80, 1950)], fill=255)  # antebrazo
    hm.ellipse([380, 960, 800, 1310], fill=255)                                   # palma
    for k in range(4):                                                             # dedos, curvos hacia arriba
        a0 = -1.15 + k * 0.32
        x0_, y0_ = 600 + 230 * math.cos(a0), 1110 + 230 * math.sin(a0)
        x1_, y1_ = 600 + 400 * math.cos(a0 - 0.15), 1110 + 400 * math.sin(a0 - 0.15)
        hm.line([(x0_, y0_), (x1_, y1_)], fill=255, width=78)
        hm.ellipse([x1_ - 39, y1_ - 39, x1_ + 39, y1_ + 39], fill=255)
    hm.line([(420, 1150), (300, 960), (330, 860)], fill=255, width=86, joint="curve")   # pulgar
    hm.ellipse([288, 818, 372, 902], fill=255)
    cam = Image.new("RGB", (W2, H2), (0, 0, 0))
    cam, u = rellenar(cam, parts)
    d2 = ImageDraw.Draw(cam)
    for (a_, b_) in (((420, 1060), (760, 1010)), ((430, 1160), (740, 1180))):        # líneas de la palma
        d2.line([a_, b_], fill=(100, 72, 62), width=5)
    k = _llave(1.25, (205, 190, 160)).rotate(28, resample=Image.BICUBIC, expand=True)
    ks = Image.new("RGBA", k.size, (0, 0, 0, 0)); ks.paste((20, 14, 12), (0, 0), k.getchannel("A"))
    cam.paste((20, 14, 12), (322, 894), ks.getchannel("A").filter(ImageFilter.MaxFilter(5)))
    cam.paste(k, (330, 880), k)
    d2.line([(220, 1420), (390, 1300)], fill=PULSERA, width=22)                        # pulsera roja
    cam = iluminar(cam, mapa_luz(0.32, [(900, 700, 600, 700, 0.6)]))
    cam = borde(cam, u, (1, -1), (230, 90, 80), 8, 1.2, 3)
    m = Image.fromarray((np.maximum(u, (np.asarray(cam, np.float32).max(2) > 3)) * 255).astype(np.uint8))
    mano = a_rgba(cam, m)
    return img, dict(capas=[(mano, 0.4)], mano=mano)


# =====================================================================
#  11. Itzel de frente, serena; en el vidrio de la ventana, el reflejo de la mamá
# =====================================================================
VENT_F = (740, 420, 1160, 1120)
REFLEJO = (955, 830)


def itzel_frente(arg=""):
    img = vgrad(W2, H2, (6, 8, 18), (4, 4, 9))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = VENT_F
    d.rectangle([x0, y0, x1, y1], fill=(14, 18, 34))      # vidrio oscuro
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([1040, 420, 1110, 490], fill=(170, 185, 220))
    img = glow(ImageChops.add(img, lay), lay, 40, 0.8)
    d = ImageDraw.Draw(img)
    d.line([(x0 + 40, y1 - 40), (x1 - 30, y0 + 60)], fill=(30, 36, 58), width=10)   # brillo diagonal del vidrio
    d.rectangle([x0, y0, x1, y1], outline=(3, 3, 7), width=20)
    d.line([(x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)], fill=(3, 3, 7), width=14)
    d.rounded_rectangle([80, 900, 900, 1300], 60, fill=(9, 9, 16))   # cabecera
    d.rectangle([0, 1300, W2, H2], fill=(16, 18, 32))
    img, info = itzel(img, 470, 800, 1.15, luz=(1, -1), amb=0.32, focos=[(560, 760, 420, 520, 0.5), (1075, 455, 500, 600, 0.5)])
    # reflejo de Lucía (pelo suelto, ojos abiertos de más) — se dibuja aparte y aparece con la animación
    rf = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); rd = ImageDraw.Draw(rf)
    rx, ry = REFLEJO
    rd.polygon([(rx - 95, ry - 70), (rx - 130, ry + 220), (rx + 130, ry + 220), (rx + 95, ry - 70)], fill=(10, 10, 16, 200))
    rd.ellipse([rx - 85, ry - 120, rx + 85, ry + 110], fill=(70, 66, 80, 150))
    rd.chord([rx - 92, ry - 130, rx + 92, ry + 40], 180, 360, fill=(10, 10, 16, 210))
    for sd in (-1, 1):
        ex, ey = rx + sd * 36, ry - 8
        rd.ellipse([ex - 26, ey - 18, ex + 26, ey + 18], fill=(215, 220, 235, 230))
        rd.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=(5, 5, 8, 255))
    rd.line([(rx - 22, ry + 66), (rx + 22, ry + 66)], fill=(30, 20, 26, 200), width=5)
    rf = rf.filter(ImageFilter.GaussianBlur(2.2))
    # recorta el reflejo al vidrio
    mk = Image.new("L", (W2, H2), 0); ImageDraw.Draw(mk).rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=255)
    rf.putalpha(ImageChops.multiply(rf.getchannel("A"), mk))
    # primer plano: cortina a la derecha y orilla de la cobija
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.polygon([(1100, 0), (W2 + 80, 0), (W2 + 80, H2), (1060, H2), (1120, 1000)], fill=255)
    md.polygon([(-60, 1820), (W2 + 60, 1760), (W2 + 60, H2 + 60), (-60, H2 + 60)], fill=255)
    return img, dict(info=info, reflejo=rf, capas=[(capa_silueta(m, (5, 5, 10), (-1, -1), (110, 135, 200), 9, 1.0), 0.75)])


ESCENAS = {"itzel_reza": itzel_reza, "altar": altar, "manos_rebozo": manos_rebozo, "mama_umbral": mama_umbral,
           "perro_pasillo": perro_pasillo, "cel_graba": cel_graba, "chat_tia": chat_tia, "abuela_sombra": abuela_sombra,
           "cerradura": cerradura, "llave_mano": llave_mano, "itzel_frente": itzel_frente}

FOCO = {"itzel_reza": (560, 740), "altar": (594, 800), "manos_rebozo": (594, 800), "mama_umbral": (595, 1560),
        "perro_pasillo": (700, 950), "cel_graba": (594, 860), "chat_tia": (594, 980), "abuela_sombra": (594, 760),
        "cerradura": (600, 820), "llave_mano": (560, 1000), "itzel_frente": (800, 760)}


# =====================================================================
#  Animación
# =====================================================================
def _sumar(im, fn):
    a = np.asarray(im, np.float32).copy(); fn(a)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    esc, _, arg = nombre.partition(":")
    if esc == "itzel_reza":
        im = base.copy(); d = ImageDraw.Draw(im)
        boca_rezo(d, extra["info"], tt)
        return im
    if esc == "altar":
        k = 0.88 + 0.12 * math.sin(tt * 7.3) * math.sin(tt * 2.9)    # la luz de las veladoras respira y tiembla
        def fx(a):
            a *= k
            for i, (x, y, h) in enumerate(extra["velas"]):
                llama(a, x, y - 4, h, tt, seed=i * 1.7, k=0.9)
        im = _sumar(base, fx)
        d = ImageDraw.Draw(im)
        for i, (x, y, h) in enumerate(extra["velas"][:4]):
            humo(d, x, y - h * 1.2, tt, seed=i, alto=260 + 60 * (i % 2), col=(48, 44, 52))
        return im
    if esc == "manos_rebozo":
        ap = 0.5 + 0.5 * math.sin(tt * 2.2)          # aprieta y afloja el rebozo
        q = round(ap * 4) / 4
        key = ("manos", q)
        if key not in _LL: _LL[key] = _rebozo_manos(q)
        extra["capas"] = [(_LL[key], 0.35)]
        return base
    if esc == "mama_umbral":
        im = base.copy()
        k = 1 + 0.06 * math.sin(tt * 2 * math.pi / 3.1)   # respira: el contraluz sube y baja
        return _sumar(im, lambda a: a.__imul__(k))
    if esc == "perro_pasillo":
        im = base.copy(); d = ImageDraw.Draw(im)
        lx, ly = extra["labio"]
        g = 0.5 + 0.5 * math.sin(tt * 3.0)
        ab = (6 + 12 * g) * (1.4 if arg == "erizo" else 1.0)     # el labio se levanta: enseña los dientes
        d.polygon([(lx - 10, ly), (lx + 70, ly - 6), (lx + 66, ly + ab), (lx - 6, ly + ab * 0.6)], fill=(20, 10, 10))
        for t in range(4):
            d.polygon([(lx + 8 + t * 16, ly - 2), (lx + 18 + t * 16, ly - 2), (lx + 13 + t * 16, ly + 10 + 4 * g)], fill=(215, 210, 195))
        d.line([(lx - 10, ly - 2), (lx + 70, ly - 8)], fill=extra["piel"], width=8)
        # temblor del gruñido (el cuerpo vibra un poco)
        if arg == "erizo":
            sh = int(2 * math.sin(tt * 60))
            im = ImageChops.offset(im, 0, sh)
        return im
    if esc == "cel_graba":
        im = base.copy()
        aprieta = arg == "paso" and ts > h0 + hd * 0.45
        pant, pinfo = _pantalla_itzel(aprieta)
        x0, y0, x1, y1 = PANT
        w, h = x1 - x0, y1 - y0
        z = 1.0
        if arg == "paso": z = 1.0 + 0.28 * _ease((ts - h0 - hd * 0.1) / 0.35)   # la cámara da un paso hacia ella
        cw, ch = 1188 / z * 0.92, 1188 / z * 0.92 * h / w
        cx, cy = 560, 900 - 60 * (z - 1)
        crop = pant.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((w, h), Image.BILINEAR)
        d2 = ImageDraw.Draw(crop)
        # boca que reza (en la pantalla), más rápido después del paso
        sc = w / cw
        bx, by = pinfo["boca"]; bi = dict(pinfo); bi["boca"] = ((bx - (cx - cw / 2)) * sc, (by - (cy - ch / 2)) * sc); bi["s"] = sc
        g = lambda c: (int(c[0] * 0.3), int(sum(c) / 3 * 2.0), int(c[0] * 0.35))
        bi["piel"], bi["labio"], bi["oscuro"] = g(pinfo["piel"]), g(pinfo["labio"]), (6, 20, 8)
        boca_rezo(d2, bi, tt, fuerza=1.4 if aprieta else 1.0, rapido=1.8 if aprieta else 1.0)
        if int(tt * 2) % 2 == 0: d2.ellipse([40, 40, 80, 80], fill=(240, 30, 30))
        d2.text((96, 36), f"REC 00:{12 + int(ts):02d}", font=font("DejaVuSansMono-Bold.ttf", 40), fill=(240, 240, 240))
        d2.text((w - 40, 36), "4:15", font=font("DejaVuSansMono-Bold.ttf", 40), fill=(240, 240, 240), anchor="ra")
        for (a, b, c, e) in ((30, 110, 110, 110), (30, 110, 30, 190), (w - 30, 110, w - 110, 110), (w - 30, 110, w - 30, 190)):
            d2.line([(a, b), (c, e)], fill=(230, 240, 230), width=4)
        im.paste(crop, (x0, y0))
        ImageDraw.Draw(im).ellipse([(x0 + x1) // 2 - 50, y1 + 20, (x0 + x1) // 2 + 50, y1 + 120], outline=(230, 230, 230), width=6, fill=(200, 30, 30))
        return im
    if esc == "chat_tia":
        if extra["estado"] == "escribiendo":
            extra["capas"] = [(_chat_capa("escribiendo", int(tt * 3) % 3), 0.3)]
        def fx(a):   # la veladora del fondo sigue viva
            for i, (x, y, h) in enumerate(VELAS):
                llama(a, x, y - 4, h, tt, seed=i * 1.7, k=0.5)
        return _sumar(base, fx)
    if esc == "abuela_sombra":
        im = base.copy()
        if arg == "mano":   # la mano de la abuela baja hasta la cabeza de Itzel
            q = _ease(p / 0.7)
            mn = extra["mano"]
            fr = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            fr.paste(mn, (0, int(-260 + 300 * q)))
            im = Image.alpha_composite(im.convert("RGBA"), fr).convert("RGB")
        k = 1 + 0.12 * math.sin(tt * 1.7)
        im = _sumar(im, lambda a: a.__imul__(k))
        # boca de Itzel rezando (en su capa)
        key = ("abu_cap", int(tt * 12) % 12)
        if key not in _LL:
            cap = extra["cap"].copy(); d = ImageDraw.Draw(cap)
            boca_rezo(d, extra["info"], (int(tt * 12) % 12) / 12 * 3.2)
            _LL[key] = a_rgba(cap, extra["cap_m"])
        extra["capas"] = [(_LL[key], 0.25)]
        return im
    if esc == "cerradura":
        im = base.copy()
        cx, cy = CERR
        q = _ease((ts - 0.5) / 0.5)
        mk = _mano_llave(q)
        dx = 0 if p < 0.72 else int(-1100 * _ease((p - 0.72) / 0.25))   # se lleva la llave para esconderla
        if p >= 0.72:
            mk = _mano_llave(1.0)
        im.paste(mk, (cx - 750 + dx, cy - 260), mk)
        return im
    if esc == "llave_mano":
        mn = extra["mano"]
        j = 6 + 10 * (1 if "boom" in flags and ts < 0.6 else 0)
        dx, dy = int(j * math.sin(tt * 47)), int(j * 0.7 * math.sin(tt * 39 + 1))
        fr = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); fr.paste(mn, (dx, dy))
        extra["capas"] = [(fr, 0.4)]
        k = 1 + 0.1 * math.sin(tt * math.pi)   # parpadeo de los dos puntos del reloj
        return _sumar(base, lambda a: a.__imul__(k))
    if esc == "itzel_frente":
        im = base.copy(); d = ImageDraw.Draw(im)
        hablando = arg == "reflejo" and h0 <= ts <= h0 + hd
        if hablando:   # habla sin abrir los ojos
            boca_rezo(d, extra["info"], tt, fuerza=0.8, rapido=1.2)
        elif arg != "reflejo":
            boca_rezo(d, extra["info"], tt, fuerza=0.5)
        if arg == "reflejo":
            q = _ease((ts - h0 - hd * 0.35) / 0.8)
            if q > 0:
                rf = extra["reflejo"]
                a = rf.getchannel("A").point(lambda v: int(v * q))
                im.paste(rf.convert("RGB"), (0, 0), a)
        return im
    return base


# =====================================================================
#  Sonidos propios
# =====================================================================
def _bp(x, SR, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))


def _murmullo(SR, rng, dur, f0=215, voz=0.35, sil=0.15, amp=0.3, seed=0):
    """Rezo susurrado ininteligible: sílabas con formantes al azar (no son palabras), ritmo de letanía."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); y = np.zeros(n)
    vocales = [(700, 1200), (400, 2000), (300, 2300), (500, 900), (350, 800)]
    t = 0.05
    while t < dur - 0.2:
        L = int(r.uniform(0.11, sil + 0.11) * SR)
        i0 = int(t * SR)
        if i0 + L >= n: break
        f1, f2 = vocales[r.integers(len(vocales))]
        tk = np.arange(L) / SR
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.03 * np.sin(2 * np.pi * 5 * tk)) * np.ones(L)) / SR
        src = r.normal(0, 1, L) * (1 - voz) + voz * np.sign(np.sin(ph)) * 0.6
        s = _bp(src, SR, f1 * 0.7, f1 * 1.3) + 0.6 * _bp(src, SR, f2 * 0.8, f2 * 1.2) + 0.15 * _bp(r.normal(0, 1, L), SR, 3000, 6000)
        env = np.sin(np.pi * np.arange(L) / L) ** 1.5
        y[i0:i0 + L] += s * env
        t += L / SR + (r.uniform(0.35, 0.6) if r.random() < 0.12 else r.uniform(0.0, 0.04))
    y /= np.abs(y).max() + 1e-9
    # eco de cuarto
    for dl, g in ((0.09, 0.35), (0.17, 0.22), (0.29, 0.12)):
        k = int(dl * SR); y[k:] += g * y[:-k]
    y /= np.abs(y).max() + 1e-9
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.25 * SR))
    return y * fade * amp


def s_rezo(SR, rng, dur): return _murmullo(SR, rng, dur, amp=0.32, seed=1)
def s_rezo_lejos(SR, rng, dur): return _bp(_murmullo(SR, rng, dur, amp=0.25, seed=4), SR, 200, 2500)


def s_rezo_fuerte(SR, rng, dur):
    """Rezo que sube de golpe a mitad del segmento (cuando la mamá da el paso)."""
    y = _murmullo(SR, rng, dur, f0=240, voz=0.5, sil=0.08, amp=0.3, seed=2)
    n = len(y); t = np.arange(n) / SR
    g = 0.5 + 1.6 / (1 + np.exp(-(t - dur * 0.45) * 14))
    return y * g


def s_rosario(SR, rng, dur):
    """Rosario lejano en el velorio: varias voces murmurando + viento."""
    y = sum(_murmullo(SR, rng, dur, f0=f, voz=0.5, amp=0.18, seed=s) for f, s in ((150, 7), (190, 8), (230, 9)))
    y = _bp(y, SR, 150, 1800)
    n = len(y); t = np.arange(n) / SR
    v = _bp(rng.normal(0, 1, n), SR, 200, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t)) * 0.05
    return y + v


def s_chispa(SR, rng, dur):
    """Veladoras chisporroteando."""
    n = int(dur * SR); y = np.zeros(n)
    for _ in range(int(dur * 6)):
        i = rng.integers(0, n - 2000); L = int(rng.uniform(0.003, 0.012) * SR)
        y[i:i + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.1, 0.4)
    return _bp(y, SR, 1500, 9000) * 0.6


def s_tic(SR, rng, dur):
    n = int(dur * SR); y = np.zeros(n)
    for k in range(int(dur) + 1):
        i = int((0.05 + k) * SR); L = int(0.03 * SR)
        if i + L < n:
            t = np.arange(L) / SR
            y[i:i + L] += np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 300) * (0.35 if k % 2 else 0.25)
    return y


def s_grunido(SR, rng, dur):
    """Gruñido bajo y continuo de perro (ronco, con respiración)."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = 95 + 12 * np.sin(2 * np.pi * 0.7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    pul = np.abs(np.sin(ph)) ** 6
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 27 * t + rng.normal(0, 0.3, n).cumsum() * 0.001)
    ruido = _bp(rng.normal(0, 1, n), SR, 120, 900)
    y = _bp(pul * am + 0.25 * ruido, SR, 60, 1400)
    resp = np.clip(np.sin(2 * np.pi * t / 2.4), 0.1, 1)        # tomas de aire
    y *= resp
    y /= np.abs(y).max() + 1e-9
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.2 * SR))
    return y * fade * 0.45


def s_bip(SR, rng, dur):
    t = np.arange(int(0.18 * SR)) / SR
    return np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 18) * 0.35


def s_notif(SR, rng, dur):
    """Notificación genérica: dos tonos suaves."""
    y = np.zeros(int(0.6 * SR))
    for k, f in enumerate((880, 1320)):
        i = int(k * 0.11 * SR); t = np.arange(int(0.4 * SR)) / SR
        y[i:i + len(t)] += np.sin(2 * np.pi * f * t) * np.exp(-t * 9) * 0.35
    return y


def s_tecleo(SR, rng, dur):
    n = int(dur * SR); y = np.zeros(n); t = 0.2
    while t < dur - 0.2:
        i = int(t * SR); L = int(0.02 * SR)
        y[i:i + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 5)) * 0.18
        t += rng.uniform(0.08, 0.22)
    return _bp(y, SR, 1500, 8000)


def s_cerrojo(SR, rng, dur):
    """Llave que gira en la cerradura: roce metálico + clac."""
    a = int(0.45 * SR); t = np.arange(a) / SR
    roce = _bp(rng.normal(0, 1, a), SR, 2000, 7000) * 0.12 * np.sin(np.pi * t / 0.45)
    L = int(0.12 * SR); tk = np.arange(L) / SR
    clac = (np.sin(2 * np.pi * 900 * tk) + 0.6 * np.sin(2 * np.pi * 2300 * tk)) * np.exp(-tk * 60) * 0.6
    clac += _bp(rng.normal(0, 1, L), SR, 800, 5000) * np.exp(-tk * 80) * 0.6
    return np.concatenate([roce, clac, np.zeros(int(0.2 * SR))])


def s_llave(SR, rng, dur):
    """Llaves que tintinean en una mano que tiembla."""
    n = int(dur * SR); y = np.zeros(n); t = 0.05
    while t < dur - 0.3:
        i = int(t * SR); L = int(0.25 * SR); tk = np.arange(L) / SR
        if i + L >= n: break
        f = rng.uniform(3000, 6500)
        y[i:i + L] += (np.sin(2 * np.pi * f * tk) + 0.5 * np.sin(2 * np.pi * f * 1.48 * tk)) * np.exp(-tk * rng.uniform(25, 45)) * rng.uniform(0.08, 0.22)
        t += rng.uniform(0.05, 0.16)
    return y


SONIDOS = {"rezo": s_rezo, "rezo_fuerte": s_rezo_fuerte, "rezo_lejos": s_rezo_lejos, "rosario": s_rosario, "chispa": s_chispa,
           "tic": s_tic, "grunido": s_grunido, "bip": s_bip, "notif": s_notif, "tecleo": s_tecleo, "cerrojo": s_cerrojo, "llave": s_llave}
