#!/usr/bin/env python3
"""
¡Feliz cumpleaños, Lucy!  —  video pixel-art estilo consola retro con música chiptune.

Todo se genera por código (gráficos, fuente pixel y música):
    python3 generar_video.py            -> feliz-cumple-lucy.mp4

Requiere: python3, numpy, pillow, ffmpeg.
"""
import colorsys
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_MP4 = os.path.join(HERE, "feliz-cumple-lucy.mp4")
OUT_WAV = os.path.join(HERE, "_audio_tmp.wav")

W, H, SCALE, FPS = 320, 180, 6, 30          # resolución interna 320x180 -> 1920x1080
DUR = 53.0
NF = int(DUR * FPS)
GROUND = 160                                 # línea donde ruedan las ruedas
BX = 62                                      # x en pantalla del contacto de la rueda trasera


# ----------------------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def rainbow(h, s=0.75, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


# ----------------------------------------------------------------------------- fuente pixel 5x7
FONT = {
    'A': ".###. #...# #...# ##### #...# #...# #...#",
    'B': "####. #...# #...# ####. #...# #...# ####.",
    'C': ".###. #...# #.... #.... #.... #...# .###.",
    'D': "####. #...# #...# #...# #...# #...# ####.",
    'E': "##### #.... #.... ####. #.... #.... #####",
    'F': "##### #.... #.... ####. #.... #.... #....",
    'G': ".###. #...# #.... #.### #...# #...# .####",
    'H': "#...# #...# #...# ##### #...# #...# #...#",
    'I': ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    'J': "..### ...#. ...#. ...#. #..#. #..#. .##..",
    'K': "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    'L': "#.... #.... #.... #.... #.... #.... #####",
    'M': "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    'N': "#...# #...# ##..# #.#.# #..## #...# #...#",
    'O': ".###. #...# #...# #...# #...# #...# .###.",
    'P': "####. #...# #...# ####. #.... #.... #....",
    'Q': ".###. #...# #...# #...# #.#.# #..#. .##.#",
    'R': "####. #...# #...# ####. #.#.. #..#. #...#",
    'S': ".#### #.... #.... .###. ....# ....# ####.",
    'T': "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    'U': "#...# #...# #...# #...# #...# #...# .###.",
    'V': "#...# #...# #...# #...# #...# .#.#. ..#..",
    'W': "#...# #...# #...# #.#.# #.#.# #.#.# .#.#.",
    'X': "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    'Y': "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    'Z': "##### ....# ...#. ..#.. .#... #.... #####",
    '0': ".###. #...# #..## #.#.# ##..# #...# .###.",
    '1': "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    '2': ".###. #...# ....# ...#. ..#.. .#... #####",
    '3': "####. ....# ....# .###. ....# ....# ####.",
    '4': "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    '5': "##### #.... ####. ....# ....# #...# .###.",
    '6': ".###. #.... #.... ####. #...# #...# .###.",
    '7': "##### ....# ...#. ..#.. .#... .#... .#...",
    '8': ".###. #...# #...# .###. #...# #...# .###.",
    '9': ".###. #...# #...# .#### ....# ....# .###.",
    '!': "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    '¡': "..#.. ..... ..#.. ..#.. ..#.. ..#.. ..#..",
    '?': ".###. #...# ....# ...#. ..#.. ..... ..#..",
    '¿': "..#.. ..... ..#.. .#... #.... #...# .###.",
    '.': "..... ..... ..... ..... ..... ..... ..#..",
    ',': "..... ..... ..... ..... ..... ..#.. .#...",
    ':': "..... ..#.. ..... ..... ..... ..#.. .....",
    '-': "..... ..... ..... .###. ..... ..... .....",
    '+': "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "'": "..#.. ..#.. ..... ..... ..... ..... .....",
    '/': "....# ...#. ...#. ..#.. .#... .#... #....",
    '(': "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ')': ".#... ..#.. ...#. ...#. ...#. ..#.. .#...",
    '♥': "..... .#.#. ##### ##### .###. ..#.. .....",
    '▼': "..... ..... ..... ##### .###. ..#.. .....",
    '►': "#.... ##... ###.. ####. ###.. ##... #....",
    '★': "..#.. ..#.. ##### .###. .###. ##.## .....",
}
ACCENTED = {'Á': ('A', 'acute'), 'É': ('E', 'acute'), 'Í': ('I', 'acute'),
            'Ó': ('O', 'acute'), 'Ú': ('U', 'acute'), 'Ñ': ('N', 'tilde')}
ACCENT_ROWS = {'acute': ["...#.", "..#.."], 'tilde': [".#..#", "#.##."]}
_glyph_cache = {}


def glyph(ch):
    ch = ch.upper()
    if ch in _glyph_cache:
        return _glyph_cache[ch]
    extra = None
    if ch in ACCENTED:
        base, acc = ACCENTED[ch]
        rows = FONT[base].split()
        extra = ACCENT_ROWS[acc]
    else:
        rows = FONT.get(ch, FONT['?']).split()
    pix = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '#']
    if extra:
        pix += [(x, y - 2) for y, r in enumerate(extra) for x, c in enumerate(r) if c == '#']
    _glyph_cache[ch] = pix
    return pix


def text_w(s, sc=1):
    return len(s) * 6 * sc - sc


def draw_char(d, ch, x, y, sc, col, shadow=None, outline=None):
    if ch == ' ':
        return
    pix = glyph(ch)
    if outline:
        for px, py in pix:
            d.rectangle([x + px * sc - sc, y + py * sc - sc, x + px * sc + 2 * sc - 1, y + py * sc + 2 * sc - 1], fill=outline)
    if shadow:
        for px, py in pix:
            d.rectangle([x + px * sc + sc, y + py * sc + sc, x + px * sc + 2 * sc - 1, y + py * sc + 2 * sc - 1], fill=shadow)
    for px, py in pix:
        d.rectangle([x + px * sc, y + py * sc, x + px * sc + sc - 1, y + py * sc + sc - 1], fill=col)


def draw_text(d, s, x, y, sc=1, color=(255, 255, 255), shadow=(20, 0, 40), outline=None, wave=None, visible=None):
    for i, ch in enumerate(s):
        if visible is not None and i >= visible:
            break
        col = color(i) if callable(color) else color
        dy = int(round(wave(i))) if wave else 0
        draw_char(d, ch, x + i * 6 * sc, y + dy, sc, col, shadow, outline)


def draw_text_c(d, s, y, sc=1, **kw):
    draw_text(d, s, (W - text_w(s, sc)) // 2, y, sc, **kw)


# ----------------------------------------------------------------------------- moto + Lucy
OUTL = (25, 15, 35)
BODY, BODY_D, BODY_H = (235, 50, 140), (160, 25, 100), (255, 160, 215)
CHROME, CHROME_D = (205, 210, 230), (110, 110, 140)
TIRE = (30, 28, 40)
SEAT = (40, 30, 50)
HEADL = (255, 245, 160)
HELM, VISOR = (250, 250, 255), (70, 225, 255)
JACKET, JACKET_H = (35, 28, 55), (95, 85, 130)
JEANS = (60, 95, 195)
BOOT = (95, 55, 35)
HAIR, HAIR_H = (150, 65, 35), (215, 120, 65)

SPR = 80        # tamaño del lienzo del sprite
OX, OY = 15, 18  # desplazamiento: punto de diseño (25,22) -> centro (40,40)


def bike_sprite(t, sf, wheel_phase):
    """Moto vista de lado mirando a la derecha. sf = factor de velocidad 0..1."""
    im = Image.new('RGBA', (SPR, SPR), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return (int(round(x + OX)), int(round(y + OY)))

    def L(pts, col, w=1):
        d.line([P(*p) for p in pts], fill=col, width=w)

    def PG(pts, col):
        d.polygon([P(*p) for p in pts], fill=col)

    def E(x0, y0, x1, y1, col):
        d.ellipse([*P(x0, y0), *P(x1, y1)], fill=col)

    def R(x0, y0, x1, y1, col):
        d.rectangle([*P(x0, y0), *P(x1, y1)], fill=col)

    def wheel(cx, cy, ph):
        E(cx - 7, cy - 7, cx + 7, cy + 7, TIRE)
        E(cx - 5, cy - 5, cx + 5, cy + 5, (95, 95, 120))
        E(cx - 4, cy - 4, cx + 4, cy + 4, (45, 42, 62))
        for k in range(3):
            a = ph + k * math.pi / 3
            L([(cx - 4 * math.cos(a), cy - 4 * math.sin(a)), (cx + 4 * math.cos(a), cy + 4 * math.sin(a))], (175, 175, 200))
        E(cx - 1, cy - 1, cx + 1, cy + 1, CHROME)
        d.point(P(cx + 6 * math.cos(ph), cy + 6 * math.sin(ph)), fill=(100, 95, 125))

    # ruedas
    wheel(11, 24, wheel_phase)
    wheel(37, 24, wheel_phase + 1.0)
    # escape
    L([(22, 25), (3, 21)], CHROME, 2)
    R(1, 20, 2, 22, CHROME_D)
    # basculante
    L([(11, 24), (21, 22)], CHROME_D, 2)
    # motor
    R(18, 18, 26, 24, (70, 70, 92))
    for yy in (19, 21, 23):
        L([(19, yy), (25, yy)], CHROME_D)
    # horquilla y guardabarros
    L([(31, 11), (37, 24)], CHROME, 2)
    d.arc([*P(29, 15), *P(45, 33)], 200, 330, fill=BODY, width=2)
    # carenado / tanque
    PG([(9, 14), (17, 14), (17, 18), (12, 18)], BODY_D)
    PG([(16, 14), (27, 12), (31, 14), (29, 18), (17, 18)], BODY)
    L([(19, 14), (26, 13)], BODY_H)
    PG([(2, 12), (9, 13), (9, 16), (4, 15)], BODY)
    d.point(P(2, 13), fill=(255, 40, 40))
    d.point(P(3, 13), fill=(255, 120, 120))
    # asiento
    PG([(7, 13), (17, 13), (17, 15), (9, 15)], SEAT)
    # faro, manubrio, parabrisas
    E(31, 11, 35, 15, HEADL)
    d.point(P(34, 12), fill=(255, 255, 255))
    L([(28, 9), (31, 10)], CHROME)
    PG([(31, 9), (34, 6), (33, 11)], (150, 220, 255))

    # Lucy: pierna
    L([(13, 12), (22, 15)], JEANS, 4)
    L([(22, 15), (21, 20)], JEANS, 3)
    R(20, 20, 24, 22, BOOT)
    # torso
    PG([(10, 12), (15, 12), (22, 4), (18, 1)], JACKET)
    L([(15, 11), (20, 4)], JACKET_H)
    # pelo al viento (cola de caballo)
    amp = 0.4 + 1.4 * sf
    droop = (1 - sf) * 0.55
    pts = []
    for i in range(14):
        x = 19 - i * (0.75 + 0.35 * sf)
        y = 0 + i * (0.12 + droop) + math.sin(t * (4 + 12 * sf) - i * 0.7) * amp * (i / 13)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        w = 3 if i < 6 else 2 if i < 10 else 1
        L([pts[i], pts[i + 1]], HAIR, w)
    for i in range(0, 9):
        L([(pts[i][0], pts[i][1] - 1), (pts[i + 1][0], pts[i + 1][1] - 1)], HAIR_H)
    # brazo y guante
    L([(20, 4), (28, 9)], JACKET, 2)
    E(27, 8, 29, 10, OUTL)
    # casco
    E(18, -6, 27, 3, HELM)
    L([(18, -2), (24, -5)], BODY, 2)
    PG([(24, -2), (28, -2), (27, 1), (24, 1)], VISOR)
    d.point(P(25, -1), fill=(220, 255, 255))
    d.point(P(20, -4), fill=(255, 255, 255))
    return im


def bike_geom(ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def rot(px, py):
        return (px * ca + py * sa, -px * sa + py * ca)
    lowest = max(rot(-14, 2)[1], rot(12, 2)[1]) + 7
    return rot, lowest


def paste_bike(img, bx, ground, h, ang, t, sf, wphase, alpha=255):
    """Pega la moto; devuelve la posición del faro (para el haz de luz)."""
    spr = bike_sprite(t, sf, wphase)
    if ang % 360:
        spr = spr.rotate(ang, resample=Image.NEAREST, center=(40, 40))
    rot, lowest = bike_geom(ang)
    cx = bx + 14
    cy = ground - h - lowest
    if alpha < 255:
        a = np.array(spr)
        a[..., 3] = (a[..., 3].astype(np.uint16) * alpha // 255).astype(np.uint8)
        spr = Image.fromarray(a)
        img.alpha_composite(spr, (int(cx - 40), int(cy - 40))) if img.mode == 'RGBA' else img.paste(spr, (int(cx - 40), int(cy - 40)), spr)
    else:
        img.paste(spr, (int(cx - 40), int(cy - 40)), spr)
    hx, hy = rot(8, -9)
    return (cx + hx, cy + hy)


# ----------------------------------------------------------------------------- línea de tiempo
def speed_at(t):
    if t < 5.0:
        return 0.0
    if t < 6.5:
        return 6.0 * smooth((t - 5.0) / 1.5)
    if t < 28.0:
        return 6.0
    if t < 31.0:
        return 6.0 * (1 - smooth((t - 28.0) / 3.0))
    return 0.0


WORLD = np.zeros(NF + 2)
for _f in range(1, NF + 2):
    WORLD[_f] = WORLD[_f - 1] + speed_at((_f - 1) / FPS)


def world_at(t):
    f = int(round(t * FPS))
    return WORLD[min(max(f, 0), NF + 1)]


T_UP0, T_UP1, T_LAND = 19.03, 19.4, 21.0


def bike_pose(t):
    """(altura sobre el suelo, ángulo) — rampa, backflip y aterrizaje."""
    if t < T_UP0:
        return 0.0, 0.0
    if t < T_UP1:
        s = (t - T_UP0) / (T_UP1 - T_UP0)
        return 16 * s, 22 * s
    if t < T_LAND:
        s = (t - T_UP1) / (T_LAND - T_UP1)
        h = 16 * (1 - s) + 4 * 60 * s * (1 - s)
        ang = 22 + 338 * smooth(s)
        return h, ang
    if t < T_LAND + 0.3:
        s = (t - T_LAND) / 0.3
        return 3 * math.sin(math.pi * s), 0.0
    return 0.0, 0.0


ITEMS = [(7.0, 'L'), (8.0, 'heart'), (9.0, 'U'), (10.0, 'gift'),
         (11.0, 'C'), (12.0, 'heart'), (13.0, 'Y'), (14.0, 'gift')]
LETTER_T = {'L': 7.0, 'U': 9.0, 'C': 11.0, 'Y': 13.0}
SCORE_EV = [(7.0, 100), (8.0, 50), (9.0, 100), (10.0, 200), (11.0, 100), (12.0, 50),
            (13.0, 100), (14.0, 200), (14.4, 1000), (21.0, 5000), (31.3, 993099)]


def score_at(t):
    return int(sum(p * clamp((t - te) / (0.6 if p < 10000 else 1.8)) for te, p in SCORE_EV))


DIALOG = [
    (33.5, ["¡LUCY SUBIÓ DE NIVEL!", "+1 AÑO DE AVENTURAS ♥"]),
    (37.6, ["QUE TU CAMINO SIEMPRE", "VAYA A TODA VELOCIDAD"]),
    (41.7, ["Y LLENO DE ALEGRÍA ★", "¡ERES MUY ESPECIAL!"]),
]
DIALOG_END = 45.8
CPS = 22.0


# ----------------------------------------------------------------------------- fuegos artificiales
FW_COLS = [(255, 80, 160), (80, 220, 255), (255, 230, 90), (150, 255, 120), (200, 120, 255), (255, 140, 60)]


class Firework:
    def __init__(self, rng, tb, x, y, big=False):
        self.tb, self.x, self.y, self.big = tb, x, y, big
        self.col = rng.choice(FW_COLS)
        self.n = 70 if big else 40
        self.ang = np.array([rng.uniform(0, 2 * math.pi) for _ in range(self.n)])
        self.spd = np.array([rng.uniform(1.0, 3.2 if big else 2.4) for _ in range(self.n)])
        self.life = 1.8 if big else 1.3
        self.whistle = rng.random() < 0.5


def build_fireworks():
    rng = random.Random(42)
    fws = []
    t = 19.7
    while t < 31.0:
        fws.append(Firework(rng, t, rng.uniform(20, 300), rng.uniform(22, 80)))
        t += rng.uniform(0.25, 0.5)
    for x in (70, 160, 250):
        fws.append(Firework(rng, 21.0 + rng.uniform(0, 0.1), x, rng.uniform(25, 50), big=True))
    for x in (60, 260, 160):
        fws.append(Firework(rng, 31.3 + rng.uniform(0, 0.15), x, rng.uniform(20, 45), big=True))
    t = 31.9
    while t < 45.5:
        fws.append(Firework(rng, t, rng.choice([rng.uniform(20, 120), rng.uniform(200, 300)]), rng.uniform(60, 85)))
        t += rng.uniform(0.6, 1.1)
    t = 48.7
    while t < 52.0:
        fws.append(Firework(rng, t, rng.uniform(20, 300), rng.uniform(20, 70)))
        t += rng.uniform(0.3, 0.55)
    fws.append(Firework(rng, 49.0, 160, 35, big=True))
    return sorted(fws, key=lambda f: f.tb)


FIREWORKS = build_fireworks()


def draw_fireworks(arr, t):
    for fw in FIREWORKS:
        if t < fw.tb - 0.7 or t > fw.tb + fw.life:
            continue
        if t < fw.tb:  # cohete subiendo
            s = (t - (fw.tb - 0.7)) / 0.7
            se = 1 - (1 - s) ** 2
            rx = fw.x + math.sin(s * 9) * 1.2
            ry = lerp(125, fw.y, se)
            for k in range(5):
                yy = int(ry + k * 3)
                xx = int(rx)
                if 0 <= yy < H and 0 <= xx < W:
                    c = np.array((255, 220, 170)) * (1 - k / 5)
                    arr[yy, xx] = np.maximum(arr[yy, xx], c.astype(np.int16))
            continue
        a = (t - fw.tb) * FPS
        L = fw.life * FPS
        if a < 4:  # destello en el cielo
            arr[:120] += (np.array(fw.col) * 0.10 * (1 - a / 4) * (2 if fw.big else 1)).astype(np.int16)
        for lag, dim in ((0, 1.0), (2.0, 0.55), (4.0, 0.3)):
            aa = a - lag
            if aa < 0:
                continue
            fade = clamp(1 - aa / L)
            dist = fw.spd * (1 - 0.93 ** aa) / (1 - 0.93) * (1.35 if fw.big else 1.0)
            px = (fw.x + np.cos(fw.ang) * dist).astype(int)
            py = (fw.y + np.sin(fw.ang) * dist + 0.012 * aa * aa).astype(int)
            white = clamp(1 - aa / 6)
            col = np.array(lerpc(fw.col, (255, 255, 255), white)) * fade * dim
            ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            if aa > L * 0.55:  # chispeo
                rr = np.random.default_rng(int(t * 1000) + int(fw.x))
                ok &= rr.random(fw.n) > 0.4
            px, py = px[ok], py[ok]
            c = col.astype(np.int16)
            arr[py, px] = np.maximum(arr[py, px], c)
            if fw.big and lag == 0 and aa < L * 0.6:
                px2 = np.clip(px + 1, 0, W - 1)
                arr[py, px2] = np.maximum(arr[py, px2], c)


# ----------------------------------------------------------------------------- fondos
N_M = 1280
_xs = np.arange(N_M)


def periodic_noise(seed, kmax):
    rng = np.random.default_rng(seed)
    h = np.zeros(N_M)
    for k in range(1, kmax + 1):
        h += rng.uniform(0.3, 1) / k * np.sin(2 * np.pi * k * _xs / N_M + rng.uniform(0, 6.28))
    return (h - h.min()) / (h.max() - h.min())


MT_FAR = periodic_noise(1, 28) ** 1.3
MT_NEAR = periodic_noise(2, 14)

rng0 = random.Random(5)
STARS = [(rng0.randrange(W), rng0.randrange(0, 112), rng0.uniform(0, 6.28), rng0.uniform(0.5, 1.0)) for _ in range(110)]
BOOT_STARS = [(rng0.uniform(0, W), rng0.randrange(H), rng0.choice([0.3, 0.7, 1.5])) for _ in range(90)]


def make_city():
    rng = random.Random(3)
    Wc, Hc = 960, 46
    im = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 0
    wins = [(255, 210, 120), (255, 180, 90), (255, 120, 200), (120, 220, 255)]
    while x < Wc - 10:
        w = rng.randint(14, 30)
        h = rng.randint(12, 44)
        col = rng.choice([(48, 24, 78), (40, 20, 68), (58, 30, 88)])
        d.rectangle([x, Hc - h, min(Wc - 1, x + w - 1), Hc - 1], fill=col + (255,))
        if rng.random() < 0.3:
            d.line([(x + w // 2, Hc - h - 5), (x + w // 2, Hc - h)], fill=col + (255,))
            d.point((x + w // 2, Hc - h - 6), fill=(255, 60, 60, 255))
        for wy in range(Hc - h + 3, Hc - 3, 4):
            for wx in range(x + 2, x + w - 2, 3):
                if rng.random() < 0.42 and wx < Wc:
                    d.rectangle([wx, wy, min(Wc - 1, wx + 1), wy], fill=rng.choice(wins) + (255,))
        if rng.random() < 0.25 and h > 20:
            d.rectangle([x + 2, Hc - h + 4, min(Wc - 1, x + 3), Hc - h + 12], fill=(255, 70, 170, 255))
        x += w + rng.randint(0, 3)
    return np.array(im)


def make_palms():
    rng = random.Random(9)
    Wp, Hp = 640, 64
    im = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (22, 8, 36, 255)
    x = 30
    while x < Wp - 30:
        hgt = rng.randint(40, 56)
        lean = rng.uniform(-6, 6)
        pts = [(x + lean * (k / 10) ** 2, Hp - 1 - hgt * k / 10) for k in range(11)]
        for i in range(10):
            d.line([pts[i], pts[i + 1]], fill=col, width=3 if i < 6 else 2)
        tx, ty = pts[-1]
        for fa in np.linspace(-2.8, -0.3, 6):
            fp = []
            for k in range(8):
                r = k * 2.6
                fp.append((tx + math.cos(fa) * r * 1.3 * (1 if fa > -1.57 else 1),
                           ty + math.sin(fa) * r * 0.5 + 0.12 * k * k))
            d.line(fp, fill=col, width=2)
        x += rng.randint(90, 170)
    return np.array(im)


def make_road_tex():
    rng = np.random.default_rng(4)
    tex = np.zeros((38, 640, 3), np.int16)
    tex[:] = (46, 40, 66)
    n = rng.random((38, 640))
    tex[n > 0.93] = (62, 56, 86)
    tex[n < 0.04] = (36, 30, 54)
    return tex


CITY = make_city()
PALMS = make_palms()
ROAD = make_road_tex()


def blit_strip(arr, strip, off, y0):
    hs, ws = strip.shape[:2]
    cols = (np.arange(W) + int(off)) % ws
    sub = strip[:, cols]
    mask = sub[..., 3] > 0
    region = arr[y0:y0 + hs]
    region[mask] = sub[..., :3][mask]


def make_sky(p):
    top = lerpc((45, 20, 95), (6, 6, 26), p)
    mid = lerpc((205, 65, 135), (28, 16, 64), p)
    bot = lerpc((255, 175, 95), (72, 32, 105), p)
    arr = np.zeros((H, W, 3), np.int16)
    nb = 20
    bh = 6
    cols = []
    for b in range(nb):
        v = b / (nb - 1)
        cols.append(lerpc(top, mid, v / 0.6) if v < 0.6 else lerpc(mid, bot, (v - 0.6) / 0.4))
    for y in range(120):
        b = min(y // bh, nb - 1)
        arr[y] = cols[b]
        if y % bh == 0 and b > 0:  # tramado entre bandas
            arr[y, ::2] = cols[b - 1]
        if y % bh == 1 and b > 0:
            arr[y, 1::4] = cols[b - 1]
    arr[120:] = bot
    return arr, top


def draw_stars(arr, t, p):
    if p <= 0.02:
        return
    for (x, y, ph, br) in STARS:
        tw = 0.6 + 0.4 * math.sin(t * 3 + ph)
        v = p * br * tw
        if v > 0.25:
            c = int(255 * v)
            arr[y, x] = np.maximum(arr[y, x], (c, c, int(c * 0.95)))
            if br > 0.93 and v > 0.7:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < W and 0 <= y + dy < H:
                        arr[y + dy, x + dx] = np.maximum(arr[y + dy, x + dx], (c // 2, c // 2, c // 2))


def draw_sun(arr, t, p):
    if p >= 0.999:
        return
    cx, cy, r = 232, 64 + 76 * p, 30
    for dy in range(-r, r + 1):
        y = int(cy + dy)
        if y < 0 or y >= 120:
            continue
        if dy > 0 and ((dy + int(t * 8)) % 8) < min(4, 1 + dy // 8):
            continue
        hw = math.sqrt(max(0, r * r - dy * dy))
        x0, x1 = int(cx - hw), int(cx + hw) + 1
        arr[y, max(0, x0):min(W, x1)] = lerpc((255, 240, 120), (255, 60, 150), (dy + r) / (2 * r))


def draw_moon(arr, top, p):
    if p < 0.3:
        return
    k = smooth((p - 0.3) / 0.7)
    cx, cy, r = 52, 30, 9
    yy, xx = np.mgrid[0:H, 0:W]
    m1 = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    m2 = (xx - cx - 4) ** 2 + (yy - cy + 2) ** 2 <= r * r
    m = m1 & ~m2
    arr[m] = (np.array(lerpc(top, (245, 240, 205), k))).astype(np.int16)


def draw_mountains(arr, wpos, p):
    ys = np.arange(H)[:, None]
    cols = (np.arange(W) + int(wpos * 0.1)) % N_M
    top = (118 - (18 + 36 * MT_FAR[cols])).astype(int)
    mask = (ys >= top[None, :]) & (ys < 121)
    arr[mask] = lerpc((95, 40, 125), (30, 22, 64), p)
    arr[(ys == top[None, :]) & mask] = lerpc((255, 135, 175), (95, 95, 175), p)
    cols = (np.arange(W) + int(wpos * 0.22) + 400) % N_M
    top = (120 - (4 + 18 * MT_NEAR[cols])).astype(int)
    mask = (ys >= top[None, :]) & (ys < 121)
    arr[mask] = lerpc((72, 28, 98), (20, 14, 46), p)
    arr[(ys == top[None, :]) & mask] = lerpc((210, 85, 150), (60, 55, 125), p)


def draw_ground(arr, wpos, p):
    arr[120:132] = lerpc((62, 22, 84), (24, 10, 44), p)
    xs = np.arange(W)
    m = ((xs + int(wpos * 0.85)) % 20) == 0
    arr[121:132, m] = lerpc((190, 60, 165), (110, 50, 200), p)
    arr[126, :] = lerpc((120, 40, 130), (60, 30, 110), p)
    arr[120, :] = lerpc((255, 130, 175), (140, 80, 210), p)


def draw_road(arr, wpos):
    cols = (np.arange(W) + int(wpos)) % 640
    arr[132:170] = ROAD[:, cols]
    arr[132:134] = (255, 60, 170)
    m = ((np.arange(W) + int(wpos)) % 32) < 16
    arr[150:152, m] = (255, 225, 120)
    arr[170:172] = (60, 220, 255)
    arr[172:] = (22, 10, 32)


def add_glow(arr, x, y, r, col, inten):
    x0, x1 = max(0, int(x - r)), min(W, int(x + r + 1))
    y0, y1 = max(0, int(y - r)), min(H, int(y + r + 1))
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dist = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
    g = np.clip(1 - dist, 0, 1) ** 2 * inten
    g = np.floor(g * 5) / 5
    arr[y0:y1, x0:x1] += (g[..., None] * np.array(col)).astype(np.int16)


# ----------------------------------------------------------------------------- objetos
def draw_coin(d, x, y, letter, t):
    w = abs(math.cos(t * 5))
    hw = max(1, int(round(7 * w)))
    d.ellipse([x - hw, y - 7, x + hw, y + 7], fill=(250, 195, 40), outline=(140, 80, 10))
    if hw >= 5:
        d.ellipse([x - hw + 2, y - 5, x + hw - 2, y + 5], fill=(255, 228, 95))
        draw_char(d, letter, x - 2, y - 3, 1, (175, 60, 20))
    d.point((x - hw // 2, y - 5), fill=(255, 255, 255))


def draw_heart(d, x, y, t, sc=2):
    pulse = 1 if math.sin(t * 10) > 0 else 0
    draw_char(d, '♥', x - 5, y - 7 - pulse, sc, (255, 60, 100), shadow=None, outline=(90, 10, 40))
    d.point((x - 3, y - 3 - pulse), fill=(255, 200, 210))


def draw_gift(d, x, y):
    d.rectangle([x - 6, y - 4, x + 6, y + 6], fill=(80, 200, 255), outline=(20, 40, 90))
    d.rectangle([x - 1, y - 4, x + 1, y + 6], fill=(255, 80, 160))
    d.rectangle([x - 7, y - 7, x + 7, y - 4], fill=(110, 225, 255), outline=(20, 40, 90))
    d.rectangle([x - 1, y - 7, x + 1, y - 4], fill=(255, 80, 160))
    d.ellipse([x - 6, y - 11, x - 1, y - 7], outline=(255, 80, 160))
    d.ellipse([x + 1, y - 11, x + 6, y - 7], outline=(255, 80, 160))


def draw_sparkle(d, x, y, age, col):
    r = age * 45
    for k in range(8):
        a = k * math.pi / 4 + age * 3
        sx, sy = x + math.cos(a) * r, y + math.sin(a) * r
        c = col if (k + int(age * 20)) % 2 else (255, 255, 255)
        d.point((sx, sy), fill=c)
        if age < 0.3:
            d.point((sx + 1, sy), fill=c)
            d.point((sx, sy + 1), fill=c)


def draw_cake(d, cx, base, t):
    """Pastel de 3 pisos. Devuelve posiciones de las llamas."""
    d.rectangle([cx - 58, base - 3, cx + 58, base], fill=(215, 220, 238))
    d.line([(cx - 58, base), (cx + 58, base)], fill=(120, 120, 150))
    tiers = [(98, 28, (255, 170, 200), (230, 115, 165)),
             (74, 20, (160, 235, 210), (95, 195, 165)),
             (50, 18, (205, 170, 255), (155, 115, 225))]
    sprink = [(255, 80, 80), (255, 230, 80), (80, 200, 255), (255, 255, 255), (120, 255, 120)]
    y = base - 3
    for i, (w, h, c, cd) in enumerate(tiers):
        x0 = cx - w // 2
        x1 = x0 + w - 1
        y0 = y - h
        d.rectangle([x0, y0, x1, y - 1], fill=c)
        d.rectangle([x0, y - 4, x1, y - 1], fill=cd)
        d.rectangle([x1 - 2, y0, x1, y - 1], fill=cd)
        d.rectangle([x0 - 1, y0, x1 + 1, y0 + 2], fill=(255, 250, 245))
        for k, xx in enumerate(range(x0, x1 + 1, 3)):
            ln = (k * 7 + i * 3) % 5
            if ln:
                d.line([(xx, y0 + 3), (xx, y0 + 2 + ln)], fill=(255, 250, 245))
        if i > 0:
            rng = random.Random(i * 11)
            for _ in range(w // 3):
                d.point((rng.randint(x0 + 2, x1 - 4), rng.randint(y0 + 8, y - 6)), fill=rng.choice(sprink))
        else:
            draw_text(d, "LUCY", cx - text_w("LUCY", 2) // 2, y0 + 8, 2, (255, 255, 255), shadow=(200, 60, 130))
            for hx in (x0 + 7, x1 - 11):
                draw_char(d, '♥', hx, y0 + 12, 1, (255, 70, 120), shadow=None)
        y = y0
    flames = []
    f = int(t * FPS)
    for k, ox in enumerate((-16, -8, 0, 8, 16)):
        x = cx + ox - 1
        d.rectangle([x, y - 10, x + 2, y - 1], fill=(255, 255, 255))
        for yy in range(y - 10, y, 3):
            d.line([(x, yy), (x + 2, yy)], fill=rainbow(k / 5, 0.6))
        fl = 3 + ((f // 3 + k * 5) % 3 == 0)
        sway = ((f // 4 + k) % 3) - 1
        d.ellipse([x - 1 + sway * 0, y - 11 - fl - 1, x + 3, y - 11], fill=(255, 150, 40))
        d.line([(x + 1 + sway, y - 12 - fl), (x + 1, y - 12)], fill=(255, 245, 160))
        d.point((x + 1, y - 11 - fl - 2), fill=(255, 220, 90))
        flames.append((x + 1, y - 13))
    return flames


# ----------------------------------------------------------------------------- escenas
def overlay_color(arr, col, a):
    if a <= 0:
        return arr
    return (arr * (1 - a) + np.array(col) * a).astype(np.int16)


def scene_boot(t):
    arr = np.zeros((H, W, 3), np.int16)
    arr[:] = (10, 8, 30)
    for (x, y, s) in BOOT_STARS:
        xx = int((x - t * s * 40) % W)
        c = int(90 + 120 * (s / 1.5))
        arr[y, xx] = (c, c, min(255, c + 30))
    arr[173:175] = (255, 60, 170)
    arr[175:] = (25, 10, 40)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    logo = "LUCY 64"
    x0 = (W - text_w(logo, 6)) // 2
    for i, ch in enumerate(logo):
        if ch == ' ':
            continue
        ti = 0.3 + i * 0.16
        if t < ti:
            continue
        s = clamp((t - ti) / 0.5)
        yy = int(lerp(-60, 34, ease_out_back(s)))
        if i < 4:
            col = rainbow(i / 4 + t * 0.15)
        else:
            col = lerpc((255, 200, 40), (255, 255, 255), 0.5 + 0.5 * math.sin(t * 9 + i))
        draw_char(d, ch, x0 + i * 36, yy, 6, col, shadow=(60, 0, 80), outline=(20, 0, 30))
    if t > 1.8:
        draw_text_c(d, "EDICIÓN CUMPLEAÑOS", 92, 2, color=(255, 255, 255), shadow=(160, 30, 120),
                    visible=int((t - 1.8) * 25))
    if 2.6 < t < 4.4:
        on = ((t - 2.6) % 0.75) < 0.5 if t < 4.0 else int(t * FPS) % 4 < 2
        if on:
            draw_text_c(d, "PRESS START", 118, 2, color=(255, 230, 90), shadow=(120, 60, 0))
    # mini-moto cruzando
    if 0.5 < t < 4.6:
        bx = -50 + (t - 0.5) * 105
        paste_bike(img, bx, 172, 0, 8 * smooth((t - 1.5) / 0.4) * (1 - smooth((t - 3.0) / 0.4)), t, 1.0, -t * 18)
    out = np.asarray(img).astype(np.int16)
    if t > 4.4:
        out = overlay_color(out, (255, 255, 255), smooth((t - 4.4) / 0.6))
    return out


def scene_ride(t, overlay=True):
    f = int(round(t * FPS))
    p = smooth((t - 15.0) / 4.5)
    wpos = world_at(t)
    sp = speed_at(t)
    sf = sp / 6.0
    arr, top = make_sky(p)
    draw_stars(arr, t, p)
    draw_sun(arr, t, p)
    draw_moon(arr, top, p)
    draw_fireworks(arr, t)
    draw_mountains(arr, wpos, p)
    blit_strip(arr, CITY, wpos * 0.4, 121 - CITY.shape[0])
    blit_strip(arr, PALMS, wpos * 0.7, 132 - PALMS.shape[0])
    draw_ground(arr, wpos, p)
    draw_road(arr, wpos)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    # rampa
    ramp_r = world_at(T_UP1) + BX - wpos
    if -60 < ramp_r < W + 60:
        rl = ramp_r - 40
        d.polygon([(rl, GROUND), (ramp_r, GROUND), (ramp_r, GROUND - 16)], fill=(240, 185, 40), outline=(90, 50, 10))
        for k in range(1, 5):
            xx = rl + k * 8
            d.line([(xx, GROUND), (xx, GROUND - 16 * (k * 8) / 40)], fill=(40, 30, 50))
        d.rectangle([ramp_r - 1, GROUND - 16, ramp_r + 1, GROUND], fill=(90, 50, 10))

    # pastel
    cake_x = WORLD[min(NF + 1, int(31.0 * FPS) + 2)] + 205 - wpos
    flames = []
    if cake_x < W + 70:
        flames = draw_cake(d, int(cake_x), GROUND + 2, t)

    # objetos coleccionables
    for tc, kind in ITEMS:
        ix = world_at(tc) + BX + 30 - wpos
        iy = 132 + 2 * math.sin(t * 4 + tc)
        if t < tc:
            if -10 < ix < W + 10:
                if kind == 'heart':
                    draw_heart(d, ix, iy, t)
                elif kind == 'gift':
                    draw_gift(d, int(ix), int(iy))
                else:
                    draw_coin(d, int(ix), int(iy), kind, t)
        elif t < tc + 0.9:
            age = t - tc
            col = (255, 220, 60) if kind not in ('heart', 'gift') else (255, 90, 160)
            draw_sparkle(d, BX + 30, 132, age, col)
            label = {'heart': "+50", 'gift': "+200"}.get(kind, "+100")
            draw_text(d, label, BX + 22, int(118 - age * 30), 1, (255, 255, 255), shadow=(120, 0, 80))

    # sombra, humo, líneas de velocidad
    h, ang = bike_pose(t)
    sw = int(22 - h * 0.15)
    if sw > 4:
        d.ellipse([BX + 14 - sw, GROUND - 1, BX + 14 + sw, GROUND + 2], fill=(25, 20, 40))
    if t > 5.0 and h == 0:
        for k in range(8):
            et = (math.floor(t * 10) - k) / 10
            age = t - et
            if age > 0.8 or et < 5.0:
                continue
            ex = BX - 9 - age * (speed_at(et) * FPS * 0.55 + 12)
            ey = GROUND - 10 - age * 10
            r = 1 + age * 4
            c = int(lerp(200, 90, age / 0.8))
            d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(c, c - 10, c + 10))
    if sp > 4 and t < 28.5:
        rr = random.Random(f)
        for _ in range(5):
            ly = rr.randint(112, 158)
            lx = rr.randint(0, BX - 6)
            d.line([(lx, ly), (lx + rr.randint(6, 18), ly)], fill=rr.choice([(255, 255, 255), (255, 170, 220), (160, 230, 255)]))

    # estelas del backflip
    wph = -wpos / 7.0
    if T_UP1 < t < T_LAND:
        for lag, al in ((0.10, 70), (0.05, 130)):
            hh, aa = bike_pose(t - lag)
            ghost = bike_sprite(t, sf, wph).rotate(aa, resample=Image.NEAREST, center=(40, 40))
            g = np.array(ghost)
            g[..., :3] = (g[..., :3] * 0.4 + np.array((255, 120, 220)) * 0.6).astype(np.uint8)
            g[..., 3] = (g[..., 3].astype(np.uint16) * al // 255).astype(np.uint8)
            rot, lowest = bike_geom(aa)
            base = img.convert('RGBA')
            base.alpha_composite(Image.fromarray(g), (int(BX + 14 - 40), int(GROUND - hh - lowest - 40)))
            img = base.convert('RGB')
            d = ImageDraw.Draw(img)
    headlight = paste_bike(img, BX, GROUND, h, ang, t, sf, wph)

    # polvo al aterrizar
    if T_LAND <= t < T_LAND + 0.7:
        age = t - T_LAND
        rr = random.Random(77)
        for _ in range(26):
            vx, vy = rr.uniform(-60, 40), rr.uniform(-40, -10)
            px = BX + 14 + vx * age
            py = GROUND + vy * age + 60 * age * age
            if py <= GROUND + 2:
                d.point((px, py), fill=(200, 170, 150) if rr.random() < 0.5 else (255, 230, 200))

    # confeti
    if t > 31.3:
        rr = random.Random(123)
        for _ in range(110):
            ts = rr.uniform(31.3, 45.0)
            v = rr.uniform(22, 45)
            x0 = rr.uniform(0, W)
            amp = rr.uniform(3, 9)
            fr = rr.uniform(2, 4)
            col = rainbow(rr.random(), 0.65)
            if t < ts:
                continue
            y = -4 + v * (t - ts)
            if y > GROUND + 12:
                continue
            x = x0 + amp * math.sin(fr * (t - ts) + x0)
            if (f + int(x0)) % 6 < 3:
                d.rectangle([x, y, x + 1, y], fill=col)
            else:
                d.rectangle([x, y, x, y + 1], fill=col)

    # luces (glow)
    out = np.asarray(img).astype(np.int16)
    if p > 0.05 and t < 46:
        hx, hy = headlight
        add_glow(out, hx, hy, 10, (255, 240, 170), 0.9 * p)
        if ang % 360 < 30 or ang % 360 > 330:
            for k in range(1, 5):
                add_glow(out, hx + k * 14, hy + k * 2.5, 6 + k * 3, (255, 235, 160), 0.45 * p / k)
    for (fx, fy) in flames:
        add_glow(out, fx, fy, 9, (255, 170, 60), 0.5 + 0.3 * p)
    if not overlay:
        return out

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    draw_ui(d, t)
    out = np.asarray(img).astype(np.int16)
    if t < 5.6:
        out = overlay_color(out, (255, 255, 255), 1 - smooth((t - 5.0) / 0.6))
    return out


def draw_ui(d, t):
    # HUD
    if 5.4 < t < 45.9:
        draw_text(d, "1P LUCY", 6, 5, 1, (255, 255, 255), shadow=(40, 0, 60))
        x = (W - text_w("L U C Y", 1)) // 2
        for i, ch in enumerate("LUCY"):
            got = t >= LETTER_T[ch]
            if got:
                big = 14.4 < t < 16.0 and int(t * 10) % 2
                col = (255, 255, 255) if big else rainbow(i / 4 + t * 0.5)
            else:
                col = (85, 80, 110)
            draw_char(d, ch, x + i * 12, 5, 1, col, shadow=(40, 0, 60))
        sc = "SCORE %06d" % min(999999, score_at(t))
        draw_text(d, sc, W - 6 - text_w(sc, 1), 5, 1, (255, 230, 90), shadow=(90, 40, 0))

    # banners
    if 5.4 < t < 6.9:
        draw_text_c(d, "RUTA DEL CUMPLE", 44, 2, color=(255, 255, 255), shadow=(150, 30, 120),
                    visible=int((t - 5.4) * 30))
        if t > 5.9:
            draw_text_c(d, "JUGADOR 1: LUCY", 64, 1, color=(255, 230, 90))
    if 6.9 < t < 8.0:
        s = clamp((t - 6.9) / 0.3)
        sc = 1 + int(2 * ease_out_back(s) + 0.5)
        sc = max(1, min(3, sc))
        draw_text_c(d, "¡A RODAR!", 48, sc, color=rainbow(t), shadow=(40, 0, 60), outline=(40, 0, 60))
    if 14.4 < t < 16.2:
        draw_text_c(d, "¡L-U-C-Y COMPLETO!", 40, 2, color=lambda i: rainbow(i / 18 + t), shadow=(40, 0, 60),
                    wave=lambda i: 2 * math.sin(t * 10 + i * 0.6))
        draw_text_c(d, "BONUS +1000", 62, 1, color=(255, 230, 90))
    if 17.3 < t < 18.9 and int(t * 6) % 2 == 0:
        draw_text_c(d, "¡SALTO DE CUMPLEAÑOS!", 44, 2, color=(255, 230, 90), shadow=(130, 40, 0), outline=(40, 0, 20))
    if 19.9 < t < 21.0:
        draw_text_c(d, "¡BACKFLIP!", 30, 3, color=rainbow(t * 2), shadow=(40, 0, 60), outline=(40, 0, 60))
    if T_LAND < t < T_LAND + 1.0:
        draw_text(d, "+5000", BX + 2, int(110 - (t - T_LAND) * 25), 1, (255, 255, 255), shadow=(120, 0, 80))

    # título gigante
    T0 = 21.0
    if T0 < t < 29.6:
        yoff = -int(((t - 28.5) / 1.0) ** 2 * 140) if t > 28.5 else 0
        line1 = "¡FELIZ CUMPLEAÑOS"
        sc = 3
        x0 = (W - text_w(line1, sc)) // 2
        for i, ch in enumerate(line1):
            ti = T0 + i * 0.05
            if t < ti:
                continue
            s = clamp((t - ti) / 0.35)
            dy = (1 - ease_out_back(s)) * -40 + 2 * math.sin(t * 5 + i * 0.5) * s
            draw_char(d, ch, x0 + i * 18, int(28 + dy + yoff), sc, rainbow(i / len(line1) + t * 0.3),
                      shadow=(30, 0, 40), outline=(30, 0, 40))
        line2 = "LUCY!"
        sc = 6
        x0 = (W - text_w(line2, sc)) // 2
        for i, ch in enumerate(line2):
            ti = T0 + 1.0 + i * 0.15
            if t < ti:
                continue
            s = clamp((t - ti) / 0.45)
            dy = (1 - ease_out_back(s)) * -80 + 3 * math.sin(t * 4 + i * 0.9) * s
            pulse = 0.5 + 0.5 * math.sin(t * 6 + i)
            col = lerpc(rainbow(i / 5 + t * 0.2), (255, 255, 255), 0.25 * pulse)
            draw_char(d, ch, x0 + i * 36, int(60 + dy + yoff), sc, col, shadow=(30, 0, 40), outline=(30, 0, 40))
        if t > T0 + 1.8 and yoff == 0:
            rr = random.Random(int(t * 8))
            for _ in range(6):
                sx, sy = rr.randint(70, 250), rr.randint(56, 104)
                c = rainbow(rr.random(), 0.3)
                d.point((sx, sy), fill=c)
                d.point((sx - 1, sy), fill=c)
                d.point((sx + 1, sy), fill=c)
                d.point((sx, sy - 1), fill=c)
                d.point((sx, sy + 1), fill=c)

    # level up
    if 31.3 < t < 33.5:
        col = (255, 235, 80) if int(t * FPS) % 6 < 3 else (255, 255, 255)
        s = "¡LEVEL UP!"
        x0 = (W - text_w(s, 4)) // 2
        for i, ch in enumerate(s):
            ti = 31.3 + i * 0.04
            if t < ti:
                continue
            dy = (1 - ease_out_back(clamp((t - ti) / 0.3))) * -40
            draw_char(d, ch, x0 + i * 24, int(18 + dy), 4, col, shadow=(120, 40, 0), outline=(40, 10, 0))
        if t > 31.8:
            draw_text_c(d, "PUNTUACIÓN MÁXIMA", 58, 1, color=rainbow(t * 2))

    # diálogo estilo RPG
    for k, (ts, lines) in enumerate(DIALOG):
        te = DIALOG[k + 1][0] if k + 1 < len(DIALOG) else DIALOG_END
        if not (ts <= t < te):
            continue
        open_s = clamp((t - ts) / 0.15) if k == 0 else 1
        bx0, bx1, by0, by1 = 10, 310, 6, 56
        cyc = (by0 + by1) // 2
        hh = int((by1 - by0) / 2 * open_s)
        d.rectangle([bx0, cyc - hh, bx1, cyc + hh], fill=(18, 18, 58), outline=(255, 255, 255))
        if hh > 3:
            d.rectangle([bx0 + 2, cyc - hh + 2, bx1 - 2, cyc + hh - 2], outline=(110, 110, 210))
        if open_s < 1:
            continue
        n = int((t - ts - 0.15) * CPS)
        l1, l2 = lines
        draw_text(d, l1, 22, 15, 2, (255, 255, 255), shadow=(60, 60, 120), visible=max(0, n))
        draw_text(d, l2, 22, 34, 2, (255, 225, 120), shadow=(90, 60, 20), visible=max(0, n - len(l1)))
        if n > len(l1) + len(l2) and int(t * 4) % 2 == 0:
            draw_char(d, '▼', 294, 44, 1, (255, 255, 255), shadow=None)


def scene_menu(t):
    base = scene_ride(t, overlay=False)
    k = 1 - 0.65 * smooth((t - 45.9) / 0.3)
    base = (base * k).astype(np.int16)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([50, 46, 270, 126], fill=(15, 12, 45), outline=(255, 255, 255))
    d.rectangle([52, 48, 268, 124], outline=(255, 90, 180))
    draw_text_c(d, "¿JUGAR OTRO AÑO?", 62, 2, color=(255, 255, 255), shadow=(150, 30, 120))
    sel = int(t * FPS) % 4 < 2 if t > 48.1 else True
    if sel or t < 48.1:
        draw_text(d, "SÍ", 108, 96, 2, (255, 230, 90) if t < 48.1 else rainbow(t * 3), shadow=(120, 60, 0))
    if t < 47.4:
        shake = int(2 * math.sin(t * 60)) if t > 47.1 else 0
        draw_text(d, "NO", 190 + shake, 96, 2, (200, 200, 220), shadow=(60, 60, 90))
    elif t < 48.4:
        a = t - 47.4
        draw_text(d, "NO", 190 + int(a * 30), int(96 + 160 * a * a - 30 * a), 2, (200, 200, 220), shadow=(60, 60, 90))
    cur_x = 92 if (t < 46.8 or t >= 47.8) else 174
    if int(t * 3) % 2 == 0 or t > 48.1:
        draw_char(d, '►', cur_x, 96, 2, (255, 90, 160), shadow=None)
    out = np.asarray(img).astype(np.int16)
    if t > 48.3:
        out = overlay_color(out, (255, 255, 255), smooth((t - 48.3) / 0.2))
    return out


def scene_final(t):
    arr, top = make_sky(1.0)
    draw_stars(arr, t, 1.0)
    draw_fireworks(arr, t)
    arr[161:163] = (255, 60, 170)
    arr[163:] = (22, 10, 32)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    beat = 1 if math.sin(t * 7) > 0.3 else 0
    hs = 4 + beat
    draw_char(d, '♥', (W - 5 * hs) // 2, 14 - beat * 2, hs, (255, 60, 110), shadow=None, outline=(90, 0, 40))
    draw_text_c(d, "FELIZ CUMPLEAÑOS", 54, 2, color=(255, 255, 255), shadow=(150, 30, 120))
    draw_text_c(d, "LUCY", 76, 6, color=lambda i: rainbow(i / 4 + t * 0.4), shadow=(30, 0, 40),
                outline=(30, 0, 40), wave=lambda i: 3 * math.sin(t * 5 + i * 0.9))
    bx = -50 + (t - 48.5) * 95
    paste_bike(img, bx, 161, 0, 0, t, 1.0, -t * 18)
    draw_text_c(d, "♥ CONTINUARÁ... ♥", 168, 1, color=(255, 200, 230), shadow=(60, 0, 60))
    out = np.asarray(img).astype(np.int16)
    if t < 49.0:
        out = overlay_color(out, (255, 255, 255), 1 - smooth((t - 48.5) / 0.5))
    if t > 52.2:
        out = overlay_color(out, (0, 0, 0), smooth((t - 52.2) / 0.8))
    return out


def render(f):
    t = f / FPS
    if t < 5.0:
        return scene_boot(t)
    if t < 45.9:
        return scene_ride(t)
    if t < 48.5:
        return scene_menu(t)
    return scene_final(t)


# ----------------------------------------------------------------------------- música chiptune
SR = 44100
BUF = np.zeros(int(SR * (DUR + 2)))
NRNG = np.random.default_rng(1)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def add(start, sig):
    i = int(start * SR)
    if i < 0:
        return
    n = min(len(sig), len(BUF) - i)
    BUF[i:i + n] += sig[:n]


def envelope(n, a=0.004, r=0.025, decay=0.0):
    tt = np.arange(n) / SR
    e = np.ones(n)
    na = max(1, min(n // 2, int(a * SR)))
    nr = max(1, min(n // 2, int(r * SR)))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    if decay:
        e *= np.exp(-tt * decay)
    return e


def sq(f, dur, vol=0.1, duty=0.5, decay=0.0, vib=0.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    freq = np.full(n, f)
    if vib:
        freq = f * (1 + vib * np.sin(2 * np.pi * 5.5 * tt) * np.clip((tt - 0.12) / 0.2, 0, 1))
    ph = np.cumsum(freq) / SR
    w = np.where((ph % 1) < duty, 1.0, -1.0)
    return w * envelope(n, decay=decay) * vol


def tri(f, dur, vol=0.15, decay=0.0):
    n = int(dur * SR)
    ph = np.arange(n) * f / SR
    w = 2 * np.abs(2 * (ph % 1) - 1) - 1
    w = np.round(w * 8) / 8  # triángulo 4-bit
    return w * envelope(n, decay=decay) * vol


def bell(f, dur, vol=0.1):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.5) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 7)
    return w * envelope(n, a=0.002, r=0.05) * vol


def noise(dur, vol, decay, smooth_k=1):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    w = NRNG.uniform(-1, 1, n)
    if smooth_k > 1:
        w = np.convolve(w, np.ones(smooth_k) / smooth_k, mode='same') * math.sqrt(smooth_k) * 0.7
    return w * np.exp(-tt * decay) * vol


def kick(vol=0.35):
    n = int(0.18 * SR)
    tt = np.arange(n) / SR
    f = 45 + 120 * np.exp(-tt * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 16) * vol


def snare(vol=0.12):
    w = noise(0.16, vol, 22)
    w[:int(0.06 * SR)] += tri(190, 0.06, vol * 0.6, decay=40)
    return w


def hat(vol=0.035):
    w = noise(0.05, 1.0, 80)
    return np.diff(np.concatenate([[0], w])) * vol


def slide(f0, f1, dur, vol, duty=0.5):
    n = int(dur * SR)
    freq = f0 * (f1 / f0) ** (np.arange(n) / n)
    ph = np.cumsum(freq) / SR
    return np.where((ph % 1) < duty, 1.0, -1.0) * envelope(n) * vol


HB = [(67, .75), (67, .25), (69, 1), (67, 1), (72, 1), (71, 2), (67, .75), (67, .25), (69, 1), (67, 1),
      (74, 1), (72, 2), (67, .75), (67, .25), (79, 1), (76, 1), (72, 1), (71, 1), (69, 1), (77, .75), (77, .25),
      (76, 1), (72, 1), (74, 1), (72, 3)]
CHORDS = {'C': [60, 64, 67], 'G': [55, 59, 62, 65], 'F': [53, 57, 60]}
ROOTS = {'C': 36, 'G': 31, 'F': 29}
BARS = ['C', 'G', 'G', 'C', 'C', 'F', 'G', 'C']


def play_hb(start, beat, tr=0, style='rock', harmony=False):
    t = start
    for n, b in HB:
        dur = b * beat
        if style == 'box':
            add(t, bell(midi(n + tr + 12), dur + 0.6, 0.13))
        else:
            add(t, sq(midi(n + tr), dur * 0.92, 0.10, duty=0.5, vib=0.006 if b >= 2 else 0))
            if harmony:
                add(t, sq(midi(n + tr - 12), dur * 0.92, 0.05, duty=0.25))
                add(t, sq(midi(n + tr + 4), dur * 0.85, 0.025, duty=0.125))
        t += dur
    for i, ch in enumerate(BARS):
        b0 = start + beat * (1 + 3 * i)
        root = ROOTS[ch] + tr
        tones = [x + tr for x in CHORDS[ch]]
        if style == 'box':
            add(b0, tri(midi(root + 12), beat * 0.95, 0.10, decay=2))
            for k in (1, 2):
                for j, tn in enumerate(tones[:3]):
                    add(b0 + k * beat + j * 0.02, bell(midi(tn), beat, 0.035))
            continue
        pat = [0, 7, 12, 7, 0, 7]
        for k in range(6):
            add(b0 + k * beat / 2, tri(midi(root + pat[k]), beat / 2 * 0.9, 0.16))
        for k in range(12):
            add(b0 + k * beat / 4, sq(midi(tones[k % len(tones)] + 12), beat / 4 * 0.8, 0.022, duty=0.125))
        add(b0, kick())
        add(b0 + beat * 1.5, kick(0.25))
        add(b0 + beat, snare())
        add(b0 + beat * 2, snare(0.09))
        for k in range(6):
            add(b0 + k * beat / 2, hat())


def build_audio(path):
    # arranque
    for i, n in enumerate([60, 64, 67, 72, 76, 79, 84]):
        add(0.3 + i * 0.07, sq(midi(n), 0.12, 0.08, duty=0.25))
        add(0.3 + i * 0.07, tri(midi(n - 12), 0.12, 0.10))
    add(1.0, sq(midi(84), 0.5, 0.07, duty=0.5, decay=4, vib=0.01))
    add(1.0, sq(midi(79), 0.5, 0.05, duty=0.25, decay=4))
    for k, n in enumerate([72, 76, 79]):
        add(1.3 + k * 0.06, bell(midi(n + 12), 0.8, 0.06))
    for k in range(int((4.3 - 1.8) * 25)):  # tecleo del subtítulo
        if k < 18:
            add(1.8 + k / 25, sq(1400, 0.015, 0.025))
    add(4.0, sq(midi(84), 0.06, 0.09))
    add(4.08, sq(midi(96), 0.06, 0.09))
    add(4.2, sq(midi(84), 0.06, 0.09))
    add(4.28, sq(midi(96), 0.15, 0.09, decay=8))
    add(4.4, noise(0.6, 0.12, 4, smooth_k=6))

    # motor
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    fr = np.zeros(n)
    amp = np.zeros(n)
    m = (tt > 0.5) & (tt < 4.5)
    fr[m], amp[m] = 55, 0.018
    m = (tt >= 5.0) & (tt < 6.5)
    fr[m] = 32 + 48 * ((tt[m] - 5.0) / 1.5) ** 0.6
    amp[m] = 0.05
    m = (tt >= 6.5) & (tt < 28)
    fr[m] = 78 + 3 * np.sin(tt[m] * 2.3)
    amp[m] = 0.04
    m = (tt >= T_UP0) & (tt < T_LAND)
    fr[m] = 115
    m = (tt >= 28) & (tt < 31)
    fr[m] = 78 - 46 * ((tt[m] - 28) / 3)
    amp[m] = 0.04
    m = (tt >= 31) & (tt < 34)
    fr[m] = 32
    amp[m] = 0.03 * (1 - (tt[m] - 31) / 3)
    ph = np.cumsum(fr) / SR
    eng = (np.where((ph % 1) < 0.3, 1.0, -1.0) + 0.5 * np.where((ph * 0.5 % 1) < 0.5, 1.0, -1.0))
    eng = np.convolve(eng, np.ones(10) / 10, mode='same') * amp
    BUF[:n] += eng

    # estrofa 1
    play_hb(5.4, 0.4, 0, 'rock')
    # objetos
    for tc, kind in ITEMS:
        if kind == 'heart':
            for i, nn in enumerate([84, 88, 91, 96]):
                add(tc + i * 0.045, sq(midi(nn), 0.06, 0.07, duty=0.25))
        elif kind == 'gift':
            for i, nn in enumerate([79, 84, 88, 91, 96, 100]):
                add(tc + i * 0.04, sq(midi(nn), 0.05, 0.07, duty=0.25))
        else:
            add(tc, sq(988, 0.07, 0.08))
            add(tc + 0.07, sq(1319, 0.35, 0.08, decay=7))
    for i, nn in enumerate([72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 89, 91, 93, 95, 96]):
        add(14.4 + i * 0.035, sq(midi(nn), 0.05, 0.07, duty=0.25))
    for nn in (84, 88, 91):
        add(14.95, sq(midi(nn), 0.5, 0.05, decay=4))
    # puente
    beat = 0.4
    for k in range(20):
        tb = 15.4 + k * beat / 2
        root = 36 if (k // 4) % 2 == 0 else 31
        add(tb, tri(midi(root + (12 if k % 2 else 0)), beat / 2 * 0.9, 0.17))
        add(tb, hat())
        if k % 2 == 0:
            add(tb, kick(0.3))
        add(tb, sq(midi(60 + k), beat / 2 * 0.8, 0.035, duty=0.125))
    for k in range(int(1.2 / 0.05)):
        add(18.2 + k * 0.05, snare(0.04 + 0.1 * k / 24))
    add(19.03, slide(150, 1600, 1.5, 0.06, duty=0.25))
    add(19.9, noise(0.6, 0.06, 2, smooth_k=3) * np.sin(np.linspace(0, math.pi, int(0.6 * SR))))
    # aterrizaje + estrofa 2
    add(T_LAND, kick(0.5))
    add(T_LAND, noise(1.6, 0.2, 3, smooth_k=2))
    play_hb(21.0, 0.4, 2, 'rock', harmony=True)
    # level up
    for i, nn in enumerate([72, 76, 79, 84, 88, 91, 96]):
        add(31.3 + i * 0.06, sq(midi(nn), 0.08, 0.08, duty=0.25))
    for nn in (84, 88, 91):
        add(31.75, sq(midi(nn), 0.9, 0.05, vib=0.01, decay=1.5))
    add(31.75, tri(midi(48), 0.9, 0.18, decay=1.5))
    for i, nn in enumerate([79, 81, 83]):
        add(32.6 + i * 0.1, sq(midi(nn), 0.09, 0.07))
    add(32.9, sq(midi(84), 0.6, 0.08, vib=0.012, decay=2))
    add(32.9, sq(midi(88), 0.6, 0.04, decay=2))
    add(31.3, noise(1.5, 0.14, 3, smooth_k=2))
    # caja musical
    play_hb(33.5, 0.5, 0, 'box')
    # tecleo de diálogos
    for k, (ts, lines) in enumerate(DIALOG):
        txt = lines[0] + lines[1]
        for i, ch in enumerate(txt):
            if ch != ' ':
                add(ts + 0.15 + (i + 1) / CPS, sq(1046 if i % 2 else 988, 0.018, 0.022, duty=0.25))
    # fuegos artificiales
    for fw in FIREWORKS:
        if fw.whistle:
            add(fw.tb - 0.7, slide(500, 1400, 0.6, 0.012, duty=0.5))
        add(fw.tb, noise(0.7, 0.16 if fw.big else 0.09, 7, smooth_k=12))
        crack = np.zeros(int(0.8 * SR))
        idx = NRNG.integers(int(0.2 * SR), len(crack) - 200, 30)
        for ii in idx:
            crack[ii:ii + 120] += NRNG.uniform(-1, 1, 120) * np.exp(-np.arange(120) / 30)
        add(fw.tb, crack * (0.04 if fw.big else 0.025))
    # menú final
    add(46.8, sq(1200, 0.04, 0.07))
    add(47.1, slide(900, 1300, 0.3, 0.03))
    add(47.4, slide(800, 90, 0.55, 0.06, duty=0.25))
    add(47.8, sq(1200, 0.04, 0.07))
    add(48.15, sq(midi(84), 0.07, 0.09))
    add(48.22, sq(midi(91), 0.3, 0.09, decay=6))
    # final
    for i, nn in enumerate([60, 64, 67, 72, 76, 79, 84, 88]):
        add(48.5 + i * 0.05, sq(midi(nn), 0.08, 0.06, duty=0.25))
    fin = [(77, .75), (77, .25), (76, 1), (72, 1), (74, 1), (72, 3)]
    tb = 49.0
    for nn, b in fin:
        add(tb, sq(midi(nn), b * 0.45 * 0.92, 0.08, vib=0.008 if b > 1 else 0))
        add(tb, bell(midi(nn + 12), b * 0.45 + 0.5, 0.06))
        tb += b * 0.45
    add(49.0, tri(midi(41), 0.9, 0.18))
    add(49.9, tri(midi(43), 0.45, 0.18))
    add(50.35, tri(midi(36), 2.0, 0.18, decay=1))
    for nn in (60, 64, 67, 72):
        add(50.35, sq(midi(nn), 1.8, 0.03, duty=0.25, decay=1.2))
    for k in range(10):
        add(50.4 + k * 0.12, bell(midi([84, 88, 91, 96][k % 4]), 0.6, 0.04))

    out = BUF[:int(SR * DUR)]
    fade = np.ones(len(out))
    nf = int(0.8 * SR)
    fade[-nf:] = np.linspace(1, 0, nf)
    out = out * fade
    out = out / max(1e-6, np.max(np.abs(out))) * 0.9
    out = np.round(out * 2048) / 2048  # toque lo-fi
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((out * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------------------- main
def upscale(arr):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    up = np.repeat(np.repeat(a, SCALE, axis=0), SCALE, axis=1)
    up[SCALE - 1::SCALE] = (up[SCALE - 1::SCALE].astype(np.uint16) * 3 // 4).astype(np.uint8)  # scanlines CRT
    return up


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--preview':
        for ts in sys.argv[2:]:
            f = int(float(ts) * FPS)
            Image.fromarray(np.clip(render(f), 0, 255).astype(np.uint8)).resize((W * 3, H * 3), Image.NEAREST) \
                .save(os.path.join(os.environ.get('PREVIEW_DIR', '.'), 'prev_%05.1f.png' % float(ts)))
        return
    print("audio...")
    build_audio(OUT_WAV)
    print("video...")
    cmd = ['ffmpeg', '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * SCALE}x{H * SCALE}', '-r', str(FPS), '-i', '-',
           '-i', OUT_WAV,
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-tune', 'animation',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT_MP4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NF):
        proc.stdin.write(upscale(render(f)).tobytes())
        if f % 150 == 0:
            print(f"  frame {f}/{NF}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(OUT_WAV)
    print("listo:", OUT_MP4)


if __name__ == '__main__':
    main()
