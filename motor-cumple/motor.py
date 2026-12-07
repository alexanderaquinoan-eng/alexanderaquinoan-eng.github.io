#!/usr/bin/env python3
"""
MOTOR DE VIDEOS DE CUMPLEAÑOS ESTILO VIDEOJUEGO 64
==================================================
Un solo motor y un archivo JSON por cliente: todo lo demás (pixel art, texto,
música chiptune, efectos) se genera por código.

    python3 motor.py clientes/vale.json            -> video mp4
    python3 motor.py clientes/vale.json --preview 3 12 30   -> capturas png

Estructura del video (cada parte se llena con los datos del cliente):
  1. Arranque de consola  "<NOMBRE> 64"
  2. Pantalla de título   "SÚPER <NOMBRE>" con la edad en 3D y la misión
  3. Selección de equipo  familia y mascotas con stats chistosos y ataque especial
  4. Nivel 1-1            el mundo del cliente (su trabajo), enemigos y power-ups
  5. Nivel bonus          la fiesta sorpresa
  6. Mensaje del cielo    (opcional) un ser querido o mascota que ya no está
  7. Final                edad desbloqueada, pastel en paracaídas, fuegos
  8. Créditos             roles, chiste final y "¿GAME OVER? ¡NO!"
Requiere: python3, numpy, pillow, ffmpeg.
"""
import colorsys
import json
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

W, H, SCALE, FPS = 320, 180, 4, 30

# ----------------------------------------------------------------------------- datos del cliente
if len(sys.argv) < 2:
    sys.exit("uso: python3 motor.py clientes/<cliente>.json [--preview t1 t2 ...]")
CFG_PATH = os.path.abspath(sys.argv[1])
with open(CFG_PATH, encoding="utf-8") as fh:
    C = json.load(fh)
NOMBRE = C["nombre"].upper()
EDAD = str(C["edad"])
TEAM = C["equipo"][:4]
HERO = TEAM[0]
ANGEL = C.get("angel")
OUT_MP4 = os.path.join(os.path.dirname(CFG_PATH), "..", "videos", C.get("archivo", "video.mp4"))


# ----------------------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    t = clamp(t)
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def hue(h, s=0.75, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def hexc(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def dark(c, k=0.7):
    return tuple(int(x * k) for x in c)


def light(c, k=0.35):
    return tuple(int(x + (255 - x) * k) for x in c)


def blink(t, hz=2.0):
    return int(t * hz * 2) % 2 == 0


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
    '♥': "..... .#.#. ##### ##### .###. ..#.. .....",
    '▼': "..... ..... ..... ##### .###. ..#.. .....",
    '►': "#.... ##... ###.. ####. ###.. ##... #....",
    '★': "..#.. ..#.. ##### .###. .###. ##.## .....",
    '🍺': "####. ####. #..## #..## #..## #..#. ####.",
    '∞': "..... ..... ##.## #.#.# ##.## ..... .....",
    'x': "..... ..... #...# .#.#. ..#.. .#.#. #...#",
    '%': "##..# ##..# ...#. ..#.. .#... #..## #..##",
    '(': "...#. ..#.. .#... .#... .#... ..#.. ...#.",
    ')': ".#... ..#.. ...#. ...#. ...#. ..#.. .#...",
    '&': ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    '#': ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    '=': "..... ..... ##### ..... ##### ..... .....",
    '"': ".#.#. .#.#. ..... ..... ..... ..... .....",
}
FONT['×'] = FONT['x']
ACCENTED = {'Á': ('A', 'acute'), 'É': ('E', 'acute'), 'Í': ('I', 'acute'),
            'Ó': ('O', 'acute'), 'Ú': ('U', 'acute'), 'Ñ': ('N', 'tilde'), 'Ü': ('U', 'diaer')}
ACCENT_ROWS = {'acute': ["...#.", "..#.."], 'tilde': [".#..#", "#.##."], 'diaer': [".#.#.", "....."]}
_gc = {}


def glyph(ch):
    if ch not in ('x', '×'):
        ch = ch.upper()
    if ch in _gc:
        return _gc[ch]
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
    _gc[ch] = pix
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


def draw_text(d, s, x, y, sc=1, color=(255, 255, 255), shadow=(20, 10, 40), outline=None, wave=None, visible=None):
    x, y = int(round(x)), int(round(y))
    for i, ch in enumerate(s):
        if visible is not None and i >= visible:
            break
        col = color(i) if callable(color) else color
        dy = int(round(wave(i))) if wave else 0
        draw_char(d, ch, x + i * 6 * sc, y + dy, sc, col, shadow, outline)


def text_c(d, s, y, sc=1, cx=W // 2, **kw):
    draw_text(d, s, cx - text_w(s, sc) // 2, y, sc, **kw)


def wrap(s, n):
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return out


def R(d, x, y, w, h, col):
    w, h = int(round(w)), int(round(h))
    if w > 0 and h > 0:
        x, y = int(math.floor(x)), int(math.floor(y))
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=col)


def box(d, x, y, w, h, fill=(16, 12, 40), border=(255, 255, 255), inner=(90, 80, 160)):
    R(d, x, y, w, h, border)
    R(d, x + 1, y + 1, w - 2, h - 2, inner)
    R(d, x + 2, y + 2, w - 4, h - 4, fill)


def label(d, s, cx, y, col=(255, 255, 255), bg=(15, 10, 30)):
    w = text_w(s)
    R(d, cx - w // 2 - 2, y - 2, w + 4, 11, bg)
    draw_text(d, s, cx - w // 2, y, 1, col, shadow=None)


# ----------------------------------------------------------------------------- sprites
SKINS = [(255, 224, 196), (241, 194, 150), (214, 160, 112), (170, 112, 72), (110, 70, 45)]
PANTS = (43, 45, 70)
SHOES = (28, 22, 30)
_sc = {}


def person_sprite(p, fr, mode, angel=False):
    im = Image.new('RGBA', (24, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def r(x0, y0, x1, y1, c):
        d.rectangle([x0, y0, x1, y1], fill=c)

    skin = SKINS[int(p.get('piel', 1)) % len(SKINS)]
    hc = hexc(p.get('color_pelo', '#3a2418'))
    shirt = hexc(p.get('ropa', '#e8505b'))
    style = p.get('pelo', 'corto')
    acc = p.get('accesorio', 'ninguno')
    if angel:
        wy = 13 + (fr % 2)
        for x0, x1 in ((1, 6), (17, 22)):
            r(x0, wy, x1, wy + 5, (255, 255, 255))
            r(x0 + 1, wy - 2, x1 - 1, wy - 1, (255, 255, 255))
            r(x0 + 1, wy + 6, x1 - 1, wy + 6, (215, 225, 255))
    if style == 'largo':
        r(6, 6, 17, 19, hc)
    # piernas
    if mode == 'jump':
        r(8, 22, 10, 25, PANTS); r(13, 22, 15, 25, PANTS)
        r(7, 26, 10, 27, SHOES); r(13, 26, 16, 27, SHOES)
    elif mode == 'walk' and fr % 2:
        r(7, 22, 9, 26, PANTS); r(14, 22, 16, 27, PANTS)
        r(5, 27, 8, 28, SHOES); r(14, 28, 17, 29, SHOES)
    else:
        r(8, 22, 10, 27, PANTS); r(13, 22, 15, 27, PANTS)
        r(7, 28, 10, 29, SHOES); r(13, 28, 16, 29, SHOES)
    # torso y brazos
    r(7, 14, 16, 22, shirt)
    r(7, 21, 16, 21, dark(shirt, 0.75))
    r(10, 14, 13, 14, dark(shirt, 0.8))
    if mode in ('cheer', 'jump'):
        r(5, 8, 6, 14, shirt); r(17, 8, 18, 14, shirt)
        r(5, 6, 6, 7, skin); r(17, 6, 18, 7, skin)
    else:
        o = 1 if (mode == 'walk' and fr % 2) else 0
        r(5, 15 - o, 6, 20 - o, shirt); r(17, 15 + o - 1, 18, 20 + o - 1, shirt)
        r(5, 21 - o, 6, 22 - o, skin); r(17, 21 + o - 1, 18, 22 + o - 1, skin)
    # cabeza
    r(10, 13, 13, 13, skin)
    r(8, 5, 15, 12, skin)
    r(7, 8, 7, 10, skin); r(16, 8, 16, 10, skin)
    if style in ('corto', 'canoso'):
        r(7, 4, 16, 6, hc); r(7, 7, 8, 9, hc); r(15, 7, 16, 8, hc)
    elif style == 'largo':
        r(7, 4, 16, 6, hc); r(7, 7, 8, 13, hc); r(15, 7, 16, 13, hc)
    elif style == 'recogido':
        r(7, 4, 16, 6, hc); r(7, 7, 7, 9, hc); r(16, 7, 16, 9, hc); r(10, 1, 13, 3, hc)
    elif style == 'rizado':
        r(6, 3, 17, 6, hc); r(6, 7, 8, 11, hc); r(15, 7, 17, 11, hc)
        for x in (7, 11, 15):
            r(x, 2, x + 1, 2, hc)
    eye = (25, 20, 30)
    if fr % 17 == 5 and mode == 'idle':
        r(10, 9, 10, 9, eye); r(13, 9, 13, 9, eye)
    else:
        r(10, 8, 10, 9, eye); r(13, 8, 13, 9, eye)
    r(9, 11, 9, 11, (240, 140, 150)); r(14, 11, 14, 11, (240, 140, 150))
    if mode in ('cheer', 'jump'):
        r(11, 11, 12, 12, (150, 40, 55))
    else:
        r(11, 11, 12, 11, dark(skin, 0.7))
    # accesorio
    W_, GOLD, RED = (250, 250, 252), (255, 205, 40), (225, 45, 60)
    if acc == 'cofia':
        r(9, 2, 14, 4, W_); r(11, 2, 12, 4, RED); r(10, 3, 13, 3, RED)
    elif acc == 'casco':
        r(7, 2, 16, 5, (255, 200, 30)); r(6, 6, 17, 6, (225, 165, 20)); r(11, 2, 12, 5, (255, 232, 130))
    elif acc == 'gorro_chef':
        r(8, 0, 15, 5, W_); r(7, 1, 9, 3, W_); r(14, 1, 16, 3, W_); r(8, 5, 15, 5, (215, 215, 228))
    elif acc in ('lentes', 'lentes_sol'):
        c = (40, 40, 60) if acc == 'lentes' else (15, 15, 20)
        r(9, 8, 11, 9, c); r(12, 8, 12, 8, c); r(13, 8, 15, 9, c)
        if acc == 'lentes':
            r(10, 8, 10, 8, (170, 210, 255)); r(14, 8, 14, 8, (170, 210, 255))
    elif acc == 'gorra':
        r(7, 3, 16, 5, RED); r(15, 5, 19, 5, dark(RED, 0.7))
    elif acc == 'corona':
        r(8, 1, 15, 3, GOLD); r(8, 0, 8, 0, GOLD); r(11, 0, 12, 0, GOLD); r(15, 0, 15, 0, GOLD); r(11, 2, 12, 2, RED)
    elif acc == 'birrete':
        r(5, 3, 18, 3, (30, 30, 40)); r(8, 4, 15, 5, (30, 30, 40)); r(17, 4, 17, 7, GOLD)
    elif acc == 'moño':
        r(14, 3, 17, 5, (255, 100, 170)); r(15, 4, 16, 4, (200, 50, 120))
    if angel:
        r(9, 0, 14, 0, (255, 232, 100)); r(8, 1, 8, 1, (255, 232, 100)); r(15, 1, 15, 1, (255, 232, 100))
    return im


def pet_sprite(p, fr, mode, angel=False):
    im = Image.new('RGBA', (26, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def r(x0, y0, x1, y1, c):
        d.rectangle([x0, y0, x1, y1], fill=c)

    col = hexc(p.get('color', '#c98b4a'))
    dk, lt = dark(col, 0.65), light(col, 0.45)
    cat = p.get('tipo') == 'gato'
    if angel:
        wy = 3 + (fr % 2)
        r(6, wy, 12, wy + 4, (255, 255, 255)); r(7, wy - 2, 11, wy - 1, (255, 255, 255)); r(8, wy + 5, 11, wy + 5, (215, 225, 255))
    sh = 1 if (mode in ('walk', 'cheer') and fr % 2) else 0
    up = 1 if mode == 'jump' else 0
    if cat:
        r(2 + sh, 1, 3 + sh, 9, col); r(3 + sh, 0, 5 + sh, 1, col)
        r(4, 8, 16, 12, col)
        for x in (7, 10, 13):
            r(x, 8, x, 10, dk)
        legs = (5, 8, 12, 15)
    else:
        if sh:
            r(1, 3, 2, 4, col); r(2, 5, 4, 7, col)
        else:
            r(1, 7, 2, 8, col); r(2, 5, 4, 7, col)
        r(4, 7, 17, 12, col); r(6, 11, 15, 12, lt)
        legs = (5, 9, 13, 16)
    for i, x in enumerate(legs):
        o = (sh if i % 2 else -sh)
        r(x + o, 13, x + o + 1, 16 - up * 2, col if cat else col)
        r(x + o, 17 - up * 2, x + o + 1, 17 - up * 2, dk)
    if cat:
        r(15, 3, 21, 9, col)
        r(15, 1, 16, 2, col); r(20, 1, 21, 2, col); r(15, 2, 15, 2, (255, 160, 180)); r(21, 2, 21, 2, (255, 160, 180))
        r(17, 5, 17, 6, (120, 220, 90)); r(19, 5, 19, 6, (120, 220, 90))
        r(18, 7, 18, 7, (255, 140, 160))
        r(21, 7, 23, 7, lt); r(13, 7, 15, 7, lt)
    else:
        r(15, 2, 22, 9, col)
        r(21, 6, 24, 9, lt); r(24, 6, 24, 7, (20, 20, 20))
        r(19, 4, 19, 5, (20, 20, 20))
        r(15, 1, 17, 7, dk)
        r(15, 10, 19, 10, (220, 40, 60)); r(17, 11, 17, 11, (255, 205, 40))
        if mode in ('cheer', 'jump'):
            r(22, 10, 23, 11, (240, 100, 120))
    if angel:
        r(16, 0, 21, 0, (255, 232, 100))
    return im


def sprite(p, fr, mode='idle', angel=False):
    key = (id(p), fr % 2 if mode != 'idle' else fr % 17, mode, angel)
    if key not in _sc:
        f = pet_sprite if p.get('tipo') in ('perro', 'gato') else person_sprite
        _sc[key] = f(p, key[1] if mode == 'idle' else fr, mode, angel)
    return _sc[key]


def put(img, p, x, gy, k=1, fr=0, mode='idle', angel=False, flip=False, shadow=True, floor=None):
    s = sprite(p, fr, mode, angel)
    if k != 1:
        s = s.resize((s.width * k, s.height * k), Image.NEAREST)
    if flip:
        s = s.transpose(Image.FLIP_LEFT_RIGHT)
    if shadow:
        fy = gy if floor is None else floor
        ImageDraw.Draw(img).ellipse([x - 7 * k, fy - 1, x + 7 * k, fy + 1 + k], fill=(0, 0, 0))
    img.paste(s, (int(x - s.width // 2), int(gy - s.height)), s)


def is_pet(p):
    return p.get('tipo') in ('perro', 'gato')


# ----------------------------------------------------------------------------- fondos y efectos
XS = np.arange(W, dtype=np.float32) - W / 2
_grad = {}


def grad(c1, c2, c3=None):
    key = (c1, c2, c3)
    if key not in _grad:
        t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        a, b = np.array(c1, np.float32), np.array(c2, np.float32)
        if c3 is None:
            g = a + (b - a) * t
        else:
            c = np.array(c3, np.float32)
            g = np.where(t < 0.5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1))
        _grad[key] = np.broadcast_to(g, (H, W, 3)).copy()
    return _grad[key].copy()


def floor_checker(arr, hor, t, c1, c2, fogc, speed=2.0):
    ys = np.arange(hor, H, dtype=np.float32)
    depth = (H - hor) / (ys - hor + 0.6)
    u = XS[None, :] * depth[:, None] / 22
    v = depth[:, None] * 1.6 + t * speed
    chk = ((np.floor(u) + np.floor(v)) % 2)[..., None]
    col = np.where(chk > 0, np.array(c1, np.float32), np.array(c2, np.float32))
    fog = np.clip((ys - hor) / (H - hor) * 1.8, 0, 1)[:, None, None]
    arr[hor:] = col * fog + np.array(fogc, np.float32) * (1 - fog)


def floor_grid(arr, hor, t, linec, basec, fogc, speed=1.5):
    ys = np.arange(hor, H, dtype=np.float32)
    depth = (H - hor) / (ys - hor + 0.6)
    u = XS[None, :] * depth[:, None] / 18
    v = depth[:, None] * 1.2 + t * speed
    fu, fv = np.abs(u - np.round(u)), np.abs(v - np.round(v))
    th = 0.05 * depth[:, None] ** 0.9
    line = ((fu < th) | (fv < th * 1.2))[..., None]
    col = np.where(line, np.array(linec, np.float32), np.array(basec, np.float32))
    fog = np.clip((ys - hor) / (H - hor) * 2.2, 0, 1)[:, None, None]
    arr[hor:] = col * fog + np.array(fogc, np.float32) * (1 - fog)


RNG = random.Random(7)
STARS = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(0, 6.3), RNG.choice([0.2, 0.5, 1.0])) for _ in range(110)]
CONF = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(30, 70), RNG.uniform(0, 6.3),
         hue(RNG.random(), 0.7, 1.0)) for _ in range(90)]
BALLOONS = [(RNG.uniform(10, W - 10), RNG.uniform(18, 34), RNG.uniform(0, 3), hue(RNG.random(), 0.65, 1.0)) for _ in range(12)]


def stars(d, t, drift=0.0, ymax=H):
    for x, y, ph, sp in STARS:
        if y > ymax:
            continue
        xx = (x - t * drift * sp) % W
        b = 0.5 + 0.5 * math.sin(t * 3 + ph)
        d.point((xx, y), fill=lerpc((60, 60, 110), (255, 255, 255), b))


def confetti(d, t, n=90):
    for i, (x, y0, sp, ph, c) in enumerate(CONF[:n]):
        y = (y0 + sp * t) % (H + 10) - 5
        xx = x + math.sin(t * 2 + ph) * 6
        if int(t * 8 + i) % 2:
            R(d, xx, y, 2, 3, c)
        else:
            R(d, xx, y, 3, 2, c)


def balloons(d, t):
    for x, sp, ph, c in BALLOONS:
        y = H + 20 - sp * t - ph * 10
        xx = x + math.sin(t * 1.5 + ph) * 4
        if y < -30:
            continue
        d.ellipse([xx - 5, y - 7, xx + 5, y + 6], fill=c)
        R(d, xx - 2, y - 4, 2, 3, light(c, 0.6))
        R(d, xx, y + 6, 1, 2, dark(c))
        for k in range(8):
            R(d, xx + math.sin(t * 3 + k * 0.7) * 1.2, y + 8 + k * 2, 1, 2, (230, 230, 240))


def cloud(d, x, y, s=1.0, col=(255, 255, 255)):
    for dx, dy, r in ((0, 0, 9), (10, -5, 11), (22, 0, 9), (11, 3, 10)):
        d.ellipse([x + dx * s - r * s, y + dy * s - r * s, x + dx * s + r * s, y + dy * s + r * s], fill=col)


def fireworks(d, t, seeds, t0=0.0):
    for k, (bt, cx, cy, h0) in enumerate(seeds):
        age = t - t0 - bt
        if age < 0 or age > 1.6:
            continue
        rr = random.Random(k)
        col = hue(h0, 0.6, 1.0)
        for i in range(26):
            a = i / 26 * 6.283 + rr.uniform(-0.1, 0.1)
            sp = rr.uniform(32, 48)
            x = cx + math.cos(a) * sp * age
            y = cy + math.sin(a) * sp * age + 18 * age * age
            c = lerpc(col, (40, 10, 60), age / 1.6)
            R(d, x, y, 2, 2, c)


def big3d(d, s, cx, y, sc, ang, t, depth=6):
    w = text_w(s, sc)
    x0 = cx - w // 2
    ox, oy = math.sin(ang) * sc * 0.2, sc * 0.16
    for k in range(depth, 0, -1):
        for i, ch in enumerate(s):
            for px, py in glyph(ch):
                c = hue(py / 9 + i * 0.12 + t * 0.25, 0.8, 0.35 + 0.25 * (1 - k / depth))
                R(d, x0 + i * 6 * sc + px * sc + ox * k, y + py * sc + oy * k, sc, sc, c)
    for i, ch in enumerate(s):
        for px, py in glyph(ch):
            R(d, x0 + i * 6 * sc + px * sc - 1, y + py * sc - 1, sc + 2, sc + 2, (20, 8, 40))
    for i, ch in enumerate(s):
        for px, py in glyph(ch):
            c = hue(py / 9 + i * 0.12 + t * 0.25, 0.7, 1.0)
            X, Y = x0 + i * 6 * sc + px * sc, y + py * sc
            R(d, X, Y, sc, sc, c)
            R(d, X, Y, sc, 1, light(c, 0.55))


def to_arr(img):
    return np.asarray(img, dtype=np.float32).copy()


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ----------------------------------------------------------------------------- línea de tiempo
SEC = [('boot', 5.0), ('titulo', 8.0), ('equipo', 1.5 + 3.4 * len(TEAM)), ('nivel', 17.0), ('bonus', 11.0)]
if ANGEL:
    SEC.append(('angel', 3.0 + 4.6 * len(ANGEL['mensaje'])))
SEC += [('final', 9.5), ('creditos', 7.0 + 1.5 * len(C.get('creditos', [])) + 8.0)]
STARTS = {}
_t = 0.0
for name, dur in SEC:
    STARTS[name] = (_t, dur)
    _t += dur
DUR = _t
NF = int(DUR * FPS)


# ----------------------------------------------------------------------------- 1. arranque
def scene_boot(t, dur):
    arr = grad((4, 4, 18), (14, 10, 40))
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    stars(d, t, 4)
    logo = C.get('consola', NOMBRE + ' 64').upper()
    k = ease_out_back((t - 0.3) / 0.9)
    y = int(lerp(-40, 52, k))
    sc = 4 if text_w(logo, 4) < W - 16 else 3
    text_c(d, logo, y, sc, color=lambda i: hue(i / max(1, len(logo)) + t * 0.3, 0.75, 1.0),
           shadow=(10, 0, 30), outline=(255, 255, 255) if t > 1.2 and t < 1.35 else None)
    if t > 1.4:
        text_c(d, C.get('sistema', 'SISTEMA DE ENTRETENIMIENTO').upper(), 92, 1, color=(170, 180, 230))
    if t > 1.9:
        p = clamp((t - 1.9) / 2.3)
        text_c(d, C.get('carga', 'CARGANDO...').upper(), 116, 1, color=(255, 210, 80))
        bx, bw = 70, 180
        box(d, bx, 128, bw, 12)
        n = int(p * 22)
        for i in range(n):
            R(d, bx + 4 + i * 8, 131, 6, 6, hue(0.33 - i / 66, 0.7, 1.0))
        text_c(d, '%d%%' % int(p * 100), 146, 1, color=(200, 200, 230))
        if p >= 1 and blink(t, 3):
            text_c(d, '¡LISTO!', 160, 1, color=(120, 255, 140))
    return img


# ----------------------------------------------------------------------------- 2. título
def scene_title(t, dur):
    hor = 116
    arr = grad((10, 14, 60), (70, 30, 120))
    floor_checker(arr, hor, t, (250, 210, 70), (230, 80, 120), (110, 50, 150))
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    stars(d, t, 3, ymax=hor)
    title = 'SÚPER ' + NOMBRE
    sc = 3 if text_w(title, 3) < W - 10 else 2
    k = ease_out_back((t - 0.2) / 0.8)
    text_c(d, title, int(lerp(-30, 8, k)), sc, color=(255, 214, 60), shadow=(150, 30, 20), outline=(40, 10, 50),
           wave=lambda i: math.sin(t * 5 + i * 0.6) * 1.5)
    k2 = ease_out_back((t - 0.8) / 0.9)
    if t > 0.8:
        big3d(d, EDAD, W // 2, int(lerp(-80, 38, k2)), 7, math.sin(t * 1.4) * 0.9, t)
    if t > 2.0:
        m = C.get('mision', '').upper()
        R(d, 0, 100, W, 12, (20, 10, 40))
        text_c(d, m, 102, 1, color=(255, 255, 255), visible=int((t - 2.0) * 30))
    if t > 3.2 and blink(t, 1.6) and t < dur - 1.2:
        R(d, 96, 150, 128, 14, (20, 10, 40))
        text_c(d, 'PRESIONA START', 153, 1, color=(255, 255, 255))
    if t > dur - 1.2:
        R(d, 96, 150, 128, 14, (255, 255, 255) if blink(t, 6) else (20, 10, 40))
        text_c(d, 'PRESIONA START', 153, 1, color=(20, 10, 40) if blink(t, 6) else (255, 255, 255))
    return img


# ----------------------------------------------------------------------------- 3. equipo
STAT_COLS = [(255, 95, 140), (80, 220, 120), (80, 170, 255), (255, 205, 60)]


def scene_team(t, dur):
    arr = grad((30, 14, 60), (70, 25, 90))
    yy, xx = np.mgrid[0:H, 0:W]
    stripe = (((xx + yy + t * 24) // 10) % 2).astype(np.float32)[..., None]
    arr = arr * (1 - stripe * 0.12)
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    text_c(d, 'ELIGE A TU EQUIPO', 6, 2, color=(255, 214, 60), shadow=(120, 20, 40))
    n = len(TEAM)
    seg = (dur - 1.5) / n
    sel = min(n - 1, int(max(0, t - 0.5) / seg))
    lt = max(0, t - 0.5) - sel * seg
    p = TEAM[sel]
    # pedestal y personaje
    d.ellipse([20, 140, 100, 154], fill=(255, 214, 60))
    d.ellipse([24, 141, 96, 152], fill=(120, 60, 160))
    mode = 'cheer' if lt < 0.5 or (lt > seg - 0.6 and t > dur - 1.5) else 'idle'
    bob = int(abs(math.sin(lt * 8)) * 6) if lt < 0.5 else 0
    put(img, p, 60, 147 - bob, k=3 if not is_pet(p) else 3, fr=int(t * 6), mode=mode, shadow=False)
    # ficha
    box(d, 108, 26, 206, 118)
    draw_text(d, p['nombre'].upper(), 116, 32, 2, color=(255, 214, 60))
    draw_text(d, p.get('clase', '').upper()[:32], 116, 50, 1, color=(120, 230, 255))
    for i, (lab, val) in enumerate(list(p.get('stats', {}).items())[:4]):
        y = 64 + i * 15
        kk = clamp((lt - 0.2 - i * 0.12) / 0.6)
        draw_text(d, lab.upper()[:22], 116, y, 1, color=(255, 255, 255), shadow=None)
        v = int(val)
        draw_text(d, str(int(v * kk)), 306 - text_w(str(int(v * kk))), y, 1, color=(255, 214, 60), shadow=None)
        R(d, 116, y + 9, 190, 4, (50, 45, 80))
        R(d, 116, y + 9, int(190 * min(v, 100) / 100 * kk), 4, STAT_COLS[i % 4])
    if lt > 1.0:
        sp = 'ESPECIAL: ' + p.get('especial', '').upper()
        for j, line in enumerate(wrap(sp, 32)[:2]):
            draw_text(d, line, 116, 126 + j * 9, 1, color=(255, 120, 200) if blink(t, 2.5) or j else (255, 255, 255), shadow=None)
    # miniaturas
    x0 = W // 2 - n * 18 + 4 + 60
    for i, q in enumerate(TEAM):
        x = x0 + i * 36
        box(d, x - 14, 150, 28, 28, fill=(30, 20, 60) if i != sel else (90, 40, 130),
            border=(255, 214, 60) if i == sel and blink(t, 3) else (255, 255, 255))
        put(img, q, x, 176 if not is_pet(q) else 174, k=1 if not is_pet(q) else 1, fr=0, shadow=False)
        if i == sel:
            label(d, 'P%d' % (i + 1), x, 141, col=(255, 214, 60))
    if t > dur - 1.4:
        R(d, 0, 78, W, 22, (20, 10, 40))
        text_c(d, '¡EQUIPO COMPLETO!', 81, 2, color=(120, 255, 140) if blink(t, 4) else (255, 255, 255))
    return img


# ----------------------------------------------------------------------------- 4. nivel
THEMES = {
    'hospital': dict(sky=((200, 235, 245), (150, 205, 225)), wall=(225, 240, 240), trim=(70, 180, 170), floor=(180, 200, 210), mod='hospital'),
    'planta':   dict(sky=((60, 70, 90), (120, 120, 130)), wall=(90, 95, 105), trim=(255, 200, 30), floor=(110, 110, 115), mod='maquinas'),
    'oficina':  dict(sky=((120, 180, 240), (190, 225, 250)), wall=(215, 215, 230), trim=(90, 110, 160), floor=(150, 140, 170), mod='oficina'),
    'cocina':   dict(sky=((255, 230, 200), (250, 210, 170)), wall=(250, 245, 235), trim=(220, 70, 60), floor=(200, 90, 70), mod='cocina'),
    'escuela':  dict(sky=((140, 200, 250), (200, 235, 255)), wall=(240, 225, 190), trim=(60, 120, 90), floor=(190, 150, 100), mod='escuela'),
    'ciudad':   dict(sky=((90, 150, 230), (250, 200, 160)), wall=(70, 70, 110), trim=(255, 210, 90), floor=(90, 90, 100), mod='ciudad'),
}
TH = THEMES.get(C['nivel'].get('tema', 'ciudad'), THEMES['ciudad'])
GY = 150
SPD = 72.0
HX = 104
JH = 44
LV_START, LV_DUR = 1.8, 17.0
GOAL_T = LV_DUR - 2.8


def level_events():
    ev, wx, i = [], 230.0, 0
    en, it = C['nivel'].get('enemigos', []), C['nivel'].get('items', [])
    while (wx - HX) / SPD + LV_START < GOAL_T - 0.8:
        kind = 'enemigo' if i % 2 == 0 else 'item'
        lst = en if kind == 'enemigo' else it
        lab = lst[(i // 2) % len(lst)].upper() if lst else ('ENEMIGO' if kind == 'enemigo' else '+1')
        ev.append(dict(wx=wx, kind=kind, label=lab, tc=(wx - HX) / SPD + LV_START, col=hue(i * 0.17, 0.65, 0.9)))
        wx += 128 if kind == 'enemigo' else 108
        i += 1
    return ev


EVENTS = level_events()


def scroll_at(t):
    return SPD * clamp(t - LV_START, 0, GOAL_T - LV_START)


def jump_y(t, sx):
    lag = (HX - sx) / SPD
    for e in EVENTS:
        tj = e['tc'] + lag
        a = (t - (tj - 0.36)) / 0.72
        if 0 <= a <= 1:
            return 4 * a * (1 - a) * JH
    return 0.0


def draw_module(d, x, kind, th, t):
    wall, trim = th['wall'], th['trim']
    if kind == 'hospital':
        R(d, x + 8, 50, 34, 30, (150, 210, 235)); R(d, x + 8, 50, 34, 2, (255, 255, 255)); R(d, x + 24, 50, 2, 30, wall)
        R(d, x + 58, 54, 20, 20, (255, 255, 255)); R(d, x + 65, 57, 6, 14, (230, 60, 70)); R(d, x + 61, 61, 14, 6, (230, 60, 70))
        R(d, x + 50, 108, 40, 10, (240, 245, 250)); R(d, x + 50, 104, 8, 6, (255, 255, 255)); R(d, x + 52, 118, 2, 12, (150, 160, 170)); R(d, x + 86, 118, 2, 12, (150, 160, 170))
        R(d, x + 10, 100, 2, 30, (170, 180, 190)); R(d, x + 6, 96, 10, 8, (200, 235, 255))
    elif kind == 'maquinas':
        R(d, x + 4, 70, 40, 60, (70, 75, 85)); R(d, x + 8, 76, 32, 10, (40, 40, 45))
        for k in range(4):
            R(d, x + 4 + k * 10, 126, 5, 4, (255, 200, 30))
        cx, cy = x + 24, 102
        for k in range(8):
            a = t * 2 + k * 0.785
            R(d, cx + math.cos(a) * 9 - 2, cy + math.sin(a) * 9 - 2, 4, 4, (150, 150, 160))
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(130, 130, 140))
        R(d, x + 50, 40, 6, 90, (150, 90, 60)); R(d, x + 50, 60, 40, 6, (150, 90, 60))
        R(d, x + 64, 90, 26, 18, (255, 200, 30)); draw_text(d, '!', x + 75, 95, 1, (20, 20, 20), shadow=None)
        if blink(t + x * 0.01, 1):
            R(d, x + 46, 34, 14, 6, (255, 70, 50))
    elif kind == 'oficina':
        R(d, x + 6, 40, 50, 40, (170, 215, 250)); R(d, x + 30, 40, 2, 40, wall); R(d, x + 6, 59, 50, 2, wall)
        for k in range(4):
            R(d, x + 10 + k * 11, 62 - k * 3, 8, 18 + k * 3, (120, 140, 180))
        R(d, x + 50, 108, 40, 4, (140, 100, 70)); R(d, x + 54, 112, 3, 18, (110, 80, 60)); R(d, x + 84, 112, 3, 18, (110, 80, 60))
        R(d, x + 60, 94, 16, 12, (40, 40, 50)); R(d, x + 62, 96, 12, 8, (120, 200, 255))
        R(d, x + 10, 116, 10, 14, (200, 110, 70)); R(d, x + 8, 102, 14, 14, (70, 160, 80))
    elif kind == 'cocina':
        for k in range(6):
            for j in range(4):
                if (k + j) % 2:
                    R(d, x + k * 16, 40 + j * 12, 16, 12, (235, 225, 215))
        R(d, x + 6, 60, 70, 4, (140, 90, 60))
        for k, c in enumerate(((200, 60, 60), (60, 120, 200), (230, 170, 40))):
            R(d, x + 10 + k * 22, 50, 14, 10, c)
        R(d, x + 4, 104, 88, 26, (200, 200, 210)); R(d, x + 4, 104, 88, 3, (240, 240, 245))
        R(d, x + 20, 92, 20, 12, (60, 60, 70))
        for k in range(3):
            R(d, x + 24 + k * 5 + math.sin(t * 4 + k) * 2, 82 - k * 3, 2, 6, (255, 255, 255))
        R(d, x + 50, 96, 16, 8, (240, 80, 60) if blink(t, 2) else (255, 180, 40))
    elif kind == 'escuela':
        R(d, x + 6, 50, 56, 34, (60, 100, 70)); R(d, x + 4, 48, 60, 2, (140, 90, 50)); R(d, x + 4, 84, 60, 3, (140, 90, 50))
        draw_text(d, '2+2=4', x + 14, 58, 1, (240, 240, 240), shadow=None)
        for k in range(3):
            R(d, x + 68 + k * 9, 70, 8, 60, (70, 120, 200)); R(d, x + 70 + k * 9, 76, 4, 1, (30, 60, 120))
    else:
        for k, (bw, bh) in enumerate(((26, 70), (20, 50), (30, 90))):
            bx = x + k * 32
            R(d, bx, 130 - bh, bw, bh, dark(wall, 0.9 + k * 0.05))
            for j in range(bh // 10 - 1):
                for m in range(bw // 8):
                    if (j + m + k) % 3:
                        R(d, bx + 3 + m * 8, 130 - bh + 4 + j * 10, 4, 5, (255, 230, 120))


def enemy(d, x, gy, col, t, dead=0.0):
    s = 2
    def R(_d, X, Y, w, h, c):
        globals()['R'](d, x + (X - x) * s, gy + (Y - gy) * s, w * s, h * s, c)
    if dead > 0:
        R(d, x - 9, gy - 4, 18, 4, col)
        R(d, x - 5, gy - 6, 2, 2, (255, 255, 255)); R(d, x + 3, gy - 6, 2, 2, (255, 255, 255))
        return
    b = int(abs(math.sin(t * 8)) * 2)
    R(d, x - 8, gy - 16 - b, 16, 14, col)
    R(d, x - 7, gy - 17 - b, 14, 1, col)
    R(d, x - 6, gy - 12 - b, 4, 4, (255, 255, 255)); R(d, x + 2, gy - 12 - b, 4, 4, (255, 255, 255))
    R(d, x - 5, gy - 11 - b, 2, 2, (20, 10, 20)); R(d, x + 2, gy - 11 - b, 2, 2, (20, 10, 20))
    R(d, x - 7, gy - 14 - b, 5, 1, (20, 10, 20)); R(d, x + 2, gy - 14 - b, 5, 1, (20, 10, 20))
    R(d, x - 4, gy - 6 - b, 8, 1, (20, 10, 20))
    f = int(t * 8) % 2
    R(d, x - 8 + f, gy - 2, 5, 2, dark(col)); R(d, x + 3 - f, gy - 2, 5, 2, dark(col))


def coin(d, x, y, t):
    w = max(1, int(abs(math.cos(t * 5)) * 8))
    R(d, x - w // 2 - 1, y - 6, w + 2, 12, (180, 110, 20))
    R(d, x - w // 2, y - 5, w, 10, (255, 210, 50))
    if w > 3:
        R(d, x - 1, y - 3, 2, 6, (255, 245, 170))


def scene_level(t, dur):
    th = TH
    arr = grad(th['sky'][0], th['sky'][1])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    sc = scroll_at(t)
    R(d, 0, 30, W, GY - 30, th['wall'])
    R(d, 0, 30, W, 4, th['trim'])
    R(d, 0, GY - 22, W, 3, th['trim'])
    off = -(sc * 0.6) % 96
    for k in range(-1, 5):
        draw_module(d, off + k * 96 - 96, th['mod'], th, t)
    # piso
    R(d, 0, GY, W, H - GY, th['floor'])
    R(d, 0, GY, W, 2, light(th['floor'], 0.4))
    for k in range(-1, 12):
        x = k * 32 - sc % 32
        R(d, x, GY + 2, 1, H - GY, dark(th['floor'], 0.8))
        R(d, x + 16, GY + 14, 1, H - GY, dark(th['floor'], 0.8))
    R(d, 0, GY + 13, W, 1, dark(th['floor'], 0.8))
    # meta
    gx = HX + (SPD * (GOAL_T - LV_START) + 60) - sc
    if gx < W + 20:
        R(d, gx, GY - 80, 3, 80, (230, 230, 240))
        fy = GY - 78 + (40 if t > GOAL_T + 0.3 else 0) * clamp((t - GOAL_T - 0.3) / 0.6)
        R(d, gx + 3, fy, 20, 12, (60, 200, 90)); draw_text(d, '★', gx + 9, fy + 3, 1, (255, 255, 255), shadow=None)
        R(d, gx - 3, GY - 4, 9, 4, (120, 120, 130))
    # eventos
    score = 0
    for e in EVENTS:
        x = e['wx'] - sc
        if e['kind'] == 'enemigo':
            dead = t - e['tc'] - 0.2
            if dead > 0:
                score += 100
            if -20 < x < W + 20:
                if dead < 0.5:
                    enemy(d, x, GY, e['col'], t, dead=max(0, dead))
                if dead < 0:
                    label(d, e['label'], x, GY - 46, col=(255, 120, 120))
            if 0 < dead < 1.2:
                py = GY - 60 - dead * 20
                label(d, '¡' + e['label'] + ' DERROTADO!', clamp(x, 70, 250), py, col=(255, 214, 60))
                for k in range(6):
                    a = k * 1.047
                    R(d, x + math.cos(a) * dead * 40, GY - 10 + math.sin(a) * dead * 40, 3, 3, (255, 255, 255))
        else:
            got = t - e['tc']
            if got > 0:
                score += 50
            if got < 0 and -20 < x < W + 20:
                coin(d, x, GY - 96, t)
            if 0 < got < 1.4:
                label(d, e['label'], clamp(x, 60, 260), GY - 112 - got * 14, col=(120, 255, 160), bg=(20, 50, 30))
                for k in range(4):
                    R(d, x - 6 + k * 4, GY - 98 - got * 40 - k * 3, 2, 2, (255, 230, 90))
    # equipo
    fr = int(t * 9)
    for i in range(min(3, len(TEAM) - 1), -1, -1):
        p = TEAM[i]
        sx = HX - i * 30
        jy = jump_y(t, sx)
        moving = LV_START <= t < GOAL_T
        mode = 'jump' if jy > 1 else ('walk' if moving else ('cheer' if t > GOAL_T + 0.4 else 'idle'))
        if t < LV_START:
            sx = lerp(-30 - i * 30, sx, smooth(t / LV_START))
            mode = 'walk'
        cheer_jump = abs(math.sin((t - GOAL_T) * 7)) * 8 if t > GOAL_T + 0.4 else 0
        put(img, p, sx, GY - jy - cheer_jump, 2, fr=fr, mode=mode, floor=GY)
    # HUD
    R(d, 0, 0, W, 15, (12, 8, 30))
    R(d, 0, 15, W, 1, (255, 214, 60))
    draw_text(d, NOMBRE[:8] + ' ×3', 6, 4, 1, (255, 255, 255), shadow=None)
    draw_text(d, 'PUNTOS %06d' % score, 112, 4, 1, (255, 214, 60), shadow=None)
    draw_text(d, 'TIEMPO %02d' % max(0, int(GOAL_T + 1 - t)), 246, 4, 1, (255, 255, 255), shadow=None)
    # carteles
    if t < LV_START + 0.3:
        R(d, 40, 54, 240, 52, (12, 8, 30))
        R(d, 40, 54, 240, 2, (255, 214, 60)); R(d, 40, 104, 240, 2, (255, 214, 60))
        text_c(d, 'NIVEL 1-1', 62, 2, color=(255, 255, 255))
        nm = C['nivel'].get('nombre', 'EL MUNDO').upper()
        text_c(d, nm, 84, 2 if text_w(nm, 2) < 230 else 1, color=(255, 214, 60))
    if t > GOAL_T + 0.3:
        R(d, 0, 60, W, 28, (12, 8, 30))
        text_c(d, '¡NIVEL COMPLETADO!', 67, 2, color=lambda i: hue(i / 18 + t, 0.7, 1.0),
               wave=lambda i: math.sin(t * 8 + i * 0.5) * 2)
    return img


# ----------------------------------------------------------------------------- 5. bonus sorpresa
BONUS_REV = 5.2


def scene_bonus(t, dur):
    S = C.get('sorpresa', {})
    arr = grad((250, 205, 170), (235, 170, 140))
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    on = t >= BONUS_REV
    # cuarto
    R(d, 0, 0, W, 6, (180, 110, 90))
    R(d, 0, 130, W, 2, (150, 90, 70))
    R(d, 0, 132, W, H - 132, (150, 95, 60))
    for k in range(10):
        R(d, k * 34, 132, 1, H - 132, (120, 75, 50))
    R(d, 12, 58, 34, 74, (120, 70, 45)); R(d, 15, 61, 28, 71, (160, 100, 60)); R(d, 38, 96, 3, 3, (255, 214, 60))
    R(d, 210, 34, 50, 38, (40, 50, 110)); R(d, 210, 34, 50, 2, (255, 255, 255)); R(d, 234, 34, 2, 38, (255, 255, 255))
    d.ellipse([240, 40, 252, 52], fill=(250, 245, 210))
    R(d, 160, 104, 100, 22, (90, 60, 150)); R(d, 160, 94, 100, 12, (110, 80, 170)); R(d, 156, 98, 8, 28, (110, 80, 170)); R(d, 256, 98, 8, 28, (110, 80, 170))
    R(d, 80, 112, 46, 4, (140, 90, 60)); R(d, 84, 116, 3, 16, (110, 70, 50)); R(d, 119, 116, 3, 16, (110, 70, 50))
    if on:
        # pastel en la mesa
        R(d, 88, 98, 30, 14, (255, 180, 200)); R(d, 88, 98, 30, 3, (255, 255, 255)); R(d, 94, 90, 18, 8, (255, 150, 180))
        for k in range(3):
            R(d, 97 + k * 6, 84, 2, 6, hue(k * 0.3)); R(d, 97 + k * 6, 81 - int(t * 10 + k) % 2, 2, 3, (255, 214, 60))
        # banderines y banner
        for k in range(16):
            x = k * 20 + 4
            y = 10 + int(math.sin(k * 0.4) * 3)
            d.polygon([(x, y), (x + 14, y), (x + 7, y + 10)], fill=hue(k * 0.13, 0.6, 1.0))
        bn = S.get('banner', '¡FELIZ CUMPLE ' + NOMBRE + '!').upper()
        R(d, W // 2 - text_w(bn) // 2 - 6, 26, text_w(bn) + 12, 13, (220, 40, 80))
        text_c(d, bn, 29, 1, color=(255, 255, 255), shadow=None)
    # personajes
    fr = int(t * 9)
    hero_x = lerp(30, 140, smooth((t - 1.6) / 3.2)) if t < BONUS_REV else 140
    if on:
        a = t - BONUS_REV
        hy = abs(math.sin(a * 6)) * 10 if a > 0.6 else (14 * math.sin(clamp(a / 0.5) * math.pi))
        put(img, HERO, hero_x, 150 - hy, 2, fr=fr, mode='cheer' if a > 0.6 else 'jump', floor=150)
        for i, p in enumerate(TEAM[1:]):
            pop = ease_out_back((a - 0.1 - i * 0.12) / 0.4)
            x = [200, 250, 60, 290][i % 4]
            gy = 150 - abs(math.sin(a * 6 + i)) * 8 * (a > 0.8)
            if x > 150:
                gy = lerp(130, gy, pop)
            put(img, p, x, gy, 2, fr=fr + i, mode='cheer', floor=150)
    elif t > 1.6:
        put(img, HERO, hero_x, 150, 2, fr=fr, mode='walk' if t < 4.8 else 'idle')
    if on:
        a = t - BONUS_REV
        confetti(d, a)
        balloons(d, a)
    arr = to_arr(img)
    if not on:
        arr *= 0.22
        if t > 1.6:
            yy, xx = np.mgrid[0:H, 0:W]
            m = np.clip(1 - ((xx - hero_x) ** 2 + ((yy - 122) * 1.3) ** 2) / 2400, 0, 1)[..., None]
            arr = arr * (1 + m * 2.5)
    elif t - BONUS_REV < 0.15:
        arr = arr * 0.3 + 255 * 0.7
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    if t < 1.6:
        R(d, 30, 56, 260, 58, (12, 8, 30)); R(d, 30, 56, 260, 2, (255, 214, 60)); R(d, 30, 112, 260, 2, (255, 214, 60))
        text_c(d, 'NIVEL BONUS', 62, 2, color=(255, 214, 60))
        for j, line in enumerate(wrap('MISIÓN: ' + S.get('mision', 'LLEGAR A CASA').upper(), 40)[:3]):
            text_c(d, line, 84 + j * 9, 1, color=(255, 255, 255))
    elif not on:
        if t > 2.6:
            draw_text(d, 'Z', int(hero_x + 14), int(84 - (t * 6) % 10), 1, (200, 200, 255), shadow=None)
            draw_text(d, 'Z', int(hero_x + 22), int(74 - (t * 6) % 10), 2, (200, 200, 255), shadow=None)
        if t > 2.0:
            text_c(d, '...¿POR QUÉ ESTÁ TAN OSCURO?', 166, 1, color=(180, 180, 220), visible=int((t - 2.0) * 22))
    else:
        a = t - BONUS_REV
        g = S.get('grito', '¡SORPRESA!').upper()
        k = ease_out_back(a / 0.5)
        sc = 4 if text_w(g, 4) < W - 10 else 3
        text_c(d, g, int(lerp(-40, 46, k)), sc, color=lambda i: hue(i / 10 + a, 0.75, 1.0),
               shadow=(60, 0, 40), outline=(30, 10, 40), wave=lambda i: math.sin(a * 9 + i * 0.7) * 3)
    return img


# ----------------------------------------------------------------------------- 6. mensaje del cielo
CPS = 26.0


def scene_angel(t, dur):
    arr = grad((150, 200, 255), (255, 215, 235), (255, 245, 215))
    img = to_img(arr)
    rays = Image.new('L', (W, H), 0)
    rd = ImageDraw.Draw(rays)
    for k in range(10):
        a = t * 0.15 + k * 0.628
        rd.polygon([(160, -10), (160 + math.cos(a) * 400, -10 + math.sin(a) * 400),
                    (160 + math.cos(a + 0.22) * 400, -10 + math.sin(a + 0.22) * 400)], fill=45)
    img.paste((255, 255, 230), mask=rays)
    d = ImageDraw.Draw(img)
    for k, (y, sp, s) in enumerate(((30, 8, 1.0), (70, 5, 0.7), (110, 12, 1.2), (150, 9, 1.4))):
        for j in range(3):
            x = (j * 140 + k * 50 - t * sp) % (W + 80) - 50
            cloud(d, x, y, s, (255, 255, 255) if k > 1 else (250, 245, 255))
    a = ANGEL
    fr = int(t * 5)
    y = 112 + math.sin(t * 2) * 4
    put(img, a, W // 2, y, 3, fr=fr, mode='idle', angel=True, shadow=False)
    for k in range(6):
        hy = (H - (t * 18 + k * 40) % (H + 20))
        hx = 40 + k * 48 + math.sin(t + k) * 6
        draw_text(d, '♥', int(hx), int(hy), 1, (255, 120, 160), shadow=None)
    if t < 3.0:
        R(d, 0, 6, W, 32, (255, 255, 255))
        text_c(d, 'MENSAJE ESPECIAL', 9, 2, color=(220, 80, 130), shadow=None)
        text_c(d, 'DESDE EL CIELO', 27, 1, color=(120, 110, 160), shadow=None)
    else:
        msgs = a['mensaje']
        seg = (dur - 3.0) / len(msgs)
        i = min(len(msgs) - 1, int((t - 3.0) / seg))
        lt = t - 3.0 - i * seg
        box(d, 10, 128, 300, 48, fill=(255, 255, 255), border=(220, 80, 130), inner=(255, 200, 220))
        R(d, 18, 121, text_w(a['nombre'].upper()) + 10, 11, (220, 80, 130))
        draw_text(d, a['nombre'].upper(), 23, 123, 1, (255, 255, 255), shadow=None)
        vis = int(lt * CPS)
        lines = wrap(msgs[i].upper(), 46)
        for j, line in enumerate(lines[:3]):
            draw_text(d, line, 18, 136 + j * 11, 1, (60, 40, 80), shadow=None, visible=vis)
            vis -= len(line) + 1
        if vis > 4 and blink(t, 2):
            draw_text(d, '▼', 298, 166, 1, (220, 80, 130), shadow=None)
    return img


# ----------------------------------------------------------------------------- 7. final
FW_SEEDS = [(3.6 + k * 0.45, RNG.uniform(40, 280), RNG.uniform(20, 70), RNG.random()) for k in range(12)]
CAKE_LAND = 3.4


def cake(d, x, gy, t):
    R(d, x - 22, gy - 20, 44, 20, (255, 180, 200)); R(d, x - 22, gy - 20, 44, 4, (255, 255, 255))
    for k in range(5):
        R(d, x - 20 + k * 9, gy - 16, 4, 3 + k % 2 * 2, (255, 255, 255))
    R(d, x - 15, gy - 32, 30, 12, (255, 140, 175)); R(d, x - 15, gy - 32, 30, 3, (255, 255, 255))
    R(d, x - 25, gy, 50, 3, (230, 230, 240))
    for k, ch in enumerate(EDAD):
        cx = x - 6 * len(EDAD) // 2 + k * 7 + 1
        R(d, cx, gy - 44, 5, 12, hue(k * 0.3, 0.6, 1.0))
        R(d, cx + 1, gy - 48 - int(t * 12 + k) % 2, 3, 4, (255, 214, 60))


def scene_final(t, dur):
    hor = 120
    arr = grad((20, 6, 50), (120, 30, 110), (255, 110, 120))
    floor_grid(arr, hor, t, (255, 80, 200), (30, 8, 50), (255, 110, 160))
    yy, xx = np.mgrid[0:hor, 0:W]
    sun = ((xx - 160) ** 2 + (yy - 104) ** 2) < 46 ** 2
    stripes = ~((yy > 84) & ((yy // 3) % 3 == 0))
    sc = np.stack([np.full_like(yy, 255), 180 - (yy - 58) * 2, np.full_like(yy, 90) + (yy - 58)], -1).astype(np.float32)
    m = (sun & stripes)[..., None]
    arr[:hor] = np.where(m, sc, arr[:hor])
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    stars(d, t, 2, ymax=60)
    pts = [(0, hor)] + [(x, hor - 8 - int(abs(math.sin(x * 0.04)) * 18 + abs(math.sin(x * 0.11)) * 8)) for x in range(0, W + 8, 8)] + [(W, hor)]
    d.polygon(pts, fill=(60, 15, 80))
    fireworks(d, t, FW_SEEDS)
    k = ease_out_back((t - 0.2) / 0.9)
    big3d(d, EDAD, W // 2, int(lerp(-70, 10, k)), 6, math.sin(t * 1.6) * 0.8, t)
    # pastel en paracaídas
    ky = lerp(-40, 158, smooth(t / CAKE_LAND)) if t < CAKE_LAND else 158
    if t < CAKE_LAND + 1.5:
        py = ky - 70 - (0 if t < CAKE_LAND else (t - CAKE_LAND) * 60)
        px = W // 2 + (0 if t < CAKE_LAND else (t - CAKE_LAND) * 50) + math.sin(t * 2) * 4
        d.pieslice([px - 30, py - 20, px + 30, py + 24], 180, 360, fill=(255, 255, 255))
        for j in range(4):
            d.pieslice([px - 30, py - 20, px + 30, py + 24], 180 + j * 45, 180 + j * 45 + 22, fill=(230, 60, 90))
        if t < CAKE_LAND:
            for dx in (-28, -10, 10, 28):
                d.line([(px + dx, py + 2), (W // 2 + dx * 0.6, ky - 40)], fill=(240, 240, 240))
    cake(d, W // 2, ky, t)
    fr = int(t * 8)
    spots = [(40, 166), (96, 170), (224, 170), (280, 166)]
    for i, p in enumerate(TEAM):
        x, gy = spots[[1, 2, 0, 3][i % 4]]
        dance = abs(math.sin(t * 6 + i)) * 8 if t > CAKE_LAND else 0
        put(img, p, x, gy - dance, 2, fr=fr + i, mode='cheer' if t > CAKE_LAND else 'idle', flip=x > 160, floor=gy)
    if t > CAKE_LAND + 0.4:
        txt = 'NIVEL %s DESBLOQUEADO' % EDAD
        R(d, 0, 70, W, 16, (20, 6, 50))
        text_c(d, txt, 72, 2 if text_w(txt, 2) < W else 1, color=(255, 214, 60) if blink(t, 2) else (255, 255, 255))
        text_c(d, '¡FELIZ CUMPLEAÑOS, %s!' % NOMBRE, 90, 1, color=(255, 255, 255))
    return img


# ----------------------------------------------------------------------------- 8. créditos
def credit_lines():
    L = [('h', 'CRÉDITOS'), ('s', '')]
    for role, name in C.get('creditos', []):
        L += [('r', role.upper()), ('n', name.upper()), ('s', '')]
    if C.get('chiste'):
        for line in wrap(C['chiste'].upper(), 40):
            L.append(('j', line))
    return L


CREDITS = credit_lines()


def scene_credits(t, dur):
    arr = grad((6, 4, 20), (24, 10, 50))
    img = to_img(arr)
    d = ImageDraw.Draw(img)
    stars(d, t, 6)
    end = 8.0
    scroll_d = dur - end
    if t < scroll_d:
        total = sum(22 if k == 'h' else 18 if k == 'n' else 12 for k, _ in CREDITS) + H + 20
        y = H + 10 - total * (t / scroll_d) + 10
        for kind, s in CREDITS:
            if kind == 'h':
                text_c(d, s, int(y), 2, color=(255, 214, 60)); y += 22
            elif kind == 'r':
                text_c(d, s, int(y), 1, color=(120, 230, 255)); y += 12
            elif kind == 'n':
                text_c(d, s, int(y), 2, color=(255, 255, 255)); y += 18
            elif kind == 'j':
                text_c(d, s, int(y), 1, color=(255, 150, 200)); y += 12
            else:
                y += 6
    else:
        a = t - scroll_d
        if a < 2.2:
            text_c(d, '¿GAME OVER?', 56, 3, color=(255, 60, 70), shadow=(80, 0, 20),
                   wave=(lambda i: RNG.uniform(-2, 2)) if a > 1.6 else None)
        else:
            k = ease_out_back((a - 2.2) / 0.6)
            text_c(d, '¡NO!', int(lerp(-40, 34, k)), 5, color=lambda i: hue(i / 4 + a, 0.75, 1.0), outline=(255, 255, 255),
                   shadow=(60, 0, 60))
            if a > 3.0:
                text_c(d, 'CONTINUAR... ► SÍ', 86, 2, color=(255, 255, 255) if blink(a, 2) else (255, 214, 60))
            if a > 3.8:
                text_c(d, C.get('dedicatoria', 'TE QUEREMOS').upper() + ' ♥', 110, 1, color=(255, 150, 200))
            fr = int(a * 8)
            for i, p in enumerate(TEAM):
                x = (a - 3.0) * 50 - i * 40
                if -30 < x < W + 30:
                    put(img, p, x, 176, 2, fr=fr, mode='walk')
    return img


# ----------------------------------------------------------------------------- render
SCENES = dict(boot=scene_boot, titulo=scene_title, equipo=scene_team, nivel=scene_level,
              bonus=scene_bonus, angel=scene_angel, final=scene_final, creditos=scene_credits)


def render(f):
    t = f / FPS
    for name, dur in SEC:
        t0, _ = STARTS[name]
        if t < t0 + dur or name == SEC[-1][0]:
            lt = t - t0
            arr = to_arr(SCENES[name](lt, dur))
            fade = min(1.0, lt / 0.25, (dur - lt) / 0.3)
            if name == SEC[-1][0]:
                fade = min(fade, (dur - lt) / 1.2)
            if fade < 1:
                arr *= max(0.0, fade)
            return arr


def upscale(arr):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    up = np.repeat(np.repeat(a, SCALE, axis=0), SCALE, axis=1)
    up[SCALE - 1::SCALE] = (up[SCALE - 1::SCALE].astype(np.uint16) * 3 // 4).astype(np.uint8)
    return up


# ----------------------------------------------------------------------------- música
SR = 44100
BUF = np.zeros(int(SR * (DUR + 3)))
NRNG = np.random.default_rng(1)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def add(start, sig):
    i = int(start * SR)
    if i < 0:
        return
    n = min(len(sig), len(BUF) - i)
    if n > 0:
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
    n = max(2, int(dur * SR))
    tt = np.arange(n) / SR
    freq = np.full(n, f)
    if vib:
        freq = f * (1 + vib * np.sin(2 * np.pi * 5.5 * tt) * np.clip((tt - 0.12) / 0.2, 0, 1))
    ph = np.cumsum(freq) / SR
    return np.where((ph % 1) < duty, 1.0, -1.0) * envelope(n, decay=decay) * vol


def tri(f, dur, vol=0.15, decay=0.0):
    n = max(2, int(dur * SR))
    ph = np.arange(n) * f / SR
    w = np.round((2 * np.abs(2 * (ph % 1) - 1) - 1) * 8) / 8
    return w * envelope(n, decay=decay) * vol


def bell(f, dur, vol=0.1):
    n = max(2, int(dur * SR))
    tt = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.5) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 7)
    return w * envelope(n, a=0.002, r=0.05) * vol


def noise(dur, vol, decay):
    n = max(2, int(dur * SR))
    tt = np.arange(n) / SR
    return NRNG.uniform(-1, 1, n) * np.exp(-tt * decay) * vol


def kick(vol=0.32):
    n = int(0.18 * SR)
    tt = np.arange(n) / SR
    f = 45 + 120 * np.exp(-tt * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 16) * vol


def snare(vol=0.11):
    w = noise(0.16, vol, 22)
    w[:int(0.06 * SR)] += tri(190, 0.06, vol * 0.6, decay=40)
    return w


def hat(vol=0.03):
    w = noise(0.05, 1.0, 80)
    return np.diff(np.concatenate([[0], w])) * vol


def slide(f0, f1, dur, vol, duty=0.5):
    n = int(dur * SR)
    freq = f0 * (f1 / f0) ** (np.arange(n) / n)
    ph = np.cumsum(freq) / SR
    return np.where((ph % 1) < duty, 1.0, -1.0) * envelope(n) * vol


CH = {'C': [0, 4, 7], 'Dm': [2, 5, 9], 'Em': [4, 7, 11], 'F': [5, 9, 12], 'G': [7, 11, 14],
      'Am': [9, 12, 16], 'Bb': [10, 14, 17], 'E': [4, 8, 11]}
M_HERO = [[(0, 2), (1, 1), (2, 1), (3, 3), (2, 1)], [(4, 2), (3, 1), (2, 1), (1, 2), (2, 2)],
          [(2, 1), (3, 1), (4, 2), (3, 1), (2, 1), (1, 2)], [(3, 3), (2, 1), (1, 2), (0, 2)]]
M_RUN = [[(0, 1), (2, 1), (3, 1), (2, 1), (4, 1), (3, 1), (2, 1), (1, 1)], [(3, 2), (None, 1), (3, 1), (4, 1), (5, 1), (4, 2)],
         [(2, 1), (2, 1), (None, 1), (2, 1), (3, 1), (2, 1), (1, 1), (0, 1)], [(1, 2), (2, 2), (3, 4)]]
M_SOFT = [[(2, 4), (1, 2), (0, 2)], [(3, 4), (4, 2), (3, 2)], [(2, 6), (None, 2)], [(1, 4), (2, 4)]]
M_CUTE = [[(0, 1), (1, 1), (2, 2), (None, 1), (2, 1), (3, 2)], [(4, 2), (3, 2), (2, 4)],
          [(1, 1), (2, 1), (3, 2), (2, 1), (1, 1), (0, 2)], [(2, 4), (None, 4)]]


def groove(t0, t1, bpm, prog, lead=None, lead_ins='sq', arp=True, drums='rock', bass='oct', vol=1.0, base=60):
    beat = 60.0 / bpm
    t, i = t0, 0
    while t < t1 - 0.05:
        tones = [base + x for x in CH[prog[i % len(prog)]]]
        root = tones[0] - 24
        if bass == 'oct':
            for k in range(8):
                tk = t + k * beat / 2
                if tk < t1:
                    add(tk, tri(midi(root + (12 if k % 2 else 0)), beat / 2 * 0.9, 0.15 * vol))
        elif bass == 'long':
            add(t, tri(midi(root + 12), min(4 * beat, t1 - t) * 0.95, 0.11 * vol))
        if arp:
            for k in range(16):
                tk = t + k * beat / 4
                if tk < t1:
                    n = tones[k % 3] + 12
                    if arp == 'bell':
                        add(tk, bell(midi(n + 12), beat / 2, 0.025 * vol))
                    else:
                        add(tk, sq(midi(n), beat / 4 * 0.8, 0.018 * vol, duty=0.125))
        if drums == 'rock':
            for b in (0, 2, 2.5):
                add(t + b * beat, kick(0.3 * vol))
            for b in (1, 3):
                add(t + b * beat, snare(0.1 * vol))
            for k in range(8):
                add(t + k * beat / 2, hat(0.03 * vol))
        elif drums == 'soft':
            add(t, kick(0.2 * vol))
            for k in range(4):
                add(t + k * beat, hat(0.02 * vol))
        if lead:
            ext = [tones[0], tones[1], tones[2], tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24]
            tk = t
            for deg, ln in lead[i % len(lead)]:
                dur = ln * beat / 2
                if deg is not None and tk < t1:
                    n = ext[deg] + 12
                    if lead_ins == 'bell':
                        add(tk, bell(midi(n), dur + 0.5, 0.09 * vol))
                    else:
                        add(tk, sq(midi(n), dur * 0.9, 0.065 * vol, duty=0.5, vib=0.006 if ln >= 3 else 0))
                        add(tk + beat * 0.75, sq(midi(n), dur * 0.9, 0.018 * vol, duty=0.25))
                tk += dur
        t += 4 * beat
        i += 1


HB = [(67, .75), (67, .25), (69, 1), (67, 1), (72, 1), (71, 2), (67, .75), (67, .25), (69, 1), (67, 1),
      (74, 1), (72, 2), (67, .75), (67, .25), (79, 1), (76, 1), (72, 1), (71, 1), (69, 1), (77, .75), (77, .25),
      (76, 1), (72, 1), (74, 1), (72, 3)]
HB_CH = {'C': [60, 64, 67], 'G': [55, 59, 62, 65], 'F': [53, 57, 60]}
HB_ROOT = {'C': 36, 'G': 31, 'F': 29}
HB_BARS = ['C', 'G', 'G', 'C', 'C', 'F', 'G', 'C']


def happy_birthday(start, beat, tr=0, drums=True):
    t = start
    for n, b in HB:
        dur = b * beat
        add(t, sq(midi(n + tr), dur * 0.92, 0.09, duty=0.5, vib=0.006 if b >= 2 else 0))
        add(t, sq(midi(n + tr - 12), dur * 0.92, 0.045, duty=0.25))
        add(t, sq(midi(n + tr + 4), dur * 0.85, 0.02, duty=0.125))
        t += dur
    for i, ch in enumerate(HB_BARS):
        b0 = start + beat * (1 + 3 * i)
        root = HB_ROOT[ch] + tr
        pat = [0, 7, 12, 7, 0, 7]
        for k in range(6):
            add(b0 + k * beat / 2, tri(midi(root + pat[k]), beat / 2 * 0.9, 0.15))
        tones = [x + tr for x in HB_CH[ch]]
        for k in range(12):
            add(b0 + k * beat / 4, sq(midi(tones[k % len(tones)] + 12), beat / 4 * 0.8, 0.018, duty=0.125))
        if drums:
            add(b0, kick())
            add(b0 + beat * 1.5, kick(0.22))
            add(b0 + beat, snare())
            add(b0 + beat * 2, snare(0.08))
            for k in range(6):
                add(b0 + k * beat / 2, hat())


def sfx_coin(t):
    add(t, sq(midi(83), 0.07, 0.06, duty=0.5))
    add(t + 0.07, sq(midi(88), 0.25, 0.06, duty=0.5, decay=8))


def sfx_jump(t):
    add(t, slide(260, 620, 0.14, 0.045, duty=0.25))


def sfx_stomp(t):
    add(t, slide(500, 120, 0.12, 0.05))
    add(t, noise(0.1, 0.05, 30))


def sfx_select(t):
    add(t, sq(midi(84), 0.05, 0.05))
    add(t + 0.05, sq(midi(91), 0.09, 0.05))


def fanfare(t, notes=(72, 76, 79, 84), step=0.12):
    for i, n in enumerate(notes):
        add(t + i * step, sq(midi(n), step * 0.9 if i < len(notes) - 1 else 0.8, 0.07, vib=0.01 if i == len(notes) - 1 else 0))
        add(t + i * step, sq(midi(n - 12), step * 0.9 if i < len(notes) - 1 else 0.8, 0.035, duty=0.25))


def build_audio(path):
    s, _ = STARTS['boot']
    for i, n in enumerate([48, 55, 60, 64, 67, 72, 76, 79, 84]):
        add(s + 0.35 + i * 0.06, bell(midi(n + 12), 0.5, 0.07))
    add(s + 1.2, bell(midi(84), 2.0, 0.08)); add(s + 1.2, bell(midi(79), 2.0, 0.06)); add(s + 1.2, bell(midi(76), 2.0, 0.06))
    for k in range(22):
        add(s + 1.9 + k * 2.3 / 22, sq(1200 + k * 30, 0.02, 0.015))
    fanfare(s + 4.25, (79, 84, 88), 0.09)

    s, dur = STARTS['titulo']
    groove(s, s + dur - 1.0, 138, ['C', 'G', 'Am', 'F'], lead=M_HERO)
    add(s + dur - 1.0, sq(midi(84), 0.1, 0.07)); add(s + dur - 0.9, sq(midi(91), 0.3, 0.07, decay=6))

    s, dur = STARTS['equipo']
    groove(s, s + dur, 116, ['F', 'G', 'Em', 'Am'], lead=M_CUTE, arp='bell', drums='soft', bass='oct', vol=0.85)
    seg = (dur - 1.5) / len(TEAM)
    for i in range(len(TEAM)):
        sfx_select(s + 0.5 + i * seg)
    fanfare(s + dur - 1.4)

    s, dur = STARTS['nivel']
    groove(s, s + GOAL_T, 156, ['C', 'Am', 'F', 'G'], lead=M_RUN)
    for e in EVENTS:
        sfx_jump(s + e['tc'] - 0.36)
        if e['kind'] == 'enemigo':
            sfx_stomp(s + e['tc'] + 0.2)
        else:
            sfx_coin(s + e['tc'])
    fanfare(s + GOAL_T + 0.3, (67, 72, 76, 79, 84, 88), 0.11)

    s, dur = STARTS['bonus']
    for k in range(int(BONUS_REV / 0.5)):
        add(s + k * 0.5, tri(midi(36 if k % 2 == 0 else 43), 0.3, 0.12))
        add(s + k * 0.5 + 0.25, sq(2000, 0.015, 0.02))
    add(s + BONUS_REV, noise(0.4, 0.12, 6))
    add(s + BONUS_REV, slide(300, 700, 0.45, 0.05))
    add(s + BONUS_REV + 0.05, slide(320, 760, 0.45, 0.04, duty=0.25))
    happy_birthday(s + BONUS_REV + 0.35, (dur - BONUS_REV - 0.7) / 25.5)

    if ANGEL:
        s, dur = STARTS['angel']
        groove(s, s + dur, 76, ['F', 'C', 'Am', 'G'], lead=M_SOFT, lead_ins='bell', arp='bell', drums=None, bass='long', vol=0.9)

    s, dur = STARTS['final']
    for i, n in enumerate([60, 64, 67, 72, 76, 79]):
        add(s + 0.2 + i * 0.05, bell(midi(n + 12), 0.8, 0.06))
    happy_birthday(s + 0.6, (dur - 1.0) / 25.5, tr=2)
    for k in range(12):
        add(s + FW_SEEDS[k][0], noise(0.6, 0.05, 7))

    s, dur = STARTS['creditos']
    end = 8.0
    groove(s, s + dur - end, 112, ['C', 'Am', 'Dm', 'G'], lead=M_CUTE, drums='soft', vol=0.9)
    a = s + dur - end
    for i, n in enumerate([67, 66, 65, 64]):
        add(a + 0.2 + i * 0.35, sq(midi(n), 0.33, 0.06, duty=0.5, vib=0.01 if i == 3 else 0))
    add(a + 1.6, slide(400, 80, 0.5, 0.05))
    fanfare(a + 2.2, (72, 76, 79, 84, 88), 0.1)
    groove(a + 3.0, s + dur - 0.5, 132, ['C', 'F', 'G', 'C'], lead=M_HERO, vol=0.8)

    n = int(DUR * SR)
    out = BUF[:n]
    out = out / max(1e-6, np.max(np.abs(out))) * 0.85
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((out * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------------------- main
def main():
    if '--preview' in sys.argv:
        i = sys.argv.index('--preview')
        outdir = os.environ.get('PREVIEW_DIR', '.')
        for ts in sys.argv[i + 1:]:
            f = int(float(ts) * FPS)
            to_img(render(f)).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(outdir, 'prev_%05.1f.png' % float(ts)))
        print('secciones:', ', '.join('%s %.1f-%.1f' % (n, STARTS[n][0], STARTS[n][0] + d) for n, d in SEC), '| total %.1f s' % DUR)
        return
    os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)
    wav = OUT_MP4 + '.wav'
    print('audio...')
    build_audio(wav)
    print('video (%.0f s)...' % DUR)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * SCALE}x{H * SCALE}', '-r', str(FPS), '-i', '-',
           '-i', wav,
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-tune', 'animation',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT_MP4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NF):
        proc.stdin.write(upscale(render(f)).tobytes())
        if f % 300 == 0:
            print(f'  cuadro {f}/{NF}', flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print('listo:', os.path.abspath(OUT_MP4))


if __name__ == '__main__':
    main()
