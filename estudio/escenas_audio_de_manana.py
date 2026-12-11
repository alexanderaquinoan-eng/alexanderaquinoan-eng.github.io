"""Escenas, animación y sonidos de "Audio de mañana" (módulo propio; no toca escenas.py ni render.py).

Personajes (siempre iguales):
  Daniela (narra): pelo negro lacio en cola baja, sudadera verde olivo con capucha, uñas cortas negras,
                   cara iluminada desde abajo por el celular.
  Tomás:           pelo castaño corto despeinado, chamarra de mezclilla con cuello de borrega,
                   casco negro con calcomanía de rayo rojo en el lado izquierdo; moto pequeña roja.
Fechas: hoy 10 dic. Audio 1 = "11 DIC", audio 2 = "12 DIC", audio 3 (pasado mañana) = "14 DIC".

Patrón de "sujeto en capa": las escenas devuelven el fondo como imagen base y al sujeto (celular, cara...)
como capa de paralaje; `animar()` regenera esa capa cada cuadro (extra["capas"]) para que lo animado
también tenga profundidad y `dof` desenfoque solo el fondo.

Además, al importarse, envuelve voz.sintetizar para pasar las voces de los audios (personajes en
FILTROS_VOZ) por un filtro de bocina de celular. Solo afecta a este proceso de render.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import escenas as S
import voz as V

W2, H2 = S.W2, S.H2
FB, FR = "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"
ROJO = (235, 40, 40)
VERDE = (52, 150, 118)        # verde apagado genérico (sin marca)
OLIVO = (58, 64, 36)
MEZCLILLA = (44, 60, 92)
BORREGA = (175, 165, 145)
PELO_D = (7, 7, 9)
PELO_T = (70, 48, 32)
PIEL_D = (150, 116, 98)
PIEL_T = (160, 122, 100)


def f(size, bold=True): return S.font(FB if bold else FR, size)
def rgba(): return Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
def _ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def humo(img, seed=3, col=(28, 32, 48), umbral=95, k=0.55):
    sm = S.noise_layer(W2, H2, 140, 60, seed).point(lambda v: int(max(0, v - umbral) * k * 2))
    return Image.composite(Image.new("RGB", (W2, H2), col), img, sm)


def halo(img, box, color, radio, fuerza=1.0, elipse=True):
    lay = Image.new("RGB", (W2, H2), 0); d = ImageDraw.Draw(lay)
    (d.ellipse if elipse else d.rectangle)(box, fill=color)
    return S.glow(img, lay, radio, fuerza)


def halo_rgba(capa_, box, color, radio, alpha=90):
    """Resplandor semitransparente dentro de una capa RGBA (luz de pantalla que derrama)."""
    m = Image.new("L", (W2, H2), 0); ImageDraw.Draw(m).ellipse(box, fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(radio))
    g = Image.new("RGBA", (W2, H2), color + (0,)); g.putalpha(m)
    out = Image.alpha_composite(g, capa_)
    return out


def a_rgba(img, mask):
    o = img.convert("RGBA"); o.putalpha(mask); return o


def ondas(n, seed):
    r = random.Random(seed)
    return [0.25 + 0.75 * abs(math.sin(i * 0.7 + r.random() * 2)) * r.uniform(0.5, 1.0) for i in range(n)]


# ---------------------------------------------------------------- celular genérico
TEL = (190, 330, 998, 2190)       # cuerpo del celular en el lienzo (sale por abajo, lo sostiene la mano)
SCR = (TEL[0] + 18, TEL[1] + 18)  # origen de la pantalla
SW, SH = TEL[2] - TEL[0] - 36, TEL[3] - TEL[1] - 36


def cuerpo_tel(pantalla):
    lay = rgba(); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = TEL
    d.rounded_rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], 78, fill=(70, 76, 90, 255))
    d.rounded_rectangle([x0, y0, x1, y1], 74, fill=(9, 9, 12, 255))
    m = Image.new("L", pantalla.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 1, SH - 1], 58, fill=255)
    lay.paste(pantalla, SCR, m)
    d.rounded_rectangle([SCR[0] + SW // 2 - 70, SCR[1] + 14, SCR[0] + SW // 2 + 70, SCR[1] + 46], 16, fill=(4, 4, 6, 255))
    return lay


def mano_tel(sueter=OLIVO, unas=(12, 12, 14)):
    """Manos de Daniela sosteniendo el celular desde abajo (pulgar izq., dedos a la derecha). Capa cercana."""
    lay = rgba(); parts = []
    m = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(m)
    d.polygon([(0, H2), (0, 1880), (130, 1800), (250, 1860), (310, H2)], fill=255)              # palma izq
    d.line([(150, 1880), (262, 1730)], fill=255, width=80)                                        # pulgar izq sobre el borde
    d.ellipse([222, 1690, 302, 1770], fill=255)
    d.polygon([(1188, 1660), (1060, 1700), (1040, H2), (1188, H2)], fill=255)                     # palma der
    for k in range(3):
        d.rounded_rectangle([968, 1700 + k * 100, 1080, 1786 + k * 100], 40, fill=255)            # dedos que asoman
    piel = Image.new("RGBA", (W2, H2), PIEL_D + (255,)); piel.putalpha(m)
    lay = Image.alpha_composite(lay, piel)
    d = ImageDraw.Draw(lay)
    d.ellipse([240, 1700, 286, 1740], fill=unas + (255,))
    for k in range(3):
        d.rounded_rectangle([968, 1714 + k * 100, 998, 1772 + k * 100], 12, fill=unas + (255,))
    d.polygon([(0, 1960), (170, 1900), (300, H2), (0, H2)], fill=sueter + (255,))                       # puño de la sudadera
    d.polygon([(1188, 1880), (1040, 1930), (1010, H2), (1188, H2)], fill=sueter + (255,))
    # luz de la pantalla en el borde de los dedos
    a = np.asarray(lay).astype(np.float32)
    al = a[..., 3] / 255
    sh = np.zeros_like(al); sh[:-8] = al[8:]
    rim = np.clip(al - sh, 0, 1)
    a[..., :3] = a[..., :3] * 0.45 + rim[..., None] * np.array([120, 150, 200])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def fondo_cuarto(seed=5):
    """Cuarto a oscuras detrás del celular (cobija, cabecera), para desenfocar con dof."""
    img = S.vgrad(W2, H2, (7, 9, 16), (3, 4, 7))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W2, 520], fill=(5, 6, 10))
    d.polygon([(0, 1300), (400, 1180), (900, 1260), (1188, 1150), (1188, H2), (0, H2)], fill=(14, 16, 26))
    d.polygon([(0, 1600), (500, 1450), (1188, 1580), (1188, H2), (0, H2)], fill=(18, 21, 34))
    img = humo(img, seed, (22, 26, 40), 110, 0.4)
    img = halo(img, [250, 600, 940, 1800], (26, 34, 56), 220, 1.0)
    return img


# --- pantalla de chat
def _chip(d, cx, y, txt, col_bg, col_tx, size=30):
    w = f(size).getlength(txt)
    d.rounded_rectangle([cx - w / 2 - 22, y, cx + w / 2 + 22, y + size + 22], 16, fill=col_bg)
    d.text((cx, y + (size + 22) / 2), txt, font=f(size), fill=col_tx, anchor="mm")


def _avatar(d, cx, cy, r, casco=True):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 70, 86))
    if casco:   # foto de perfil: Tomás con el casco negro y el rayo rojo
        d.ellipse([cx - r * 0.62, cy - r * 0.55, cx + r * 0.62, cy + r * 0.55], fill=(14, 14, 18))
        d.rectangle([cx - r * 0.6, cy - r * 0.05, cx + r * 0.6, cy + r * 0.2], fill=(70, 80, 100))
        d.polygon([(cx - r * 0.45, cy - r * 0.42), (cx - r * 0.25, cy - r * 0.42), (cx - r * 0.35, cy - r * 0.22),
                   (cx - r * 0.2, cy - r * 0.22), (cx - r * 0.5, cy + r * 0.05), (cx - r * 0.4, cy - r * 0.15),
                   (cx - r * 0.52, cy - r * 0.15)], fill=ROJO)
        d.chord([cx - r * 0.9, cy + r * 0.45, cx + r * 0.9, cy + r * 1.6], 180, 360, fill=MEZCLILLA)
    else:
        d.text((cx, cy), "T", font=f(int(r)), fill=(210, 215, 225), anchor="mm")


BURB = (30, 342, 640, 500)   # burbuja de audio (coordenadas de pantalla)
NB = 34                      # barras de la onda


def pantalla_chat(v="1"):
    """v: '1' (11 DIC), '2' (12 DIC), '3' (14 DIC, onda roja, mensajes sin respuesta)."""
    sc = Image.new("RGB", (SW, SH), (11, 15, 21))
    d = ImageDraw.Draw(sc)
    r = random.Random(4)
    for _ in range(260):     # tapiz tenue genérico
        x, y = r.randrange(SW), r.randrange(130, SH)
        d.ellipse([x, y, x + 5, y + 5], fill=(16, 21, 28))
    d.rectangle([0, 0, SW, 122], fill=(20, 27, 35))
    d.text((34, 70), "‹", font=f(64), fill=(200, 210, 220), anchor="lm")
    _avatar(d, 120, 72, 38, casco=True)
    d.text((176, 50), "Tomás", font=f(40), fill=(235, 238, 242), anchor="lm")
    d.text((176, 94), "en línea" if v != "3" else "últ. vez hoy 11:51 a. m.", font=f(24, False), fill=(140, 150, 160), anchor="lm")
    _chip(d, SW // 2, 140, "HOY · 10 DIC" if v == "1" else ("HOY · 11 DIC" if v == "2" else "HOY · 12 DIC"), (28, 34, 42), (160, 170, 180), 24)
    if v == "3":    # mensajes de Daniela sin respuesta (un solo check)
        for k, t in enumerate(("¿ya llegaste?", "contesta", "TOMÁS")):
            y = 188 + k * 0
        d.rounded_rectangle([SW - 420, 186, SW - 30, 252], 22, fill=(28, 66, 56))
        d.text((SW - 400, 219), "¿ya llegaste? contesta", font=f(28, False), fill=(225, 235, 230), anchor="lm")
        d.text((SW - 60, 238), "✓", font=f(20), fill=(150, 160, 160), anchor="rm")
    else:           # mensaje anterior de Tomás: le dice "flaca" (pista)
        d.rounded_rectangle([30, 186, 520, 252], 22, fill=(30, 38, 50))
        d.text((52, 219), "ya me dormí, flaca" if v == "1" else "ya llegué, flaca. ¿contenta?", font=f(28, False), fill=(225, 230, 236), anchor="lm")
    fecha = {"1": "11 DIC", "2": "12 DIC", "3": "14 DIC"}[v]
    _chip(d, SW // 2, 276, fecha, (90, 16, 18), (255, 210, 210), 30)
    x0, y0, x1, y1 = BURB
    d.rounded_rectangle([x0, y0, x1, y1], 30, fill=(30, 38, 50))
    d.polygon([(x0, y0 + 10), (x0 - 18, y0), (x0 + 30, y0)], fill=(30, 38, 50))
    _avatar(d, x0 + 74, y0 + 72, 50, casco=True)
    d.ellipse([x0 + 98, y0 + 96, x0 + 138, y0 + 136], fill=VERDE)       # insignia de micrófono
    d.rounded_rectangle([x0 + 112, y0 + 104, x0 + 124, y0 + 122], 6, fill=(240, 245, 240))
    d.text((x0 + 150, y0 + 138), "0:07", font=f(24, False), fill=(150, 160, 170), anchor="lm")
    d.text((x1 - 24, y0 + 138), "11:52 p. m.", font=f(30), fill=ROJO, anchor="rm")
    # barra de escribir
    d.rounded_rectangle([24, SH - 150, SW - 130, SH - 70], 40, fill=(24, 30, 38))
    d.text((70, SH - 110), "Mensaje", font=f(30, False), fill=(110, 120, 130), anchor="lm")
    d.ellipse([SW - 112, SH - 152, SW - 28, SH - 68], fill=VERDE)
    return sc


def dibujar_onda(d, ox, oy, q, v, tt, vivo):
    """Onda del audio: barras reproducidas en color, cabeza de reproducción, botón play/pausa."""
    x0, y0, x1, y1 = BURB
    bx0, bx1, cy = ox + x0 + 200, ox + x1 - 30, oy + y0 + 66
    d.rectangle([ox + x0 + 140, oy + y0 + 20, ox + x1 - 10, oy + y0 + 112], fill=(30, 38, 50))
    hs = ondas(NB, 7 + int(v))
    paso = (bx1 - bx0) / NB
    col_on = (220, 60, 60) if v == "3" else (90, 205, 165)
    for i, hgt in enumerate(hs):
        x = bx0 + i * paso
        on = i / NB < q
        if vivo and on and i / NB > q - 0.12:
            hgt *= 0.7 + 0.5 * abs(math.sin(tt * 17 + i))
        hh = 6 + 40 * hgt
        d.rounded_rectangle([x, cy - hh, x + paso * 0.55, cy + hh], 4, fill=col_on if on else (120, 130, 142))
    hx = bx0 + (bx1 - bx0) * q
    d.ellipse([hx - 13, cy - 13, hx + 13, cy + 13], fill=col_on if q > 0 else (80, 190, 150))
    px, py = ox + x0 + 160, oy + y0 + 66
    if vivo:
        d.rectangle([px - 14, py - 22, px - 4, py + 22], fill=(220, 225, 230)); d.rectangle([px + 6, py - 22, px + 16, py + 22], fill=(220, 225, 230))
    else:
        d.polygon([(px - 14, py - 24), (px - 14, py + 24), (px + 22, py)], fill=(220, 225, 230))


def chat_audio(arg=""):
    v = arg or "1"
    fondo = fondo_cuarto(5 + int(v))
    sc = pantalla_chat(v)
    tel = cuerpo_tel(sc)
    tel = halo_rgba(tel, [TEL[0] - 120, TEL[1] - 80, TEL[2] + 120, TEL[1] + 1200], (60, 80, 120), 120, 70)
    mano = mano_tel()
    return fondo, {"capas": [(tel, 0.18), (mano, 0.45)], "tel": tel, "mano": mano, "v": v}


# --- macro de la fecha: "11 DIC" junto al calendario con el 10 marcado
def chat_fecha(arg=""):
    fondo = fondo_cuarto(9)
    sc = Image.new("RGB", (SW, SH), (11, 15, 21)); d = ImageDraw.Draw(sc)
    d.text((SW // 2, 170), "grabado el", font=f(40, False), fill=(150, 160, 170), anchor="mm")
    _chip(d, SW // 2, 220, "11 DIC · 11:52 p. m.", (90, 16, 18), (255, 215, 215), 46)
    d.text((40, 420), "DICIEMBRE", font=f(44), fill=(225, 230, 236), anchor="lm")
    dias = "L M M J V S D".split()
    cw = (SW - 80) / 7
    for k, dd in enumerate(dias):
        d.text((40 + cw * (k + 0.5), 500), dd, font=f(30), fill=(120, 130, 140), anchor="mm")
    for n in range(1, 32):
        k = n + 4 - 1
        col, row = k % 7, k // 7
        cx, cy = 40 + cw * (col + 0.5), 570 + row * 84
        if n == 10:
            d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(225, 230, 236))
            d.text((cx, cy), "10", font=f(36), fill=(10, 12, 16), anchor="mm")
        elif n == 11:
            d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], outline=ROJO, width=5)
            d.text((cx, cy), "11", font=f(36), fill=ROJO, anchor="mm")
        else:
            d.text((cx, cy), str(n), font=f(32, False), fill=(150, 158, 168) if n < 10 else (90, 98, 108), anchor="mm")
    tel = cuerpo_tel(sc)
    tel = halo_rgba(tel, [TEL[0] - 120, TEL[1] - 80, TEL[2] + 120, TEL[1] + 1200], (60, 80, 120), 120, 70)
    return fondo, {"capas": [(tel, 0.18), (mano_tel(), 0.45)]}


# --- llamada sin respuesta
def llamada(arg=""):
    fondo = fondo_cuarto(12)
    sc = S.vgrad(SW, SH, (22, 30, 44), (8, 10, 16)); d = ImageDraw.Draw(sc)
    _avatar(d, SW // 2, 420, 150, casco=True)
    d.text((SW // 2, 640), "Tomás", font=f(64), fill=(240, 242, 246), anchor="mm")
    for k, (x, c, t) in enumerate(((SW // 2 - 230, (60, 66, 76), "silencio"), (SW // 2, (210, 40, 40), ""), (SW // 2 + 230, (60, 66, 76), "altavoz"))):
        d.ellipse([x - 70, 1330, x + 70, 1470], fill=c)
    d.rounded_rectangle([SW // 2 - 40, 1392, SW // 2 + 40, 1410], 8, fill=(255, 255, 255))
    tel = cuerpo_tel(sc)
    tel = halo_rgba(tel, [TEL[0] - 120, TEL[1] - 80, TEL[2] + 120, TEL[1] + 1200], (60, 80, 120), 120, 70)
    return fondo, {"capas": [(tel, 0.18), (mano_tel(), 0.45)], "tel": tel, "mano": mano_tel()}


# ---------------------------------------------------------------- Daniela
def _dani(parts, cx, cy, s=1.0, pasillo=False):
    """Daniela de frente. cy = centro de la cara."""
    def P(x, y): return (cx + x * s, cy + y * s)
    co = S.capa(parts, PELO_D)          # cola baja: asoma detrás del cuello, sobre el hombro derecho
    co.polygon([P(110, 120), P(170, 170), P(185, 330), P(150, 380), P(120, 260)], fill=255)
    sd = S.capa(parts, OLIVO)
    sd.polygon([P(-420, 420), P(-150, 270), P(150, 270), P(420, 420), P(520, 1400), P(-520, 1400)], fill=255)
    ho = S.capa(parts, (44, 49, 28))   # capucha caída alrededor del cuello
    ho.ellipse([*P(-230, 200), *P(230, 330)], fill=255)
    pe = S.capa(parts, PELO_D)
    pe.ellipse([*P(-175, -235), *P(175, 150)], fill=255)
    cu = S.capa(parts, (96, 72, 62))    # cuello en sombra
    cu.rectangle([*P(-58, 120), *P(58, 250)], fill=255)
    ca = S.capa(parts, PIEL_D)
    ca.ellipse([*P(-140, -175), *P(140, 200)], fill=255)
    ca.ellipse([*P(-160, -20), *P(-126, 60)], fill=255); ca.ellipse([*P(126, -20), *P(160, 60)], fill=255)  # orejas
    pf = S.capa(parts, PELO_D)          # fleco/raya: pelo lacio jalado hacia atrás
    pf.chord([*P(-150, -200), *P(150, 0)], 180, 360, fill=255)
    pf.polygon([P(-150, -100), P(-138, 40), P(-122, -60)], fill=255); pf.polygon([P(150, -100), P(138, 40), P(122, -60)], fill=255)
    return [P(-58, 0), P(58, 0)]


def _ojos(d, ojos, s, abiertos=1.0, mirada=0.0, panico=False):
    for ex, ey in ojos:
        rw, rh = 34 * s, (19 if not panico else 24) * s * max(0.08, abiertos)
        d.ellipse([ex - rw, ey - rh, ex + rw, ey + rh], fill=(200, 205, 215))
        if abiertos > 0.3:
            ir = (12 if panico else 15) * s
            ix = ex + mirada * 10 * s
            d.ellipse([ix - ir, ey - ir, ix + ir, ey + ir], fill=(40, 26, 20))
            d.ellipse([ix - ir * 0.5, ey - ir * 0.5, ix + ir * 0.5, ey + ir * 0.5], fill=(4, 4, 6))
            d.rectangle([ix - 6 * s, ey + 2 * s, ix + 2 * s, ey + 7 * s], fill=(190, 215, 255))   # reflejo de la pantalla
        else:
            d.line([(ex - rw, ey), (ex + rw, ey)], fill=(40, 26, 22), width=int(5 * s))


def dani_cara(arg=""):
    pasillo = arg == "pasillo"
    if pasillo:
        fondo = S.hall()
        fondo = Image.fromarray((np.asarray(fondo).astype(np.float32) * 0.8).astype(np.uint8))
    else:
        fondo = fondo_cuarto(21)
    cx, cy, s = 594, 700, 1.0
    parts = []
    ojos = _dani(parts, cx, cy, s, pasillo)
    base = Image.new("RGB", (W2, H2), (0, 0, 0))
    img, u = S.rellenar(base, parts)
    d = ImageDraw.Draw(img)
    # rasgos (antes de iluminar: la luz de abajo los moldea)
    for ex, ey in ojos:
        d.ellipse([ex - 50, ey - 34, ex + 50, ey + 30], fill=(105, 80, 70))           # cuenca
    d.line([(cx - 95, cy - 62), (cx - 25, cy - 56)], fill=(20, 14, 14), width=9)
    d.line([(cx + 25, cy - 56), (cx + 95, cy - 62)], fill=(20, 14, 14), width=9)
    d.polygon([(cx - 6, cy - 10), (cx + 14, cy + 70), (cx - 22, cy + 76)], fill=(128, 98, 84))
    d.ellipse([cx - 26, cy + 66, cx - 8, cy + 80], fill=(60, 40, 36)); d.ellipse([cx + 8, cy + 66, cx + 26, cy + 80], fill=(60, 40, 36))
    d.chord([cx - 70, cy + 150, cx + 70, cy + 250], 180, 360, fill=(95, 70, 60))   # sombra bajo la barbilla
    d.chord([cx - 48, cy + 108, cx + 48, cy + 140], 0, 180, fill=(100, 62, 58))
    d.line([(cx - 46, cy + 116), (cx + 46, cy + 116)], fill=(40, 18, 20), width=5)
    for k in (-1, 1):   # cordones de la capucha
        d.line([(cx + k * 70, cy + 300), (cx + k * 80, cy + 520)], fill=(150, 150, 130), width=7)
    luz = S.mapa_luz(0.1, [(cx, cy + 560, 300, 380, 1.25), (cx, cy + 120, 200, 170, 0.45)])
    img = S.iluminar(img, luz)
    img = S.borde(img, u, (0, 1), (150, 180, 235), 7, 1.0, 3)
    a = np.asarray(img).astype(np.float32) * 0
    al = Image.fromarray((u * 255).astype(np.uint8))
    sujeto = a_rgba(img, al)
    # celular en primer plano (de espaldas), su luz sube a la cara
    tel = rgba(); td = ImageDraw.Draw(tel)
    td.rounded_rectangle([380, 1330, 820, 2150], 60, fill=(10, 10, 13, 255), outline=(60, 66, 80, 255), width=5)
    td.ellipse([700, 1380, 770, 1450], fill=(22, 22, 28, 255), outline=(50, 54, 64, 255), width=4)
    tel = halo_rgba(tel, [300, 1180, 900, 1400], (120, 160, 230), 60, 140)
    mano = rgba(); md = ImageDraw.Draw(mano)
    md.polygon([(330, H2), (360, 1700), (430, 1650), (470, 1800), (450, H2)], fill=PIEL_D + (255,))
    md.polygon([(870, H2), (840, 1690), (770, 1640), (730, 1800), (750, H2)], fill=PIEL_D + (255,))
    md.rounded_rectangle([395, 1625, 450, 1665], 12, fill=(12, 12, 14, 255))
    md.rounded_rectangle([750, 1615, 805, 1655], 12, fill=(12, 12, 14, 255))
    tel = Image.alpha_composite(tel, Image.fromarray((np.asarray(mano).astype(np.float32) * [0.5, 0.5, 0.55, 1]).astype(np.uint8), "RGBA"))
    return fondo, {"capas": [(sujeto, 0.15), (tel, 0.6)], "sujeto": sujeto, "tel": tel, "ojos": ojos, "panico": pasillo}


# ---------------------------------------------------------------- galería: foto de los hermanos
def _foto_hermanos(w, h):
    im = S.vgrad(w, h, (150, 120, 110), (70, 66, 80))            # atardecer tibio (recuerdo feliz)
    d = ImageDraw.Draw(im)
    d.ellipse([w * 0.62, h * 0.12, w * 0.92, h * 0.42], fill=(230, 190, 140))
    im = im.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(im)
    d.rectangle([0, h * 0.78, w, h], fill=(60, 58, 64))
    # Daniela (izq): cola baja, sudadera olivo
    cx, cy = w * 0.32, h * 0.42
    d.polygon([(cx - 170, h), (cx - 130, cy + 130), (cx + 130, cy + 130), (cx + 170, h)], fill=(78, 86, 50))
    d.ellipse([cx - 82, cy - 110, cx + 82, cy + 95], fill=(18, 16, 18))
    d.ellipse([cx - 66, cy - 82, cx + 66, cy + 100], fill=(176, 138, 116))
    d.polygon([(cx + 55, cy + 40), (cx + 100, cy + 70), (cx + 95, cy + 180), (cx + 60, cy + 150)], fill=(18, 16, 18))
    d.arc([cx - 28, cy + 30, cx + 28, cy + 66], 20, 160, fill=(90, 40, 40), width=6)
    for k in (-1, 1): d.ellipse([cx + k * 26 - 8, cy - 8, cx + k * 26 + 8, cy + 6], fill=(30, 22, 20))
    # Tomás (der): pelo castaño despeinado, mezclilla con borrega, casco bajo el brazo
    tx, ty = w * 0.66, h * 0.38
    d.polygon([(tx - 190, h), (tx - 150, ty + 140), (tx + 150, ty + 140), (tx + 190, h)], fill=(64, 84, 124))
    d.polygon([(tx - 90, ty + 120), (tx + 90, ty + 120), (tx + 60, ty + 210), (tx - 60, ty + 210)], fill=(215, 205, 185))
    d.ellipse([tx - 72, ty - 88, tx + 72, ty + 112], fill=(184, 142, 116))
    r = random.Random(8)
    for _ in range(26):
        a = r.uniform(math.pi * 1.05, math.pi * 1.95); rr = r.uniform(62, 86)
        x, y = tx + rr * math.cos(a), ty - 10 + rr * math.sin(a) * 1.1; q = r.uniform(18, 28)
        d.ellipse([x - q, y - q, x + q, y + q], fill=(92, 62, 40))
    d.arc([tx - 32, ty + 34, tx + 32, ty + 72], 10, 170, fill=(100, 40, 40), width=7)
    for k in (-1, 1): d.ellipse([tx + k * 28 - 8, ty - 2, tx + k * 28 + 8, ty + 12], fill=(30, 22, 20))
    hx, hy = tx + 120, ty + 330   # casco negro con rayo rojo
    d.ellipse([hx - 110, hy - 100, hx + 110, hy + 100], fill=(16, 16, 20))
    d.rectangle([hx - 100, hy - 10, hx + 20, hy + 40], fill=(60, 70, 90))
    d.polygon([(hx + 30, hy - 70), (hx + 70, hy - 70), (hx + 48, hy - 25), (hx + 78, hy - 25), (hx + 22, hy + 50), (hx + 40, hy - 8), (hx + 14, hy - 8)], fill=(225, 30, 30))
    d.polygon([(tx + 140, ty + 160), (tx + 200, ty + 230), (hx + 90, hy - 40), (hx + 40, hy - 70)], fill=(64, 84, 124))
    return im


def galeria_foto(arg=""):
    fondo = fondo_cuarto(31)
    sc = Image.new("RGB", (SW, SH), (6, 6, 8)); d = ImageDraw.Draw(sc)
    d.text((40, 70), "‹", font=f(64), fill=(220, 225, 230), anchor="lm")
    d.text((SW // 2, 70), "14 de agosto", font=f(34), fill=(220, 225, 230), anchor="mm")
    foto = _foto_hermanos(SW, 880)
    sc.paste(foto, (0, 230))
    for k in range(6):   # miniaturas
        x = 30 + k * 118
        d.rounded_rectangle([x, SH - 330, x + 104, SH - 226], 10, fill=(40 + 12 * (k % 3), 44, 52))
    d.rounded_rectangle([30 + 2 * 118 - 4, SH - 334, 30 + 2 * 118 + 108, SH - 222], 12, outline=(230, 230, 235), width=4)
    tel = cuerpo_tel(sc)
    tel = halo_rgba(tel, [TEL[0] - 120, TEL[1] - 80, TEL[2] + 120, TEL[1] + 1200], (110, 90, 80), 120, 60)
    return fondo, {"capas": [(tel, 0.18), (mano_tel(), 0.45)]}


# ---------------------------------------------------------------- Tomás dormido (por la puerta entreabierta)
def tomas_dormido(arg=""):
    img = S.vgrad(W2, H2, (9, 11, 20), (3, 4, 8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1250, W2, H2], fill=(6, 7, 12))                       # piso
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([180, 300, 560, 640], fill=(70, 95, 150))                # ventana: la luna es la única luz
    ld.polygon([(180, 640), (560, 640), (980, 1200), (260, 1240)], fill=(22, 30, 54))   # luz de luna sobre la cama
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(10))); img = S.glow(img, lay, 90, 0.7)
    d = ImageDraw.Draw(img)
    d.line([(370, 300), (370, 640)], fill=(8, 10, 18), width=12); d.line([(180, 470), (560, 470)], fill=(8, 10, 18), width=12)
    parts = []
    cama = S.capa(parts, (22, 26, 42))
    cama.rectangle([130, 900, 1000, 1260], fill=255); cama.rectangle([130, 700, 190, 1260], fill=255)
    al = S.capa(parts, (46, 52, 72))
    al.ellipse([170, 800, 470, 930], fill=255)
    pe = S.capa(parts, PELO_T)
    r = random.Random(3)
    pe.ellipse([250, 700, 430, 850], fill=255)
    for _ in range(18):   # despeinado
        a = r.uniform(math.pi * 0.8, math.pi * 2.1); x, y = 335 + 92 * math.cos(a), 775 + 70 * math.sin(a); q = r.uniform(16, 30)
        pe.ellipse([x - q, y - q, x + q, y + q], fill=255)
    ca = S.capa(parts, PIEL_T)
    ca.ellipse([340, 740, 480, 880], fill=255)
    ca.ellipse([455, 795, 490, 830], fill=255)                            # nariz de perfil
    ch = S.capa(parts, (30, 38, 62))   # cobija hasta el hombro
    ch.polygon([(440, 870), (700, 820), (980, 850), (1000, 1060), (420, 1080)], fill=255)
    ja = S.capa(parts, MEZCLILLA)      # chamarra de mezclilla colgada en el buró
    ja.polygon([(1010, 860), (1188, 860), (1188, 1240), (990, 1240)], fill=255)
    bo = S.capa(parts, BORREGA)
    bo.polygon([(1010, 860), (1188, 860), (1188, 930), (1040, 930)], fill=255)
    bu = S.capa(parts, (16, 18, 28))   # buró
    bu.rectangle([760, 1000, 1000, 1260], fill=255)
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.arc([400, 790, 440, 815], 10, 170, fill=(50, 34, 30), width=5)     # ojo cerrado
    d.rounded_rectangle([810, 940, 950, 1000], 12, fill=(6, 6, 8), outline=(46, 50, 62), width=3)   # celular cargando, pantalla apagada
    d.line([(880, 1000), (880, 1020), (930, 1080), (930, 1260)], fill=(70, 72, 80), width=4)  # cable
    img = S.iluminar(img, S.mapa_luz(0.45, [(480, 880, 420, 280, 1.0)]))
    img = S.borde(img, u, (-1, -1), (120, 150, 220), 7, 1.0, 3)
    # marco de la puerta en primer plano (izq. y der.), casi negro con un filo de luz
    marco = rgba(); md = ImageDraw.Draw(marco)
    md.rectangle([0, 0, 90, H2], fill=(3, 3, 5, 255)); md.rectangle([86, 0, 100, H2], fill=(40, 46, 70, 255))
    md.polygon([(1188, 0), (1060, 0), (1080, H2), (1188, H2)], fill=(4, 4, 6, 255))
    md.line([(1060, 0), (1080, H2)], fill=(30, 36, 56, 255), width=8)
    return img, {"capas": [(marco, 0.75)], "led": (935, 990)}


# ---------------------------------------------------------------- puentes
def _armadura(d, y_top, y_deck, col, x0=-40, x1=1230, paso=180, ancho=14):
    d.rectangle([x0, y_top - 10, x1, y_top + 10], fill=col)
    d.rectangle([x0, y_deck - 14, x1, y_deck + 14], fill=col)
    for k, x in enumerate(range(x0, x1 + paso, paso)):
        d.line([(x, y_top), (x, y_deck)], fill=col, width=ancho)
        d.line([(x, y_top), (x + paso, y_deck)] if k % 2 == 0 else [(x, y_deck), (x + paso, y_top)], fill=col, width=ancho)


def moto(d, x, y, s=1.0, faro=True):
    """Moto roja pequeña con Tomás (casco negro) de perfil, va hacia la derecha."""
    def P(a, b): return (x + a * s, y + b * s)
    for a in (-30, 100):
        d.ellipse([*P(a - 30, -30), *P(a + 30, 30)], fill=(8, 8, 10), outline=(120, 128, 145), width=max(2, int(4 * s)))
    d.polygon([P(-30, -10), P(30, -60), P(90, -60), P(110, -10), P(60, 0)], fill=(150, 20, 20))
    d.polygon([P(0, -60), P(40, -140), P(70, -140), P(60, -60)], fill=MEZCLILLA)
    d.ellipse([*P(28, -190), *P(80, -138)], fill=(10, 10, 12), outline=(120, 128, 145), width=max(2, int(3 * s)))
    d.line([P(60, -110), P(105, -70)], fill=MEZCLILLA, width=int(12 * s))


def puente_dia(arg=""):
    img = S.vgrad(W2, H2, (70, 78, 92), (30, 34, 42))      # mañana nublada, fría
    img = halo(img, [700, 240, 1000, 520], (70, 70, 62), 140, 1.0)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1000, W2, H2], fill=(24, 28, 36))       # río
    for y in range(1020, H2, 26):
        d.line([(0, y), (W2, y + 8)], fill=(30 + (y % 3) * 3, 35, 45), width=2)
    _armadura(d, 640, 940, (14, 16, 22))
    d.rectangle([-40, 952, 1230, 990], fill=(10, 11, 15))
    for x in range(40, 1188, 240):
        d.rectangle([x, 990, x + 40, 1300], fill=(12, 13, 18))
    cerca = rgba(); cd = ImageDraw.Draw(cerca)              # orilla con carrizos en primer plano
    cd.polygon([(0, 1560), (380, 1500), (600, 1700), (0, 1760)], fill=(6, 7, 9, 255))
    r = random.Random(5)
    for _ in range(40):
        x = r.uniform(0, 560); y = r.uniform(1520, 1700)
        cd.line([(x, y), (x + r.uniform(-30, 30), y - r.uniform(120, 300))], fill=(8, 9, 12, 255), width=5)
    cd.rectangle([0, 1760, W2, H2], fill=(6, 7, 9, 255))
    cd.rectangle([960, 300, 990, 1800], fill=(8, 9, 12, 255)); cd.rectangle([900, 300, 1040, 330], fill=(8, 9, 12, 255))
    return img, {"capas": [(cerca, 0.7)]}


VP = (594, 760)   # punto de fuga del puente de noche
JUNTAS = [0.12, 0.27, 0.48, 0.78]   # posiciones (0 lejos .. 1 cerca) de las juntas sobre el asfalto


def _deck_y(k): return VP[1] + (2112 - VP[1]) * k ** 1.6


def puente_noche(arg=""):
    img = S.vgrad(W2, H2, (6, 8, 16), (3, 3, 6))
    d = ImageDraw.Draw(img)
    vx, vy = VP
    d.polygon([(vx - 30, vy), (vx + 30, vy), (1188 + 500, H2), (-500, H2)], fill=(14, 15, 20))   # asfalto
    for k in range(10):   # línea central discontinua
        a, b = k / 10, (k + 0.45) / 10
        ya, yb = _deck_y(a), _deck_y(b)
        d.polygon([(vx - 2 - 10 * a ** 1.6, ya), (vx + 2 + 10 * a ** 1.6, ya), (vx + 2 + 10 * b ** 1.6, yb), (vx - 2 - 10 * b ** 1.6, yb)], fill=(70, 62, 40))
    for k in JUNTAS:      # juntas de dilatación (acero)
        y = _deck_y(k); w = 30 + (1188 + 1000) * 0.5 * k ** 1.6
        d.line([(vx - w, y), (vx + w, y)], fill=(48, 50, 58), width=max(2, int(18 * k)))
    # armaduras laterales en perspectiva
    col = (10, 11, 16)
    for side in (-1, 1):
        for k in np.linspace(0.02, 1.0, 14):
            x = vx + side * (40 + 900 * k ** 1.6); yb = _deck_y(k); yt = vy - (60 + 1100 * k ** 1.6)
            d.line([(x, yb), (x, yt)], fill=col, width=max(2, int(36 * k)))
        d.polygon([(vx + side * 40, vy - 60), (vx + side * 940, vy - 1160), (vx + side * 940, vy - 1100), (vx + side * 40, vy - 50)], fill=col)
    # faroles ámbar que se alejan (el más cercano domina)
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    for k in (0.06, 0.12, 0.22, 0.38, 0.62):
        for side in (-1, 1):
            x = vx + side * (30 + 720 * k ** 1.6); y = vy - (40 + 700 * k ** 1.6); r = 5 + 26 * k
            ld.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(255, 170, 70) if k > 0.5 else (170, 110, 45))
            ld.polygon([(x - r, y), (x + r, y), (x + r * 6, _deck_y(k)), (x - r * 6, _deck_y(k))], fill=(26, 16, 6) if k > 0.3 else (10, 6, 3))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(6))); img = S.glow(img, lay, 60, 0.9)
    cerca = rgba(); cd = ImageDraw.Draw(cerca)    # viga diagonal remachada en primer plano
    cd.polygon([(-60, 2112), (-60, 1500), (330, 300), (470, 300), (80, 2112)], fill=(5, 5, 8, 255))
    cd.line([(470, 300), (80, 2112)], fill=(70, 56, 40, 255), width=6)
    for k in range(10):
        x = 380 - k * 38; y = 420 + k * 170
        cd.ellipse([x - 10, y - 10, x + 10, y + 10], fill=(30, 26, 22, 255))
    return img, {"capas": [(cerca, 0.8)]}


# ---------------------------------------------------------------- llaves y casco
def llaves(arg=""):
    img = S.vgrad(W2, H2, (10, 11, 16), (4, 4, 7))
    parts = []
    sd = S.capa(parts, OLIVO)
    sd.polygon([(60, 260), (1130, 260), (1188, H2), (0, H2)], fill=255)
    bo = S.capa(parts, (40, 45, 24))   # bolsillo canguro
    bo.polygon([(180, 960), (1010, 960), (1100, 1600), (90, 1600)], fill=255)
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.line([(180, 960), (1010, 960)], fill=(22, 26, 12), width=16)            # boca del bolsillo
    d.line([(560, 260), (540, 940)], fill=(32, 36, 18), width=6)               # costura
    for k in (-1, 1): d.line([(594 + k * 90, 260), (594 + k * 110, 560)], fill=(140, 140, 120), width=8)
    img = S.iluminar(img, S.mapa_luz(0.35, [(300, 500, 600, 600, 0.9)]))       # luz tenue de cocina, arriba a la izq.
    img = S.borde(img, u, (-1, -1), (120, 120, 100), 6, 0.6, 3)
    # mano con llaves (sprite animado)
    mano = Image.new("RGBA", (460, 520), (0, 0, 0, 0)); md = ImageDraw.Draw(mano)
    md.polygon([(60, 0), (300, 0), (330, 170), (90, 190)], fill=OLIVO + (255,))                   # manga
    md.ellipse([70, 150, 330, 360], fill=PIEL_D + (255,))
    for k in range(4):
        md.rounded_rectangle([100 + k * 52, 300, 148 + k * 52, 420], 22, fill=PIEL_D + (255,))
        md.rounded_rectangle([104 + k * 52, 392, 144 + k * 52, 420], 10, fill=(12, 12, 14, 255))
    md.ellipse([300, 360, 360, 420], outline=(170, 175, 185, 255), width=8)                       # argolla
    md.polygon([(330, 410), (350, 410), (372, 480), (360, 480)], fill=(180, 185, 195, 255))       # llave
    md.rounded_rectangle([355, 470, 380, 512], 4, fill=(180, 185, 195, 255))
    md.polygon([(300, 420), (330, 420), (316, 452), (338, 452), (296, 512), (308, 466), (288, 466)], fill=(225, 30, 30, 255))  # llavero rayo
    return img, {"capas": [], "mano": mano}


def tomas_casco(arg=""):
    img = S.vgrad(W2, H2, (8, 9, 14), (4, 4, 6))
    d = ImageDraw.Draw(img)
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([330, 300, 860, 1560], fill=(200, 205, 215))                 # puerta abierta: mañana blanca afuera
    ld.polygon([(330, 1560), (860, 1560), (1100, H2), (90, H2)], fill=(40, 42, 48))
    img = ImageChops.add(img, lay); img = S.glow(img, lay, 90, 0.6)
    d = ImageDraw.Draw(img)
    d.rectangle([300, 270, 330, 1560], fill=(14, 12, 12)); d.rectangle([860, 270, 890, 1560], fill=(14, 12, 12))
    parts = []
    cx = 600
    j = S.capa(parts, (10, 14, 22))    # mezclilla en contraluz
    j.polygon([(cx - 230, 1000), (cx - 150, 860), (cx + 150, 860), (cx + 230, 1000), (cx + 260, 1700), (cx - 260, 1700)], fill=255)
    j.polygon([(cx - 230, 1000), (cx - 290, 1300), (cx - 250, 1310), (cx - 200, 1100)], fill=255)
    j.polygon([(cx + 230, 1000), (cx + 165, 700), (cx + 120, 700), (cx + 160, 960)], fill=255)    # brazos arriba (se pone el casco)
    j.polygon([(cx - 230, 1000), (cx - 165, 700), (cx - 120, 700), (cx - 160, 960)], fill=255)
    b = S.capa(parts, (60, 56, 50))    # cuello de borrega
    b.ellipse([cx - 160, 830, cx + 160, 920], fill=255)
    n = S.capa(parts, (14, 10, 10))
    n.rectangle([cx - 50, 780, cx + 50, 870], fill=255)
    p = S.capa(parts, (16, 11, 8))
    r = random.Random(11)
    p.ellipse([cx - 95, 640, cx + 95, 800], fill=255)
    for _ in range(16):
        a = r.uniform(math.pi, 2 * math.pi); x, y = cx + 92 * math.cos(a), 700 + 70 * math.sin(a); q = r.uniform(14, 24)
        p.ellipse([x - q, y - q, x + q, y + q], fill=255)
    img, u = S.rellenar(img, parts)
    img = S.borde(img, u, None, (200, 205, 220), 6, 1.0, 3)
    casco = Image.new("RGBA", (300, 280), (0, 0, 0, 0)); cd = ImageDraw.Draw(casco)
    cd.ellipse([20, 10, 280, 270], fill=(12, 12, 15, 255), outline=(190, 195, 210, 255), width=5)
    cd.polygon([(70, 70), (115, 70), (92, 120), (125, 120), (62, 200), (80, 140), (52, 140)], fill=(225, 30, 30, 255))  # rayo, lado izquierdo
    cerca = rgba(); kd = ImageDraw.Draw(cerca)          # pared del pasillo en primer plano + perchero
    kd.rectangle([0, 0, 150, H2], fill=(4, 4, 6, 255)); kd.line([(150, 0), (150, H2)], fill=(50, 52, 60, 255), width=5)
    kd.rectangle([1060, 0, 1188, H2], fill=(4, 4, 6, 255))
    kd.polygon([(1040, 500), (1140, 520), (1150, 900), (1030, 880)], fill=(6, 6, 9, 255))
    return img, {"capas": [(cerca, 0.7)], "casco": casco, "cabeza": (cx, 720)}


# ---------------------------------------------------------------- reloj 11:51 -> 11:52 (p. m.)
_RELOJ = {}


def _reloj_img(h):
    if h not in _RELOJ:
        img = Image.new("RGB", (W2, H2), (2, 1, 2))
        lay = Image.new("RGB", (W2, H2), 0); d = ImageDraw.Draw(lay)
        d.text((W2 // 2 - 20, 760), h, font=S.font("DejaVuSansMono-Bold.ttf", 300), fill=(255, 30, 25), anchor="mm")
        d.text((W2 // 2 + 390, 920), "PM", font=S.font("DejaVuSansMono-Bold.ttf", 66), fill=(200, 20, 20), anchor="mm")
        img = ImageChops.add(img, lay); img = S.glow(img, lay, 35, 0.9); img = S.glow(img, lay, 120, 0.6)
        refl = lay.transpose(Image.FLIP_TOP_BOTTOM).crop((0, H2 - 1100, W2, H2 - 500))
        refl = Image.fromarray((np.asarray(refl.filter(ImageFilter.GaussianBlur(12))) * 0.16).astype(np.uint8))
        img.paste(ImageChops.add(img.crop((0, 1000, W2, 1600)), refl), (0, 1000))
        ImageDraw.Draw(img).rectangle([0, 990, W2, 1000], fill=(25, 6, 6))
        _RELOJ[h] = img
    return _RELOJ[h]


def reloj(arg=""):
    img = _reloj_img(arg or "11:52")
    cel = rgba(); cd = ImageDraw.Draw(cel)    # el celular boca abajo en la mesa, cerca (vibra al llegar el audio)
    cd.rounded_rectangle([120, 1560, 760, 1900], 50, fill=(8, 8, 10, 255), outline=(60, 66, 80, 255), width=5)
    cel = halo_rgba(cel, [80, 1500, 800, 1960], (80, 110, 170), 50, 90)
    return img, {"capas": [(cel, 0.5)], "cel": cel, "hora": arg or "11:52"}


# ---------------------------------------------------------------- último audio: onda roja en la oscuridad
def onda_roja(arg=""):
    img = humo(S.dark(), 17, (40, 20, 26), 90, 0.5)
    d = ImageDraw.Draw(img)
    if arg == "final":
        d.text((594, 700), "14 DIC · de: Tomás", font=f(44), fill=(150, 40, 40), anchor="mm")
    return img, {}


# ---------------------------------------------------------------- animación
def _capa_viva(extra, clave, prof, dibuja):
    """Copia la capa `clave`, la dibuja con `dibuja(ImageDraw, imagen)` y la deja como capa de paralaje."""
    c = extra[clave].copy(); dibuja(ImageDraw.Draw(c), c)
    return (c, prof)


def _flag_float(flags, pref, default=None):
    v = next((x[len(pref):] for x in flags if x.startswith(pref)), None)
    return v if v is not None else default


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    base_n = nombre.split(":")[0]
    if base_n == "chat_audio":
        v = extra["v"]
        pr = _flag_float(flags, "prog:")
        vivo = pr is not None
        if vivo:
            a, b = (float(x) for x in pr.split(","))
            q = a + (b - a) * min(1.0, max(0.0, (ts - h0) / max(hd, 0.1)))
        else:
            q = 1.0 if "oido" in flags else 0.0
        def dib(d, c):
            dibujar_onda(d, SCR[0], SCR[1], q, v, tt, vivo)
            if not vivo and q == 0:      # audio nuevo: punto sin escuchar que late
                k = 0.5 + 0.5 * math.sin(tt * 6)
                x0, y0, x1, y1 = BURB
                cx, cy = SCR[0] + x1 - 40, SCR[1] + y0 + 30
                d.ellipse([cx - 10 - 4 * k, cy - 10 - 4 * k, cx + 10 + 4 * k, cy + 10 + 4 * k], fill=(80, 200, 150, 255))
        extra["capas"] = [_capa_viva(extra, "tel", 0.18, dib), (extra["mano"], 0.45)]
        return base
    if base_n == "llamada":
        fin = "sin_resp" in flags and p > 0.55
        def dib(d, c):
            cx, cy = SCR[0] + SW // 2, SCR[1] + 420
            if not fin:
                for k in range(2):     # anillos de llamada que se expanden
                    ph = (tt * 0.8 + k * 0.5) % 1.0
                    r = 160 + 140 * ph
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(120, 160, 220, int(200 * (1 - ph))), width=6)
            txt, col = ("Sin respuesta", (240, 70, 70)) if fin else ("Llamando" + "." * (1 + int(tt * 2) % 3), (170, 180, 195))
            d.text((cx, SCR[1] + 720), txt, font=f(40), fill=col, anchor="mm")
        extra["capas"] = [_capa_viva(extra, "tel", 0.18, dib), (extra["mano"], 0.45)]
        return base
    if base_n == "dani_cara":
        parp = (tt % 3.3) < 0.13 and "mirada_fija" not in flags
        mir = 0.0 if extra["panico"] else 0.6 * math.sin(tt * 0.9)
        def dib(d, c):
            S_ = 1.0
            _ojos(d, extra["ojos"], S_, 0.0 if parp else 1.0, mir, extra["panico"])
        sujeto = _capa_viva(extra, "sujeto", 0.15, dib)
        # la luz de la pantalla "late" con el audio que suena
        k = 1.0
        if "audio" in flags and h0 <= ts <= h0 + hd:
            k = 0.85 + 0.3 * abs(math.sin(tt * 11) * math.sin(tt * 3.7))
        if k != 1.0:
            a = np.asarray(sujeto[0]).astype(np.float32); a[..., :3] *= k
            sujeto = (Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), 0.15)
        extra["capas"] = [sujeto, (extra["tel"], 0.6)]
        return base
    if base_n == "tomas_dormido":
        im = base.copy(); d = ImageDraw.Draw(im)
        b = 6 * math.sin(2 * math.pi * tt / 3.6)          # respira tranquilo
        d.polygon([(440, 870 - b), (700, 820 - b * 1.4), (980, 850), (980, 880), (440, 900)], fill=(30, 38, 62))
        lx, ly = extra["led"]
        k = 0.5 + 0.5 * math.sin(tt * 2.2)
        d.ellipse([lx - 5, ly - 5, lx + 5, ly + 5], fill=(int(40 + 60 * k), int(120 + 120 * k), int(60 + 60 * k)))
        return im
    if base_n == "puente_dia":
        im = base.copy(); d = ImageDraw.Draw(im)
        x = -150 + 1450 * p
        moto(d, x, 935, 1.3)
        return im
    if base_n == "puente_noche":
        im = base.copy(); d = ImageDraw.Draw(im)
        q = 0.05 + 0.55 * _ease(p) if "moto" in flags else 0.0
        if q > 0:   # faro de la moto que entra al puente y se acerca
            y = _deck_y(q) - 60 * q ** 1.6; x = VP[0] + 120 * q ** 1.6; r = 6 + 60 * q ** 1.6
            lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=(255, 245, 220))
            im = S.glow(ImageChops.add(im, lay), lay, 40 + 60 * q, 1.0); d = ImageDraw.Draw(im)
        # cada "tac" enciende una junta (sincronizado con sfx:tac@segundos)
        tacs = [float(x.split("@")[1]) for x in flags if x.startswith("sfx:tac@")]
        for i, t0 in enumerate(tacs):
            dt = ts - t0
            if 0 <= dt < 0.5:
                k = JUNTAS[min(len(JUNTAS) - 1, 2 + i % 2)]
                y = _deck_y(k); w = 30 + (1188 + 1000) * 0.5 * k ** 1.6
                a = math.exp(-dt * 7)
                lay = Image.new("RGB", (W2, H2), 0)
                ImageDraw.Draw(lay).line([(VP[0] - w, y), (VP[0] + w, y)], fill=(int(255 * a), int(190 * a), int(110 * a)), width=max(3, int(18 * k)))
                im = S.glow(ImageChops.add(im, lay), lay, 18, 1.2)
        return im
    if base_n == "llaves":
        im = base.copy()
        q = _ease(p / 0.8)
        x, y = 470 + 30 * q, 520 + 380 * q
        m = extra["mano"]
        if q > 0.75:    # entra al bolsillo: se recorta por la boca
            m = m.crop((0, 0, m.width, max(1, int(960 - y + 40))))
        im.paste(m, (int(x), int(y)), m)
        return im
    if base_n == "tomas_casco":
        im = base.copy()
        q = _ease(p / 0.7)
        cx, cy = extra["cabeza"]
        c = extra["casco"]
        im.paste(c, (cx - 150, int(cy - 160 - 260 * (1 - q))), c)
        return im
    if base_n == "reloj":
        h = extra["hora"]
        if "minuto" in flags and ts < 0.45:
            hh, mm = h.split(":"); mtot = int(hh) * 60 + int(mm) - 1; h = f"{mtot // 60}:{mtot % 60:02d}"
        if (tt % 1.0) >= 0.5: h = h.replace(":", " ")
        im = _reloj_img(h)
        vib = "minuto" in flags and 0.45 <= ts < 1.3
        dx = int(10 * math.sin(ts * 90)) if vib else 0
        c = extra["cel"]
        if vib or (ts >= 0.45 and "minuto" in flags):
            c = c.copy(); ImageDraw.Draw(c).rounded_rectangle([140, 1580, 740, 1880], 40, outline=(120, 160, 230, 255), width=4)
        if dx:
            c2 = rgba(); c2.paste(c, (dx, 0)); c = c2
        extra["capas"] = [(c, 0.5)]
        return im
    if base_n == "onda_roja":
        im = base.copy(); d = ImageDraw.Draw(im)
        hablando = h0 <= ts <= h0 + hd
        pts = []
        for x in range(60, 1130, 6):
            u = (x - 60) / 1070
            env = math.sin(math.pi * u) ** 1.5
            amp = (180 if hablando else 14) * env * (0.5 + 0.5 * abs(math.sin(tt * 9 + u * 7)) * abs(math.sin(tt * 3.3 + u * 19)))
            pts.append((x, 900 + amp * math.sin(u * 60 + tt * 30)))
        lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).line(pts, fill=(235, 40, 40), width=6)
        return S.glow(ImageChops.add(im, lay), lay, 25, 1.2)
    return base


ESCENAS = {"chat_audio": chat_audio, "chat_fecha": chat_fecha, "llamada": llamada, "dani_cara": dani_cara,
           "galeria_foto": galeria_foto, "tomas_dormido": tomas_dormido, "puente_dia": puente_dia,
           "puente_noche": puente_noche, "llaves": llaves, "tomas_casco": tomas_casco, "reloj": reloj,
           "onda_roja": onda_roja}

FOCO = {"chat_audio": (500, 780), "chat_fecha": (594, 760), "llamada": (594, 820), "dani_cara": (594, 700),
        "galeria_foto": (594, 860), "tomas_dormido": (620, 880), "puente_dia": (594, 860), "puente_noche": (594, 900),
        "llaves": (620, 900), "tomas_casco": (600, 760), "reloj": (594, 760), "onda_roja": (594, 760)}


# ---------------------------------------------------------------- sonidos
def _t(SR, secs): return np.arange(int(secs * SR)) / SR


def _filtro(x, SR, lo, hi):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, len(x))


def s_notif(SR, rng, dur):
    """Notificación genérica: dos notas suaves ascendentes (no es el sonido de ninguna app real)."""
    y = np.zeros(int(0.5 * SR))
    for t0, fr in ((0.0, 1046.5), (0.11, 1568.0)):
        t = _t(SR, 0.35); i0 = int(t0 * SR)
        y[i0:i0 + len(t)] += (np.sin(2 * np.pi * fr * t) + 0.2 * np.sin(4 * np.pi * fr * t)) * np.exp(-t * 14) * np.minimum(1, t * 600)
    return 0.6 * y


def _golpe_metal(SR, rng, amp=1.0):
    t = _t(SR, 1.2)
    y = sum(a * np.sin(2 * np.pi * fr * t) * np.exp(-t * dk) for fr, a, dk in ((212, 1.0, 9), (583, 0.6, 12), (1130, 0.45, 16), (2210, 0.25, 22), (3370, 0.15, 30)))
    y += 1.6 * np.sin(2 * np.pi * (70 - 30 * t) * t) * np.exp(-t * 18)
    y += _filtro(rng.normal(0, 1, len(t)), SR, 800, 6000) * np.exp(-t * 60) * 0.8
    return amp * 0.8 * y


def s_tac(SR, rng, dur):
    """Un "tac" metálico: junta de dilatación del puente."""
    return _golpe_metal(SR, rng)


def s_tactac(SR, rng, dur):
    """"tac… tac…": dos golpes de junta separados 0.6 s (como un vehículo que pasa sobre ella)."""
    y = np.zeros(int(1.9 * SR)); a = _golpe_metal(SR, rng); b = _golpe_metal(SR, rng, 0.85)
    y[:len(a)] += a; y[int(0.62 * SR):int(0.62 * SR) + len(b)] += b
    return y


def s_viento(SR, rng, dur):
    """Viento de audio de celular (banda estrecha, ráfagas)."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = _filtro(rng.normal(0, 1, n), SR, 250, 2600)
    g = 0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t + 1) * np.sin(2 * np.pi * 0.23 * t)
    y *= 0.25 + 0.75 * g ** 2
    y *= np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)
    return 0.22 * y / (np.abs(y).max() + 1e-9)


def s_motor(SR, rng, dur):
    """Moto pequeña que pasa y se aleja (efecto Doppler)."""
    n = int(dur * SR); t = np.arange(n) / SR
    fr = 95 * (1 + 0.12 * np.tanh((dur * 0.35 - t) * 2))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sign(np.sin(ph)) * 0.5 + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)
    y = _filtro(y + 0.2 * rng.normal(0, 1, n), SR, 60, 2400)
    env = np.exp(-((t - dur * 0.3) / (dur * 0.5)) ** 2)
    return 0.35 * y * env


def s_portazo(SR, rng, dur):
    t = _t(SR, 1.0)
    y = 1.4 * np.sin(2 * np.pi * (85 - 40 * t) * t) * np.exp(-t * 10) + _filtro(rng.normal(0, 1, len(t)), SR, 100, 3000) * np.exp(-t * 30)
    return 0.9 * y


def s_tono(SR, rng, dur):
    """Tono de llamada que suena tres veces y se corta."""
    y = np.zeros(int(max(dur, 3.0) * SR))
    for k in range(3):
        t = _t(SR, 0.7); i0 = int((0.15 + k * 1.0) * SR)
        if i0 + len(t) > len(y): break
        y[i0:i0 + len(t)] += (np.sin(2 * np.pi * 425 * t) + 0.3 * np.sin(2 * np.pi * 850 * t)) * np.minimum(1, t * 80) * np.minimum(1, (0.7 - t) * 80)
    return 0.25 * y


def s_vibra(SR, rng, dur):
    t = _t(SR, 0.9)
    y = np.sin(2 * np.pi * 150 * t) * (np.sin(2 * np.pi * 4 * t) > -0.2) * np.minimum(1, t * 40) * np.minimum(1, (0.9 - t) * 40)
    return 0.4 * _filtro(y + 0.3 * np.sign(np.sin(2 * np.pi * 150 * t)), SR, 80, 1200)


def s_respira_tomas(SR, rng, dur):
    """Respiración lenta y tranquila de alguien dormido."""
    n = int(dur * SR); t = np.arange(n) / SR
    env = np.clip(np.sin(2 * np.pi * t / 3.6), 0, 1) ** 2 * 0.8 + np.clip(-np.sin(2 * np.pi * t / 3.6), 0, 1) ** 3 * 0.5
    return 0.12 * _filtro(rng.normal(0, 1, n), SR, 300, 1800) * env


SONIDOS = {"notif": s_notif, "tac": s_tac, "tactac": s_tactac, "viento": s_viento, "motor": s_motor,
           "portazo": s_portazo, "tono": s_tono, "vibra": s_vibra, "respira_tomas": s_respira_tomas}


# ---------------------------------------------------------------- voz: filtro de bocina de celular
def telefono(x, SR=44100, lo=320, hi=3300, drive=1.6, viento=0.0, seed=0):
    if x is None or len(x) == 0: return x
    y = _filtro(x, SR, lo, hi)
    y = np.tanh(y / (np.abs(y).max() + 1e-9) * drive) / math.tanh(drive)
    if viento:
        w = s_viento(SR, np.random.default_rng(seed), (len(y) + 2) / SR)[:len(y)] / 0.22
        y = y + viento * np.pad(w, (0, len(y) - len(w)))
    return y * (np.abs(x).max() + 1e-9) / (np.abs(y).max() + 1e-9)


FILTROS_VOZ = {"tomas": dict(viento=0.12), "dani_futuro": dict(viento=0.05, lo=380, hi=3000)}

if not getattr(V, "_filtro_audio_de_manana", False):
    _sint = V.sintetizar

    def _sintetizar(segmentos, cfg, modo, cache="voz_cache"):
        clips, msg = _sint(segmentos, cfg, modo, cache)
        out = []
        for i, (s, c) in enumerate(zip(segmentos, clips)):
            pj = V.personaje(s)
            out.append(telefono(c, V.SR, seed=i, **FILTROS_VOZ[pj]) if (c is not None and pj in FILTROS_VOZ) else c)
        return out, msg
    V.sintetizar = _sintetizar
    V._filtro_audio_de_manana = True
