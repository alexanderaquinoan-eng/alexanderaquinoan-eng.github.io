#!/usr/bin/env python3
"""
¡Feliz cumpleaños 29, mi amor!  —  video pixel-art estilo videojuego retro:
playa, cerveza, amor y muchos cumpleaños juntos.

Todo se genera por código (gráficos, fuente pixel y música chiptune):
    python3 generar_video.py            -> feliz-cumple-mi-amor.mp4

Para poner su nombre, cambia NOMBRE (máx. 8 letras para que quepa grande).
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

NOMBRE = "MI AMOR"
EDAD = 29

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_MP4 = os.path.join(HERE, "feliz-cumple-mi-amor.mp4")
OUT_WAV = os.path.join(HERE, "_audio_tmp.wav")

W, H, SCALE, FPS = 320, 180, 6, 30
DUR = 59.0
NF = int(DUR * FPS)
GROUND = 166          # donde pisan
CX = 92               # x de él en pantalla (ella va a su derecha, +14)
SEA_TOP = 100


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
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def hue(h, s=0.75, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def love(h):
    """paleta rosa-rojo-dorado para textos de amor"""
    cols = [(255, 90, 140), (255, 60, 90), (255, 150, 90), (255, 215, 110), (255, 120, 190)]
    h = (h % 1.0) * len(cols)
    i = int(h)
    return lerpc(cols[i], cols[(i + 1) % len(cols)], h - i)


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
}
ACCENTED = {'Á': ('A', 'acute'), 'É': ('E', 'acute'), 'Í': ('I', 'acute'),
            'Ó': ('O', 'acute'), 'Ú': ('U', 'acute'), 'Ñ': ('N', 'tilde')}
ACCENT_ROWS = {'acute': ["...#.", "..#.."], 'tilde': [".#..#", "#.##."]}
_gc = {}


def glyph(ch):
    if ch != 'x':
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
    if ch == '🍺':   # jarrita de cerveza a color
        if outline:
            d.rectangle([x - sc, y - sc, x + 5 * sc + sc - 1, y + 7 * sc + sc - 1], fill=outline)
        if shadow:
            d.rectangle([x + sc, y + sc, x + 4 * sc + sc - 1, y + 7 * sc + sc - 1], fill=shadow)
        d.rectangle([x, y + 2 * sc, x + 4 * sc - 1, y + 7 * sc - 1], fill=(245, 170, 30))
        d.rectangle([x + sc, y + 3 * sc, x + 2 * sc - 1, y + 6 * sc - 1], fill=(255, 220, 120))
        d.rectangle([x, y, x + 4 * sc - 1, y + 2 * sc - 1], fill=(255, 255, 250))
        d.rectangle([x + sc, y - sc, x + 3 * sc - 1, y - 1], fill=(255, 255, 250))
        d.rectangle([x + 4 * sc, y + 3 * sc, x + 5 * sc - 1, y + 5 * sc - 1], fill=(235, 235, 240))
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


def draw_text(d, s, x, y, sc=1, color=(255, 255, 255), shadow=(30, 0, 40), outline=None, wave=None, visible=None):
    for i, ch in enumerate(s):
        if visible is not None and i >= visible:
            break
        col = color(i) if callable(color) else color
        dy = int(round(wave(i))) if wave else 0
        draw_char(d, ch, x + i * 6 * sc, y + dy, sc, col, shadow, outline)


def draw_text_c(d, s, y, sc=1, **kw):
    draw_text(d, s, (W - text_w(s, sc)) // 2, y, sc, **kw)


# ----------------------------------------------------------------------------- línea de tiempo
WALK = 2.2


def speed_at(t):
    if t < 5.0:
        return 0.0
    if t < 6.0:
        return WALK * smooth(t - 5.0)
    if t < 14.8:
        return WALK
    if t < 16.8:
        return WALK * (1 - smooth((t - 14.8) / 2.0))
    return 0.0


WORLD = np.zeros(NF + 2)
for _f in range(1, NF + 2):
    WORLD[_f] = WORLD[_f - 1] + speed_at((_f - 1) / FPS)
WORLD_END = WORLD[-1]


def world_at(t):
    f = int(round(t * FPS))
    return WORLD[min(max(f, 0), NF + 1)]


def night_at(t):
    if t >= 51.3:
        return 1.0
    return smooth((t - 17.5) / 4.0)


LETTERS = [(7.0, 'T'), (8.5, 'E'), (10.0, 'A'), (11.5, 'M'), (13.0, 'O')]
BEERS = [7.75, 9.25, 10.75, 12.25, 13.75]
SHELLS = [6.4, 10.4]
T_SALUD = 18.5
T_TITLE = 21.0
T_CAKE = 29.0
T_CAKE_LAND = 29.5
T_LEVEL = 31.0
T_BOTTLE = 33.0
T_POP = 35.0
DIALOG = [
    (35.2, ["PARA EL AMOR DE MI VIDA:", "¡FELIZ CUMPLE %d! ♥" % EDAD]),
    (38.7, ["TE AMO MUCHÍSIMO.", "ERES MI PLAYA FAVORITA."]),
    (42.2, ["QUE LA VIDA NOS REGALE", "MUCHOS CUMPLEAÑOS JUNTOS"]),
    (45.5, ["Y MUCHAS CERVEZAS MÁS", "BRINDANDO A TU LADO 🍺"]),
]
DIALOG_END = 48.8
T_MENU = 48.8
T_FINAL = 51.3
CPS = 22.0


def beers_at(t):
    return sum(1 for b in BEERS if t >= b) + (2 if t >= T_SALUD else 0)


# ----------------------------------------------------------------------------- fuegos artificiales
FW_COLS = [(255, 80, 160), (80, 220, 255), (255, 230, 90), (150, 255, 120), (200, 120, 255), (255, 140, 60)]


class Firework:
    def __init__(self, rng, tb, x, y, big=False, heart=False):
        self.tb, self.x, self.y, self.big, self.heart = tb, x, y, big, heart
        self.col = (255, 70, 120) if heart else rng.choice(FW_COLS)
        self.n = 90 if heart else 70 if big else 40
        if heart:
            th = np.linspace(0, 2 * math.pi, self.n, endpoint=False)
            hx = 16 * np.sin(th) ** 3
            hy = -(13 * np.cos(th) - 5 * np.cos(2 * th) - 2 * np.cos(3 * th) - np.cos(4 * th))
            self.ang = np.arctan2(hy, hx)
            self.spd = np.hypot(hx, hy) / 17 * 2.6
        else:
            self.ang = np.array([rng.uniform(0, 2 * math.pi) for _ in range(self.n)])
            self.spd = np.array([rng.uniform(1.0, 3.2 if big else 2.4) for _ in range(self.n)])
        self.life = 2.2 if heart else 1.8 if big else 1.3
        self.whistle = rng.random() < 0.5


def build_fireworks():
    rng = random.Random(29)
    fws = [Firework(rng, T_TITLE, 160, 40, heart=True)]
    t = 21.4
    while t < 31.0:
        fws.append(Firework(rng, t, rng.uniform(20, 300), rng.uniform(18, 60)))
        t += rng.uniform(0.3, 0.6)
    for x in (60, 260):
        fws.append(Firework(rng, T_LEVEL + rng.uniform(0, 0.15), x, rng.uniform(20, 40), big=True))
    t = 31.8
    while t < 34.0:
        fws.append(Firework(rng, t, rng.choice([rng.uniform(20, 90), rng.uniform(230, 300)]), rng.uniform(25, 60)))
        t += rng.uniform(0.5, 0.8)
    t = 51.8
    while t < 57.5:
        fws.append(Firework(rng, t, rng.choice([rng.uniform(15, 70), rng.uniform(250, 305)]), rng.uniform(20, 70)))
        t += rng.uniform(0.45, 0.8)
    fws.append(Firework(rng, 55.9, 160, 52, heart=True))
    return sorted(fws, key=lambda f: f.tb)


FIREWORKS = build_fireworks()


def draw_fireworks(layer, t, flash):
    """Dibuja en una capa aparte (luego se refleja en el mar). Devuelve el destello del cielo."""
    for fw in FIREWORKS:
        if t < fw.tb - 0.7 or t > fw.tb + fw.life:
            continue
        if t < fw.tb:
            s = (t - (fw.tb - 0.7)) / 0.7
            se = 1 - (1 - s) ** 2
            rx = fw.x + math.sin(s * 9) * 1.2
            ry = lerp(SEA_TOP + 2, fw.y, se)
            for k in range(5):
                yy, xx = int(ry + k * 3), int(rx)
                if 0 <= yy < SEA_TOP and 0 <= xx < W:
                    c = (np.array((255, 220, 170)) * (1 - k / 5)).astype(np.int16)
                    layer[yy, xx] = np.maximum(layer[yy, xx], c)
            continue
        a = (t - fw.tb) * FPS
        L = fw.life * FPS
        if a < 4:
            flash += np.array(fw.col) * 0.10 * (1 - a / 4) * (2 if (fw.big or fw.heart) else 1)
        for lag, dim in ((0, 1.0), (2.0, 0.55), (4.0, 0.3)):
            aa = a - lag
            if aa < 0:
                continue
            fade = clamp(1 - aa / L)
            drag = 0.93
            dist = fw.spd * (1 - drag ** aa) / (1 - drag) * (1.35 if fw.big else 1.0)
            px = (fw.x + np.cos(fw.ang) * dist).astype(int)
            py = (fw.y + np.sin(fw.ang) * dist + (0.006 if fw.heart else 0.012) * aa * aa).astype(int)
            white = clamp(1 - aa / 6)
            col = np.array(lerpc(fw.col, (255, 255, 255), white)) * fade * dim
            ok = (px >= 0) & (px < W) & (py >= 0) & (py < SEA_TOP)
            if aa > L * 0.55:
                rr = np.random.default_rng(int(t * 1000) + int(fw.x))
                ok &= rr.random(fw.n) > 0.4
            px, py = px[ok], py[ok]
            c = col.astype(np.int16)
            layer[py, px] = np.maximum(layer[py, px], c)
            if (fw.big or fw.heart) and lag == 0 and aa < L * 0.6:
                px2 = np.clip(px + 1, 0, W - 1)
                layer[py, px2] = np.maximum(layer[py, px2], c)
    return flash


# ----------------------------------------------------------------------------- fondo de playa
rng0 = random.Random(5)
STARS = [(rng0.randrange(W), rng0.choice(list(range(0, 12)) + list(range(26, SEA_TOP - 4))), rng0.uniform(0, 6.28), rng0.uniform(0.5, 1.0)) for _ in range(120)]
BOOT_STARS = [(rng0.uniform(0, W), rng0.randrange(H), rng0.choice([0.3, 0.7, 1.5])) for _ in range(90)]
WAVES = [(rng0.uniform(0, 640), rng0.randrange(SEA_TOP + 2, 136), rng0.randint(3, 9), rng0.uniform(0.4, 1.2)) for _ in range(70)]
GULLS = [(rng0.uniform(0, W), rng0.uniform(20, 60), rng0.uniform(8, 16), rng0.uniform(0, 6)) for _ in range(3)]


def make_sand_tex():
    rng = np.random.default_rng(8)
    tex = np.zeros((H - 130, 640), np.int8)
    n = rng.random(tex.shape)
    tex[n > 0.92] = 1
    tex[n < 0.05] = -1
    return tex


SAND_TEX = make_sand_tex()


def make_palms():
    rng = random.Random(9)
    Wp, Hp = 900, 70
    im = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (255, 255, 255, 255)   # se tiñe al pegar
    for x in (60, 120, 430, 700, 760):
        hgt = rng.randint(44, 62)
        lean = rng.uniform(-10, 10)
        pts = [(x + lean * (k / 10) ** 2, Hp - 1 - hgt * k / 10) for k in range(11)]
        for i in range(10):
            d.line([pts[i], pts[i + 1]], fill=col, width=3 if i < 6 else 2)
        tx, ty = pts[-1]
        for fa in np.linspace(-2.9, -0.25, 7):
            fp = []
            for k in range(9):
                r = k * 2.6
                fp.append((tx + math.cos(fa) * r * 1.3, ty + math.sin(fa) * r * 0.5 + 0.13 * k * k))
            d.line(fp, fill=col, width=2)
        d.ellipse([tx - 2, ty - 1, tx + 2, ty + 3], fill=col)
    return np.array(im)[..., 3] > 0


PALMS = make_palms()


def make_sky(p):
    top = lerpc((70, 40, 140), (6, 8, 30), p)
    mid = lerpc((255, 105, 125), (30, 20, 70), p)
    bot = lerpc((255, 200, 115), (70, 40, 110), p)
    arr = np.zeros((H, W, 3), np.int16)
    nb, bh = 17, 6
    cols = []
    for b in range(nb):
        v = b / (nb - 1)
        cols.append(lerpc(top, mid, v / 0.6) if v < 0.6 else lerpc(mid, bot, (v - 0.6) / 0.4))
    for y in range(SEA_TOP):
        b = min(y // bh, nb - 1)
        arr[y] = cols[b]
        if y % bh == 0 and b > 0:
            arr[y, ::2] = cols[b - 1]
        if y % bh == 1 and b > 0:
            arr[y, 1::4] = cols[b - 1]
    return arr, top


def draw_stars(arr, t, p):
    if p <= 0.02:
        return
    for (x, y, ph, br) in STARS:
        v = p * br * (0.6 + 0.4 * math.sin(t * 3 + ph))
        if v > 0.25:
            c = int(255 * v)
            arr[y, x] = np.maximum(arr[y, x], (c, c, int(c * 0.95)))


def draw_sun(arr, t, p):
    if p >= 0.999:
        return
    cx, cy, r = 230, 74 + 60 * p, 26
    for dy in range(-r, r + 1):
        y = int(cy + dy)
        if y < 0 or y >= SEA_TOP:
            continue
        if dy > 0 and ((dy + int(t * 6)) % 7) < min(3, 1 + dy // 8):
            continue
        hw = math.sqrt(max(0, r * r - dy * dy))
        arr[y, max(0, int(cx - hw)):min(W, int(cx + hw) + 1)] = lerpc((255, 245, 150), (255, 90, 120), (dy + r) / (2 * r))


MOON = (54, 26, 10)


def draw_moon(arr, top, p, big=False):
    if p < 0.3:
        return
    k = smooth((p - 0.3) / 0.7)
    cx, cy, r = (298, 80, 11) if big else MOON
    yy, xx = np.mgrid[0:SEA_TOP, 0:W]
    m = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & ~((xx - cx - 4) ** 2 + (yy - cy + 2) ** 2 <= r * r)
    arr[:SEA_TOP][m] = np.array(lerpc(top, (250, 245, 210), k), np.int16)


def draw_island(arr, wpos, p):
    col = lerpc((120, 60, 120), (25, 18, 50), p)
    off = int(wpos * 0.06)
    for x in range(W):
        rx = (x + off) % 700 - 60
        if 0 <= rx < 90:
            h = int(9 * math.sin(math.pi * rx / 90) + 3 * math.sin(rx * 0.3) * (rx > 30 and rx < 60))
            if h > 0:
                arr[SEA_TOP - h:SEA_TOP, x] = col


def draw_sea(arr, t, wpos, p, fwlayer, moon_x=MOON[0]):
    for y in range(SEA_TOP, 140):
        v = (y - SEA_TOP) / 40
        arr[y] = lerpc(lerpc((90, 80, 170), (20, 25, 75), p), lerpc((40, 120, 170), (10, 18, 55), p), v)
    arr[SEA_TOP, :] = lerpc((255, 190, 160), (90, 90, 160), p)
    hl = lerpc((255, 190, 190), (90, 100, 170), p)
    for (x0, y, ln, sp) in WAVES:
        x = int((x0 - wpos * 0.35 * sp - t * 6 * sp) % 640) - 160
        if -ln < x < W:
            arr[y, max(0, x):min(W, x + ln)] = hl
    # reflejo del sol
    if p < 1:
        scx = 230
        for y in range(SEA_TOP + 1, 138, 2):
            hw = int((18 - (y - SEA_TOP) * 0.25) * (1 - p) * (0.6 + 0.4 * math.sin(t * 4 + y)))
            if hw > 0:
                off = int(3 * math.sin(t * 2 + y * 0.7))
                arr[y, max(0, scx - hw + off):min(W, scx + hw + off)] = lerpc((255, 230, 140), (255, 150, 120), (y - SEA_TOP) / 38)
    # reflejo de la luna
    if p > 0.3:
        mx = moon_x
        for y in range(SEA_TOP + 2, 138, 2):
            hw = int(6 * smooth((p - 0.3) / 0.7) * (0.5 + 0.5 * math.sin(t * 3 + y * 1.3)))
            if hw > 0:
                off = int(2 * math.sin(t * 2 + y))
                arr[y, max(0, mx - hw + off):min(W, mx + hw + off)] = (190, 195, 220)
    # reflejo de los fuegos artificiales
    if fwlayer is not None:
        for y in range(SEA_TOP + 1, 138):
            src = 2 * SEA_TOP - y
            if src < 0:
                continue
            row = fwlayer[src]
            sh = int(2 * math.sin(t * 5 + y * 0.9))
            row = np.roll(row, sh, axis=0)
            arr[y] = np.maximum(arr[y], (row * 0.45).astype(np.int16))


def shoreline(t):
    return 138 + 2.5 * math.sin(t * 1.1) + 1.0 * math.sin(t * 2.3)


def draw_sand(arr, t, wpos, p):
    sy = shoreline(t)
    base = np.array(lerpc((245, 200, 140), (78, 68, 100), p), np.int16)
    wet = np.array(lerpc((200, 150, 120), (55, 50, 85), p), np.int16)
    ys = np.arange(130, H)
    for y in range(130, H):
        if y < sy:
            continue
        c = wet if y < sy + 6 else base
        arr[y] = c
    cols = (np.arange(W) + int(wpos)) % 640
    tex = SAND_TEX[:, cols]
    region = arr[130:]
    mask = (ys[:, None] >= sy + 6)
    region[(tex == 1) & mask] += 22
    region[(tex == -1) & mask] -= 22
    # espuma
    foam = lerpc((255, 255, 250), (170, 180, 220), p)
    xs = np.arange(W)
    fy = (sy + np.sin(xs * 0.15 + t * 3) * 1.2).astype(int)
    on = ((xs + int(t * 10)) % 7) < 5
    arr[fy[on], xs[on]] = foam
    on2 = ((xs * 3 + int(t * 14)) % 11) < 3
    fy2 = np.clip(fy - 2, 0, H - 1)
    arr[fy2[on2], xs[on2]] = foam


def draw_palms(arr, wpos, p):
    col = np.array(lerpc((90, 40, 80), (14, 8, 30), p), np.int16)
    cols = (np.arange(W) + int(wpos * 0.8)) % PALMS.shape[1]
    sub = PALMS[:, cols]
    y0 = 150 - PALMS.shape[0]
    arr[y0:150][sub] = col


def draw_gulls(d, t, p):
    if p > 0.6:
        return
    for (x0, y0, sp, ph) in GULLS:
        x = (x0 + t * sp) % (W + 40) - 20
        y = y0 + 3 * math.sin(t + ph)
        flap = int(t * 6 + ph) % 2
        c = lerpc((60, 30, 60), (30, 20, 50), p)
        if flap:
            d.line([(x - 3, y - 1), (x, y + 1), (x + 3, y - 1)], fill=c)
        else:
            d.line([(x - 3, y + 1), (x, y), (x + 3, y + 1)], fill=c)


def add_glow(arr, x, y, r, col, inten):
    x0, x1 = max(0, int(x - r)), min(W, int(x + r + 1))
    y0, y1 = max(0, int(y - r)), min(H, int(y + r + 1))
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    g = np.clip(1 - np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r, 0, 1) ** 2 * inten
    g = np.floor(g * 5) / 5
    arr[y0:y1, x0:x1] += (g[..., None] * np.array(col)).astype(np.int16)


# ----------------------------------------------------------------------------- la pareja
SKIN_HER, SKIN_HIM = (242, 192, 152), (214, 158, 118)
HAIR_HER, HAIR_HER_H = (95, 50, 30), (150, 85, 45)
DRESS, DRESS_D = (255, 105, 120), (215, 70, 95)
SHIRT, SHIRT_D = (40, 185, 190), (25, 130, 140)
SHORTS = (205, 180, 120)
HAIR_HIM = (40, 28, 25)


def draw_mug(d, x, y, sc=1):
    """jarra pequeña (x,y = esquina sup. izq.)"""
    d.rectangle([x, y + 1, x + 3, y + 6], fill=(250, 175, 35))
    d.rectangle([x, y, x + 3, y + 1], fill=(255, 255, 250))
    d.point((x + 1, y - 1), fill=(255, 255, 250))
    d.line([(x + 4, y + 2), (x + 5, y + 3), (x + 4, y + 5)], fill=(230, 235, 240))
    d.point((x + 1, y + 3), fill=(255, 230, 120))


def draw_her(d, x, gy, ph, walking, t, cheer=0.0, hold=True):
    swing = math.sin(ph) * 3 if walking else 0
    bob = int(abs(math.sin(ph)) * 1.2) if walking else 0
    g = gy - bob
    wind = 1 + math.sin(t * 2.5)
    # pelo largo (detrás)
    d.polygon([(x - 4, g - 30), (x + 1, g - 30), (x - 1, g - 17), (x - 6 - wind, g - 16), (x - 6, g - 24)], fill=HAIR_HER)
    # piernas
    d.line([(x, g - 11), (x - swing, gy - 1)], fill=SKIN_HER, width=2)
    d.line([(x, g - 11), (x + swing, gy - 1)], fill=SKIN_HER, width=2)
    d.point((x - swing + 1, gy - 1), fill=(120, 60, 30))
    d.point((x + swing + 1, gy - 1), fill=(120, 60, 30))
    # vestido
    fl = int(math.sin(t * 6) > 0)
    d.polygon([(x - 3, g - 22), (x + 3, g - 22), (x + 6 + fl, g - 10), (x - 6 - fl, g - 10)], fill=DRESS)
    d.line([(x - 6 - fl, g - 10), (x + 6 + fl, g - 10)], fill=DRESS_D)
    for fx, fy in ((-2, -16), (2, -13), (-3, -12), (1, -19)):
        d.point((x + fx, g + fy), fill=(255, 235, 240))
    # brazo de adelante
    d.line([(x + 2, g - 21), (x + 4 - swing * 0.4, g - 13)], fill=SKIN_HER, width=1)
    # brazo hacia él (mano tomada o brindando)
    if cheer > 0:
        hx, hy = lerp(x - 7, x - 6, cheer), lerp(g - 14, g - 33, cheer)
        d.line([(x - 2, g - 21), (hx, hy)], fill=SKIN_HER, width=1)
        draw_mug(d, int(hx) - 3, int(hy) - 4)
    elif hold:
        d.line([(x - 2, g - 21), (x - 7, g - 14)], fill=SKIN_HER, width=1)
    # cabeza
    d.ellipse([x - 4, g - 30, x + 4, g - 22], fill=SKIN_HER)
    d.line([(x - 4, g - 30), (x + 3, g - 31)], fill=HAIR_HER, width=2)
    d.line([(x - 4, g - 30), (x - 4, g - 24)], fill=HAIR_HER, width=2)
    d.point((x - 1, g - 31), fill=HAIR_HER_H)
    d.point((x + 2, g - 27), fill=(40, 20, 30))
    d.point((x + 3, g - 25), fill=(255, 130, 140))
    # flor en el pelo
    d.point((x - 3, g - 31), fill=(255, 255, 255))
    d.point((x - 2, g - 32), fill=(255, 90, 160))
    d.point((x - 4, g - 32), fill=(255, 90, 160))


def draw_him(d, x, gy, ph, walking, t, cheer=0.0, hold=True):
    swing = math.sin(ph + math.pi) * 3 if walking else 0
    bob = int(abs(math.sin(ph + math.pi)) * 1.2) if walking else 0
    g = gy - bob
    # piernas
    for s in (-swing, swing):
        d.line([(x, g - 12), (x + s * 0.6, g - 7)], fill=SHORTS, width=3)
        d.line([(x + s * 0.6, g - 7), (x + s, gy - 1)], fill=SKIN_HIM, width=2)
        d.point((x + s + 1, gy - 1), fill=(60, 60, 70))
    # camisa hawaiana
    d.rectangle([x - 4, g - 24, x + 4, g - 12], fill=SHIRT)
    d.line([(x + 4, g - 24), (x + 4, g - 12)], fill=SHIRT_D)
    for fx, fy in ((-2, -21), (1, -17), (-1, -14), (2, -22)):
        d.point((x + fx, g + fy), fill=(255, 225, 90))
    # brazo de atrás
    d.line([(x - 3, g - 22), (x - 4 + swing * 0.4, g - 14)], fill=SKIN_HIM, width=2)
    # brazo hacia ella
    if cheer > 0:
        hx, hy = lerp(x + 7, x + 8, cheer), lerp(g - 14, g - 33, cheer)
        d.line([(x + 3, g - 22), (hx, hy)], fill=SKIN_HIM, width=2)
        draw_mug(d, int(hx) - 1, int(hy) - 4)
    elif hold:
        d.line([(x + 3, g - 22), (x + 7, g - 14)], fill=SKIN_HIM, width=2)
    # cabeza
    d.ellipse([x - 4, g - 33, x + 4, g - 24], fill=SKIN_HIM)
    d.chord([x - 4, g - 34, x + 4, g - 26], 180, 360, fill=HAIR_HIM)
    d.line([(x - 4, g - 30), (x - 4, g - 27)], fill=HAIR_HIM, width=2)
    d.point((x + 2, g - 29), fill=(30, 20, 20))
    d.point((x + 3, g - 26), fill=(170, 90, 70))


def draw_couple(d, t, wpos, walking, cheer=0.0):
    ph = wpos * 0.28
    draw_him(d, CX, GROUND, ph, walking, t, cheer)
    draw_her(d, CX + 14, GROUND, ph, walking, t, cheer)
    if cheer == 0:
        d.point((CX + 7, GROUND - 14), fill=SKIN_HER)


def draw_shadow(d, x, w, p):
    c = lerpc((210, 165, 115), (60, 52, 82), p)
    d.ellipse([x - w, GROUND - 1, x + w, GROUND + 1], fill=c)


# ----------------------------------------------------------------------------- objetos
def draw_coin(d, x, y, letter, t):
    hw = max(1, int(round(7 * abs(math.cos(t * 5)))))
    d.ellipse([x - hw, y - 7, x + hw, y + 7], fill=(250, 195, 40), outline=(140, 80, 10))
    if hw >= 5:
        d.ellipse([x - hw + 2, y - 5, x + hw - 2, y + 5], fill=(255, 228, 95))
        draw_char(d, letter, x - 2, y - 3, 1, (190, 40, 70))
    d.point((x - hw // 2, y - 5), fill=(255, 255, 255))


def draw_beer(d, x, y, t, s=1):
    """jarra de cerveza grande (item), centrada en x,y"""
    x0, y0 = x - 5, y - 6
    d.rectangle([x0, y0, x0 + 9, y0 + 12], fill=(245, 165, 30), outline=(255, 245, 225))
    d.rectangle([x0 + 1, y0 + 1, x0 + 2, y0 + 11], fill=(255, 215, 110))
    d.arc([x0 + 7, y0 + 2, x0 + 13, y0 + 9], 270, 90, fill=(255, 245, 225), width=2)
    for k in range(4):
        d.ellipse([x0 - 1 + k * 3, y0 - 3 - (k % 2), x0 + 3 + k * 3, y0 + 1], fill=(255, 255, 250))
    f = int(t * 12)
    for k in range(3):
        by = y0 + 10 - ((f + k * 4) % 9)
        d.point((x0 + 3 + 2 * k, by), fill=(255, 240, 180))


def draw_shell(d, x, y):
    d.pieslice([x - 4, y - 4, x + 4, y + 4], 180, 360, fill=(255, 190, 200), outline=(200, 120, 140))
    for k in (-2, 0, 2):
        d.line([(x, y), (x + k, y - 3)], fill=(220, 140, 160))


def draw_sparkle(d, x, y, age, col):
    r = age * 40
    for k in range(8):
        a = k * math.pi / 4 + age * 3
        sx, sy = x + math.cos(a) * r, y + math.sin(a) * r
        c = col if (k + int(age * 20)) % 2 else (255, 255, 255)
        d.point((sx, sy), fill=c)
        if age < 0.3:
            d.point((sx + 1, sy), fill=c)
            d.point((sx, sy + 1), fill=c)


def draw_heart_px(d, x, y, sc, col, outline=None):
    draw_char(d, '♥', int(x), int(y), sc, col, shadow=None, outline=outline)


def draw_hut(d, cx, gy, t, p):
    """chiringuito 'BAR 29'. Devuelve luces para el glow."""
    lights = []
    wood, wood_d = lerpc((165, 105, 60), (70, 50, 55), p * 0.6), lerpc((110, 70, 40), (50, 35, 45), p * 0.6)
    d.rectangle([cx - 36, gy - 42, cx - 33, gy], fill=wood_d)
    d.rectangle([cx + 33, gy - 42, cx + 36, gy], fill=wood_d)
    d.rectangle([cx - 38, gy - 20, cx + 38, gy], fill=wood)
    for yy in range(gy - 16, gy, 4):
        d.line([(cx - 38, yy), (cx + 38, yy)], fill=wood_d)
    d.rectangle([cx - 40, gy - 22, cx + 40, gy - 20], fill=lerpc((200, 140, 80), (90, 65, 60), p * 0.6))
    # botellas sobre la barra
    for k, bx in enumerate(range(cx - 30, cx + 30, 9)):
        c = [(60, 150, 80), (140, 80, 30), (60, 150, 80), (200, 170, 60), (140, 80, 30), (60, 150, 80), (200, 170, 60)][k % 7]
        d.rectangle([bx, gy - 28, bx + 2, gy - 23], fill=c)
        d.rectangle([bx + 1, gy - 31, bx + 1, gy - 28], fill=c)
    # letrero
    d.rectangle([cx - 22, gy - 15, cx + 22, gy - 5], fill=(40, 25, 35), outline=(255, 220, 120))
    s = "BAR %d" % EDAD
    neon = (255, 230, 110) if (int(t * 3) % 6) else (255, 120, 170)
    draw_text(d, s, cx - text_w(s) // 2, gy - 13, 1, neon, shadow=None)
    lights.append((cx, gy - 10, 12, neon, 0.35 + 0.35 * p))
    # techo de paja
    straw, straw_d = lerpc((235, 185, 85), (100, 80, 70), p * 0.7), lerpc((195, 140, 55), (75, 60, 55), p * 0.7)
    d.polygon([(cx - 50, gy - 40), (cx, gy - 62), (cx + 50, gy - 40)], fill=straw)
    for k, xx in enumerate(range(cx - 50, cx + 51, 3)):
        ln = 2 + (k * 5) % 4
        d.line([(xx, gy - 40), (xx, gy - 40 + ln)], fill=straw_d)
    for k in range(1, 4):
        d.line([(cx - 50 + k * 10, gy - 40 - k * 4), (cx + 50 - k * 10, gy - 40 - k * 4)], fill=straw_d)
    # guirnalda de luces
    for k in range(13):
        lx = cx - 48 + k * 8
        ly = gy - 36 + int(2 * math.sin(k * math.pi / 3))
        c = hue(k / 13 + int(t * 2) * 0.13, 0.7)
        d.point((lx, ly), fill=c)
        d.point((lx, ly + 1), fill=c)
        lights.append((lx, ly, 5, c, 0.6 * p + 0.1))
    # antorcha tiki
    tx = cx - 52
    d.rectangle([tx - 1, gy - 32, tx + 1, gy], fill=wood_d)
    d.rectangle([tx - 2, gy - 35, tx + 2, gy - 31], fill=(90, 60, 30))
    fh = 4 + (int(t * 12) % 3)
    d.polygon([(tx - 2, gy - 35), (tx + 2, gy - 35), (tx + (int(t * 9) % 3) - 1, gy - 35 - fh)], fill=(255, 150, 40))
    d.point((tx, gy - 37), fill=(255, 245, 160))
    lights.append((tx, gy - 37, 14, (255, 150, 60), 0.4 + 0.5 * p))
    # tabla de surf
    d.ellipse([cx + 40, gy - 38, cx + 49, gy], fill=(80, 200, 255), outline=(30, 90, 140))
    d.line([(cx + 44, gy - 36), (cx + 44, gy - 2)], fill=(255, 90, 150), width=2)
    return lights


def draw_mug_cake(d, cx, base, t, squash=0.0):
    """Pastel-jarra de cerveza con velas '2' y '9'. Devuelve las llamas."""
    w, h = 44, 46
    hh = int(h * (1 - squash))
    ww = int(w * (1 + squash * 0.6))
    x0, x1 = cx - ww // 2, cx + ww // 2
    y0 = base - hh
    # asa
    d.arc([x1 - 6, y0 + 8, x1 + 12, y0 + hh - 8], 270, 90, fill=(240, 245, 250), width=4)
    # vidrio + cerveza
    d.rectangle([x0, y0, x1, base], fill=(235, 240, 245))
    d.rectangle([x0 + 2, y0 + 4, x1 - 2, base - 3], fill=(245, 165, 30))
    d.rectangle([x0 + 2, base - 10, x1 - 2, base - 3], fill=(225, 135, 20))
    d.rectangle([x0 + 4, y0 + 6, x0 + 6, base - 6], fill=(255, 215, 110))
    for k in range(1, 4):
        xx = x0 + k * ww // 4
        d.line([(xx, y0 + 4), (xx, base - 3)], fill=(235, 150, 25))
    # burbujas
    rng = random.Random(3)
    for k in range(10):
        bx = rng.randint(x0 + 6, x1 - 5)
        sp = rng.uniform(8, 16)
        by = base - 4 - ((t * sp + rng.uniform(0, 40)) % (hh - 10))
        d.point((bx, by), fill=(255, 240, 170))
    # corazón y texto en la jarra
    draw_heart_px(d, cx - 5, y0 + 14, 2, (255, 70, 110), outline=(150, 20, 50))
    # espuma (glaseado)
    for k in range(-3, 4):
        r = 7 if k % 2 == 0 else 6
        fx = cx + k * 7
        d.ellipse([fx - r, y0 - 7 - (k % 2) * 2, fx + r, y0 + 5], fill=(255, 254, 245))
    for k, dx in enumerate((-17, -8, 6, 15)):
        ln = 4 + (k * 3) % 5
        d.rectangle([cx + dx, y0 + 3, cx + dx + 2, y0 + 3 + ln], fill=(255, 254, 245))
    # velas número
    flames = []
    num = str(EDAD)
    for i, ch in enumerate(num):
        vx = cx - 13 + i * 15
        vy = y0 - 26
        col = (90, 200, 255) if i == 0 else (255, 100, 170)
        draw_char(d, ch, vx, vy, 3, col, shadow=None, outline=(255, 255, 255))
        wx = vx + 7
        d.line([(wx, vy - 4), (wx, vy - 1)], fill=(60, 50, 50))
        f = int(t * FPS)
        fl = 3 + ((f // 3 + i * 2) % 3 == 0)
        d.ellipse([wx - 2, vy - 5 - fl, wx + 2, vy - 3], fill=(255, 150, 40))
        d.line([(wx, vy - 6 - fl + 1), (wx, vy - 4)], fill=(255, 245, 160))
        flames.append((wx, vy - 6))
    return flames


def draw_bottle(d, x, y, ang=0.0, corked=True):
    c, cd = (90, 185, 130), (50, 130, 90)
    d.ellipse([x - 8, y - 3, x + 4, y + 3], fill=c, outline=cd)
    d.rectangle([x + 3, y - 1, x + 8, y + 1], fill=c)
    d.rectangle([x - 5, y - 1, x + 1, y + 1], fill=(250, 240, 210))
    d.point((x - 6, y - 2), fill=(200, 255, 220))
    if corked:
        d.rectangle([x + 8, y - 1, x + 10, y + 1], fill=(160, 110, 60))


def draw_crab(d, x, y, t):
    c = (235, 70, 50)
    leg = int(t * 10) % 2
    d.ellipse([x - 4, y - 3, x + 4, y + 1], fill=c)
    for s in (-1, 1):
        d.line([(x + s * 3, y), (x + s * 5, y + 2 - leg)], fill=c)
        d.line([(x + s * 1, y + 1), (x + s * 3, y + 3 - (1 - leg))], fill=c)
        d.ellipse([x + s * 6 - 1, y - 6, x + s * 6 + 1, y - 4], fill=c)
        d.line([(x + s * 3, y - 2), (x + s * 6, y - 4)], fill=c)
    d.point((x - 1, y - 4), fill=(20, 20, 20))
    d.point((x + 1, y - 4), fill=(20, 20, 20))


# ----------------------------------------------------------------------------- escenas
def overlay_color(arr, col, a):
    if a <= 0:
        return arr
    return (arr * (1 - a) + np.array(col) * a).astype(np.int16)


def beach_background(t, wpos, p, big_moon=False):
    arr, top = make_sky(p)
    draw_stars(arr, t, p)
    draw_sun(arr, t, p)
    draw_moon(arr, top, p, big=big_moon)
    fw = np.zeros((SEA_TOP, W, 3), np.int16)
    flash = draw_fireworks(fw, t, np.zeros(3))
    arr[:SEA_TOP] += flash.astype(np.int16)
    arr[:SEA_TOP] = np.maximum(arr[:SEA_TOP], fw)
    draw_island(arr, wpos, p)
    draw_sea(arr, t, wpos, p, fw, 298 if big_moon else MOON[0])
    draw_sand(arr, t, wpos, p)
    draw_palms(arr, wpos, p)
    return arr


def scene_boot(t):
    arr = np.zeros((H, W, 3), np.int16)
    arr[:] = (12, 8, 32)
    for (x, y, s) in BOOT_STARS:
        xx = int((x - t * s * 40) % W)
        c = int(90 + 120 * (s / 1.5))
        arr[y, xx] = (c, c, min(255, c + 30))
    for y in range(150, H):   # mini mar en el fondo
        arr[y] = lerpc((30, 60, 140), (15, 25, 70), (y - 150) / 30)
        if (y + int(t * 6)) % 5 == 0:
            arr[y, (np.arange(W) + y * 7 + int(t * 20)) % 9 < 3] = (120, 170, 255)
    arr[150] = (255, 120, 170)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    logo = "AMOR %d" % EDAD
    x0 = (W - text_w(logo, 6)) // 2
    for i, ch in enumerate(logo):
        if ch == ' ':
            continue
        ti = 0.3 + i * 0.16
        if t < ti:
            continue
        yy = int(lerp(-60, 22, ease_out_back(clamp((t - ti) / 0.5))))
        col = love(i / 6 + t * 0.2) if i < 4 else lerpc((255, 200, 40), (255, 255, 255), 0.5 + 0.5 * math.sin(t * 9 + i))
        draw_char(d, ch, x0 + i * 36, yy, 6, col, shadow=(70, 0, 50), outline=(25, 0, 30))
    if t > 1.7:
        draw_text_c(d, "EDICIÓN PLAYA Y CERVEZA", 78, 2, color=(255, 255, 255), shadow=(160, 30, 100),
                    visible=int((t - 1.7) * 25))
    if t > 2.4:
        k = clamp((t - 2.4) / 0.4)
        draw_text_c(d, "1 JUGADORA + 1 ENAMORADO", 98, 1, color=lerpc((12, 8, 32), (255, 200, 220), k), shadow=None)
    if 2.8 < t < 4.4:
        on = ((t - 2.8) % 0.75) < 0.5 if t < 4.0 else int(t * FPS) % 4 < 2
        if on:
            draw_text_c(d, "PRESS START", 118, 2, color=(255, 230, 90), shadow=(120, 60, 0))
    # jarra y corazón saltando a los lados del logo
    if t > 1.2:
        b = abs(math.sin(t * 4)) * 4
        draw_beer(d, 22, int(52 - b), t)
        draw_heart_px(d, 288, 46 - b, 2, (255, 70, 110), outline=(120, 0, 40))
    out = np.asarray(img).astype(np.int16)
    if t > 4.4:
        out = overlay_color(out, (255, 255, 255), smooth((t - 4.4) / 0.6))
    return out


def scene_beach(t, overlay=True):
    f = int(round(t * FPS))
    p = night_at(t)
    wpos = world_at(t)
    sp = speed_at(t)
    walking = sp > 0.05
    arr = beach_background(t, wpos, p)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    draw_gulls(d, t, p)

    # huellas en la arena
    fp_col = lerpc((215, 170, 120), (62, 54, 85), p)
    for k in range(0, int(wpos) // 9 + 1):
        fx = k * 9 - wpos + CX + 4
        if -4 < fx < CX - 2:
            for dy, ox in ((0, 0), (3, 4)):
                xx = fx + ox + (k % 2) * 2
                d.point((xx, GROUND + 3 + dy + (k % 2)), fill=fp_col)
                d.point((xx + 1, GROUND + 3 + dy + (k % 2)), fill=fp_col)

    # chiringuito
    lights = []
    hut_x = WORLD_END + 268 - wpos
    if hut_x < W + 70:
        lights = draw_hut(d, int(hut_x), GROUND - 4, t, p)

    # conchas
    for tc in SHELLS:
        sx = world_at(tc) + CX + 30 - wpos
        if -10 < sx < W + 10:
            draw_shell(d, int(sx), GROUND + 8)

    # coleccionables
    items = [(tc, l) for tc, l in LETTERS] + [(tc, 'beer') for tc in BEERS]
    for tc, kind in items:
        ix = world_at(tc) + CX + 22 - wpos
        iy = GROUND - 40 + 2 * math.sin(t * 4 + tc)
        if t < tc:
            if -10 < ix < W + 10:
                if kind == 'beer':
                    draw_beer(d, int(ix), int(iy), t)
                else:
                    draw_coin(d, int(ix), int(iy), kind, t)
        elif t < tc + 0.9:
            age = t - tc
            col = (255, 200, 60) if kind == 'beer' else (255, 90, 150)
            draw_sparkle(d, CX + 22, GROUND - 40, age, col)
            label = "+1 🍺" if kind == 'beer' else "+♥"
            draw_text(d, label, CX + 14, int(GROUND - 56 - age * 25), 1, (255, 255, 255), shadow=(120, 0, 80))

    # pastel-jarra
    flames = []
    if t > T_CAKE:
        ccx = 180
        if t < T_CAKE_LAND:
            s = (t - T_CAKE) / (T_CAKE_LAND - T_CAKE)
            base = int(lerp(-80, GROUND + 2, s * s))
            squash = 0
        else:
            s = t - T_CAKE_LAND
            base = GROUND + 2
            squash = 0.18 * math.exp(-s * 8) * math.cos(s * 30)
        draw_shadow(d, ccx, 26 if t > T_CAKE_LAND - 0.2 else 10, p)
        flames = draw_mug_cake(d, ccx, base, t, max(-0.15, squash))
        if T_CAKE_LAND <= t < T_CAKE_LAND + 0.8:
            age = t - T_CAKE_LAND
            rr = random.Random(11)
            for _ in range(30):
                vx, vy = rr.uniform(-70, 70), rr.uniform(-50, -15)
                px, py = ccx + vx * age, GROUND + vy * age + 90 * age * age
                if py <= GROUND + 3:
                    d.point((px, py), fill=lerpc((250, 215, 160), (110, 100, 130), p))

    # cangrejito
    if t > 30.0:
        crx = 238 + 14 * math.sin((t - 30) * 0.9)
        draw_crab(d, int(crx), GROUND + 10, t)

    # botella con mensaje
    if T_BOTTLE < t < DIALOG_END:
        if t < T_POP:
            s = smooth((t - T_BOTTLE) / (T_POP - T_BOTTLE))
            bx = lerp(340, 150, s)
            by = lerp(118, GROUND + 6, s * s) + 2 * math.sin(t * 5)
            draw_bottle(d, int(bx), int(by))
        else:
            draw_bottle(d, 150, GROUND + 6, corked=False)
            a = t - T_POP
            if a < 1.2:
                d.rectangle([158 + a * 40, GROUND + 5 - 60 * a + 70 * a * a, 160 + a * 40, GROUND + 7 - 60 * a + 70 * a * a],
                            fill=(160, 110, 60))
                draw_sparkle(d, 160, GROUND + 6, a * 0.8, (255, 230, 150))

    # pareja
    cheer = 0.0
    if T_SALUD - 0.9 < t < T_SALUD + 1.6:
        cheer = smooth((t - (T_SALUD - 0.9)) / 0.8) * (1 - smooth((t - (T_SALUD + 1.0)) / 0.6))
    draw_shadow(d, CX + 7, 14, p)
    draw_couple(d, t, wpos, walking, cheer)

    # brindis: chispas de espuma
    if T_SALUD <= t < T_SALUD + 1.0:
        a = t - T_SALUD
        rr = random.Random(5)
        for _ in range(24):
            vx, vy = rr.uniform(-40, 40), rr.uniform(-70, -20)
            px = CX + 7 + vx * a
            py = GROUND - 38 + vy * a + 100 * a * a
            d.point((px, py), fill=(255, 255, 250) if rr.random() < 0.6 else (255, 220, 120))
    # corazones que suben
    heart_times = [6.0, 8.8, 11.6, 14.4, T_SALUD + 0.1, T_SALUD + 0.4, 23.0, 26.0, 30.0, 32.5]
    for ht in heart_times:
        a = t - ht
        if 0 <= a < 1.6:
            hx = CX + 4 + 3 * math.sin(a * 6)
            hy = GROUND - 44 - a * 26
            col = (255, 80, 130) if a < 1.2 or int(a * 15) % 2 else (255, 180, 200)
            draw_heart_px(d, hx, hy, 1, col)

    # confeti
    if t > T_LEVEL:
        rr = random.Random(123)
        for _ in range(90):
            ts = rr.uniform(T_LEVEL, 34.5)
            v = rr.uniform(22, 45)
            x0 = rr.uniform(0, W)
            amp, fr = rr.uniform(3, 9), rr.uniform(2, 4)
            col = hue(rr.random(), 0.6)
            if t < ts:
                continue
            y = -4 + v * (t - ts)
            if y > GROUND + 10:
                continue
            x = x0 + amp * math.sin(fr * (t - ts) + x0)
            if (f + int(x0)) % 6 < 3:
                d.rectangle([x, y, x + 1, y], fill=col)
            else:
                d.rectangle([x, y, x, y + 1], fill=col)

    out = np.asarray(img).astype(np.int16)
    for (lx, ly, r, c, inten) in lights:
        add_glow(out, lx, ly, r, c, inten)
    for (fx, fy) in flames:
        add_glow(out, fx, fy, 10, (255, 170, 60), 0.5 + 0.3 * p)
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
    if 5.4 < t < 34.0:
        draw_text(d, "P1 ♥ P2", 6, 5, 1, (255, 255, 255), shadow=(60, 0, 50))
        word = "TE AMO"
        x = (W - text_w(word, 1)) // 2
        got = {ch: tc for tc, ch in LETTERS}
        for i, ch in enumerate(word):
            if ch == ' ':
                continue
            if t >= got[ch]:
                flash = 14.0 < t < 15.6 and int(t * 10) % 2
                col = (255, 255, 255) if flash else love(i / 6 + t * 0.4)
            else:
                col = (110, 90, 120)
            draw_char(d, ch, x + i * 6, 5, 1, col, shadow=(60, 0, 50))
        s = "🍺x%02d" % beers_at(t)
        draw_text(d, s, W - 6 - text_w(s), 5, 1, (255, 215, 90), shadow=(100, 50, 0))

    if 5.4 < t < 6.9:
        draw_text_c(d, "NIVEL 1: LA PLAYA", 40, 2, color=(255, 255, 255), shadow=(160, 30, 100),
                    visible=int((t - 5.4) * 30))
        if t > 5.9:
            draw_text_c(d, "MISIÓN: CONSENTIRTE", 60, 1, color=(255, 225, 120))
    if 14.0 < t < 15.8:
        draw_text_c(d, "¡T-E A-M-O COMPLETO!", 38, 2, color=lambda i: love(i / 20 + t), shadow=(60, 0, 50),
                    wave=lambda i: 2 * math.sin(t * 10 + i * 0.6))
        draw_text_c(d, "(Y LO DIGO EN SERIO)", 58, 1, color=(255, 230, 200))
    if T_SALUD - 0.1 < t < T_SALUD + 1.8:
        s = clamp((t - T_SALUD + 0.1) / 0.3)
        sc = max(1, min(4, 1 + int(3 * ease_out_back(s) + 0.4)))
        draw_text_c(d, "¡SALUD!", 30, sc, color=(255, 215, 80) if int(t * 8) % 2 else (255, 255, 240),
                    shadow=(120, 50, 0), outline=(60, 20, 0))
        if t > T_SALUD + 0.4:
            draw_text_c(d, "+2 🍺", 70, 1, color=(255, 255, 255))

    # título
    if T_TITLE < t < 29.2:
        yoff = -int(((t - 28.2) / 1.0) ** 2 * 140) if t > 28.2 else 0
        line1 = "¡FELIZ CUMPLEAÑOS"
        x0 = (W - text_w(line1, 3)) // 2
        for i, ch in enumerate(line1):
            ti = T_TITLE + 0.3 + i * 0.05
            if t < ti:
                continue
            s = clamp((t - ti) / 0.35)
            dy = (1 - ease_out_back(s)) * -40 + 2 * math.sin(t * 5 + i * 0.5) * s
            draw_char(d, ch, x0 + i * 18, int(22 + dy + yoff), 3, love(i / len(line1) + t * 0.25),
                      shadow=(40, 0, 30), outline=(40, 0, 30))
        line2 = NOMBRE + "!"
        sc = 5 if len(line2) <= 9 else 4
        x0 = (W - text_w(line2, sc)) // 2
        for i, ch in enumerate(line2):
            ti = T_TITLE + 1.3 + i * 0.13
            if t < ti:
                continue
            s = clamp((t - ti) / 0.45)
            dy = (1 - ease_out_back(s)) * -80 + 3 * math.sin(t * 4 + i * 0.9) * s
            pulse = 0.5 + 0.5 * math.sin(t * 6 + i)
            col = lerpc(love(i / 8 + t * 0.2 + 0.5), (255, 255, 255), 0.25 * pulse)
            draw_char(d, ch, x0 + i * 6 * sc, int(52 + dy + yoff), sc, col, shadow=(40, 0, 30), outline=(40, 0, 30))
        if t > T_TITLE + 2.4 and yoff == 0:
            rr = random.Random(int(t * 8))
            for _ in range(6):
                sx, sy = rr.randint(50, 270), rr.randint(48, 90)
                c = love(rr.random())
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    d.point((sx + dx, sy + dy), fill=c)

    # nivel 29
    if T_LEVEL < t < 33.4:
        col = (255, 235, 80) if int(t * FPS) % 6 < 3 else (255, 255, 255)
        s = "¡NIVEL %d" % EDAD
        x0 = (W - text_w(s, 3)) // 2
        for i, ch in enumerate(s):
            ti = T_LEVEL + i * 0.04
            if t < ti:
                continue
            dy = (1 - ease_out_back(clamp((t - ti) / 0.3))) * -40
            draw_char(d, ch, x0 + i * 18, int(16 + dy), 3, col, shadow=(120, 40, 0), outline=(40, 10, 0))
        if t > T_LEVEL + 0.5:
            draw_text_c(d, "DESBLOQUEADO!", 44, 2, color=lambda i: love(i / 13 + t), shadow=(60, 0, 50))

    # carta (pergamino)
    for k, (ts, lines) in enumerate(DIALOG):
        te = DIALOG[k + 1][0] if k + 1 < len(DIALOG) else DIALOG_END
        if not (ts <= t < te):
            continue
        open_s = clamp((t - ts) / 0.3) if k == 0 else 1
        cxm = W // 2
        hw = int(152 * open_s)
        bx0, bx1, by0, by1 = cxm - hw, cxm + hw, 6, 58
        if hw > 2:
            d.rectangle([bx0, by0, bx1, by1], fill=(246, 232, 196), outline=(150, 100, 50))
            d.rectangle([bx0 + 2, by0 + 2, bx1 - 2, by1 - 2], outline=(215, 180, 120))
        for ex in (bx0 - 4, bx1 - 1):
            d.rectangle([ex, by0 - 2, ex + 5, by1 + 2], fill=(220, 195, 145), outline=(150, 100, 50))
        if open_s < 1:
            continue
        n = int((t - ts - 0.3) * CPS) if k == 0 else int((t - ts) * CPS)
        l1, l2 = lines
        draw_text(d, l1, 16, 15, 2, (110, 55, 25), shadow=(225, 200, 160), visible=max(0, n))
        draw_text(d, l2, 16, 35, 2, (205, 35, 75), shadow=(225, 200, 160), visible=max(0, n - len(l1)))
        if n > len(l1) + len(l2) and int(t * 4) % 2 == 0:
            draw_char(d, '♥', 296, 47, 1, (205, 35, 75), shadow=None)


def scene_menu(t):
    base = scene_beach(t, overlay=False)
    k = 1 - 0.6 * smooth((t - T_MENU) / 0.3)
    base = (base * k).astype(np.int16)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 44, 310, 130], fill=(30, 10, 40), outline=(255, 255, 255))
    d.rectangle([12, 46, 308, 128], outline=(255, 90, 150))
    q = "¿JUGAMOS MUCHOS AÑOS MÁS?"
    draw_text_c(d, q, 58, 2, color=(255, 255, 255), shadow=(150, 30, 100))
    if t < 50.5:
        blink = int(t * FPS) % 4 < 2 if t > 50.1 else True
        draw_text(d, "SÍ", 66, 92, 2, (255, 230, 90), shadow=(120, 60, 0))
        if blink:
            draw_text(d, "¡OBVIO SÍ!", 148, 92, 2, (255, 230, 90) if t < 50.1 else love(t * 3), shadow=(120, 60, 0))
        cur_x = 50 if t < 49.6 else 132
        if int(t * 3) % 2 == 0 or t > 49.6:
            draw_char(d, '►', cur_x, 92, 2, (255, 90, 160), shadow=None)
    else:
        draw_text_c(d, "♥ JUGADOR 2 SE UNIÓ ♥", 86, 2, color=lambda i: love(i / 20 + t), shadow=(60, 0, 50))
        draw_text_c(d, "PARA SIEMPRE", 108, 1, color=(255, 230, 200))
    out = np.asarray(img).astype(np.int16)
    if t > 51.0:
        out = overlay_color(out, (255, 255, 255), smooth((t - 51.0) / 0.3))
    return out


def level_display(t):
    a = t - 52.0
    if a < 0:
        return "%d" % EDAD
    # acelera: de 29 a 99 y luego infinito
    n = EDAD + int(70 * (a / 2.6) ** 2.2)
    if n >= 99 or a > 2.6:
        return "∞"
    return "%d" % n


def scene_final(t):
    p = 1.0
    arr = beach_background(t, WORLD_END, p, big_moon=True)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    draw_text_c(d, "FELIZ CUMPLEAÑOS", 10, 2, color=(255, 255, 255), shadow=(150, 30, 100))
    sc = 5 if len(NOMBRE) <= 9 else 4
    draw_text_c(d, NOMBRE, 35, sc, color=lambda i: love(i / 7 + t * 0.3), shadow=(40, 0, 30),
                outline=(40, 0, 30), wave=lambda i: 3 * math.sin(t * 5 + i * 0.9))
    lv = level_display(t)
    label = "NIVEL JUNTOS: "
    s = label + (lv if lv != "∞" else "XX")
    x0 = (W - text_w(s, 2)) // 2
    draw_text(d, label, x0, 80, 2, (255, 225, 120), shadow=(100, 40, 0))
    inf = lv == "∞"
    if inf:   # infinito grande y latiendo
        ix, iy = x0 + len(label) * 12, 79 - (1 if int(t * 6) % 2 else 0)
        for w_, c_ in ((5, (40, 0, 30)), (2, love(t))):
            d.ellipse([ix, iy, ix + 12, iy + 10], outline=c_, width=w_)
            d.ellipse([ix + 11, iy, ix + 23, iy + 10], outline=c_, width=w_)
    else:
        draw_text(d, lv, x0 + len(label) * 12, 80, 2, (255, 255, 255), shadow=(100, 40, 0))
    # pareja abrazada mirando el mar
    draw_shadow(d, CX + 70, 14, p)
    draw_him(d, CX + 64, GROUND, 0, False, t)
    draw_her(d, CX + 78, GROUND, 0, False, t)
    d.point((CX + 71, GROUND - 14), fill=SKIN_HER)
    # corazón latiendo sobre ellos
    beat = 1 if math.sin(t * 7) > 0.3 else 0
    if t < 55.4:
        draw_heart_px(d, CX + 71 - 5 - beat * 2, GROUND - 52 - beat * 2, 2 + beat, (255, 60, 110), outline=(90, 0, 40))
    elif t < 55.9:
        a = (t - 55.4) / 0.5
        draw_heart_px(d, CX + 66, GROUND - 52 - a * 80, 2, (255, 120, 170))
    if t > 56.2:
        draw_text_c(d, "TE AMO ♥", 104, 3, color=lambda i: love(i / 8 + t * 0.5), shadow=(40, 0, 30), outline=(40, 0, 30))
    out = np.asarray(img).astype(np.int16)
    if t < T_FINAL + 0.5:
        out = overlay_color(out, (255, 255, 255), 1 - smooth((t - T_FINAL) / 0.5))
    if t > 58.2:
        out = overlay_color(out, (0, 0, 0), smooth((t - 58.2) / 0.8))
    return out


def render(f):
    t = f / FPS
    if t < 5.0:
        return scene_boot(t)
    if t < T_MENU:
        return scene_beach(t)
    if t < T_FINAL:
        return scene_menu(t)
    return scene_final(t)


# ----------------------------------------------------------------------------- música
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
    return np.where((ph % 1) < duty, 1.0, -1.0) * envelope(n, decay=decay) * vol


def tri(f, dur, vol=0.15, decay=0.0):
    n = int(dur * SR)
    ph = np.arange(n) * f / SR
    w = np.round((2 * np.abs(2 * (ph % 1) - 1) - 1) * 8) / 8
    return w * envelope(n, decay=decay) * vol


def bell(f, dur, vol=0.1):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.5) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 7)
    return w * envelope(n, a=0.002, r=0.05) * vol


def steel(f, dur, vol=0.1):
    """tambor metálico caribeño"""
    n = int((dur + 0.3) * SR)
    tt = np.arange(n) / SR
    w = (np.sin(2 * np.pi * f * tt) + 0.55 * np.sin(2 * np.pi * 2.01 * f * tt) * np.exp(-tt * 4)
         + 0.3 * np.sin(2 * np.pi * 3.97 * f * tt) * np.exp(-tt * 9))
    return w * np.exp(-tt * 3.2) * envelope(n, a=0.003, r=0.05) * vol


def marimba(f, dur, vol=0.06):
    n = int(min(dur, 0.4) * SR)
    tt = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 30)
    return w * np.exp(-tt * 12) * envelope(n, a=0.002, r=0.02) * vol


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


def shaker(vol=0.03):
    n = int(0.07 * SR)
    tt = np.arange(n) / SR
    w = NRNG.uniform(-1, 1, n)
    w = np.diff(np.concatenate([[0], w]))
    return w * np.sin(np.pi * tt / tt[-1]) * vol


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
        elif style == 'beach':
            add(t, steel(midi(n + tr + 12), dur, 0.13))
            add(t, sq(midi(n + tr), dur * 0.9, 0.035, duty=0.25))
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
        if style == 'beach':
            # bajo caribeño + marimba a contratiempo + shaker
            add(b0, tri(midi(root + 12), beat * 1.4, 0.17))
            add(b0 + beat * 1.5, tri(midi(root + 19), beat * 0.5, 0.14))
            add(b0 + beat * 2, tri(midi(root + 12), beat * 0.9, 0.15))
            for k in (0.5, 1.5, 2.5):
                for tn in tones[:3]:
                    add(b0 + k * beat, marimba(midi(tn + 12), beat * 0.4, 0.035))
            for k in range(6):
                add(b0 + k * beat / 2, shaker(0.05 if k % 2 else 0.03))
            add(b0, kick(0.22))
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


def clink(t0):
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    w = (np.sin(2 * np.pi * 2650 * tt) + 0.6 * np.sin(2 * np.pi * 3720 * tt) + 0.4 * np.sin(2 * np.pi * 5210 * tt)) * np.exp(-tt * 9)
    add(t0, w * 0.10)
    add(t0 + 0.05, noise(0.8, 0.03, 4) * np.linspace(1, 0.2, int(0.8 * SR)))  # fizz


def build_audio(path):
    # olas del mar
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    ocean = NRNG.uniform(-1, 1, n)
    ocean = np.convolve(ocean, np.ones(60) / 60, mode='same') * 7
    swell = (0.5 + 0.5 * np.sin(2 * np.pi * tt / 5.3)) ** 2
    lvl = np.where(tt < 4.8, 0.004, 0.022)
    lvl = np.where((tt > 21) & (tt < 31), 0.010, lvl)
    BUF[:n] += ocean * swell * lvl

    # arranque
    for i, nn in enumerate([60, 64, 67, 72, 76, 79, 84]):
        add(0.3 + i * 0.07, steel(midi(nn), 0.2, 0.08))
    add(1.0, sq(midi(84), 0.5, 0.06, duty=0.5, decay=4, vib=0.01))
    add(1.0, steel(midi(79), 0.6, 0.08))
    for k in range(18):
        add(1.7 + k / 25, sq(1400, 0.015, 0.022))
    add(4.0, sq(midi(84), 0.06, 0.09))
    add(4.08, sq(midi(96), 0.06, 0.09))
    add(4.2, sq(midi(84), 0.06, 0.09))
    add(4.28, sq(midi(96), 0.15, 0.09, decay=8))
    add(4.4, noise(0.6, 0.12, 4, smooth_k=6))

    # gaviotas
    for g in (6.3, 6.55, 12.1, 12.35):
        add(g, slide(1500, 950, 0.22, 0.025, duty=0.25))

    # estrofa 1 (playera)
    play_hb(5.4, 0.42, 0, 'beach')
    for tc, _ in LETTERS:
        add(tc, sq(988, 0.07, 0.08))
        add(tc + 0.07, sq(1319, 0.35, 0.08, decay=7))
    for tc in BEERS:   # "glu-glu" + destello
        for i, nn in enumerate([76, 79, 84]):
            add(tc + i * 0.05, steel(midi(nn + 12), 0.1, 0.06))
        add(tc, slide(300, 700, 0.12, 0.03, duty=0.25))
    t_end = 5.4 + 25 * 0.42
    for i, nn in enumerate([72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 89, 91, 93, 95, 96]):
        add(14.0 + i * 0.035, sq(midi(nn), 0.05, 0.06, duty=0.25))
    # puente tranquilo hasta el chiringuito
    for k in range(10):
        nn = [60, 64, 67, 71, 72, 71, 67, 64, 62, 67][k]
        add(t_end + 0.2 + k * 0.21, marimba(midi(nn + 12), 0.3, 0.05))
        add(t_end + 0.2 + k * 0.21, shaker(0.025))
    # brindis
    for i, nn in enumerate([67, 72, 76]):
        add(T_SALUD - 0.5 + i * 0.12, steel(midi(nn + 12), 0.15, 0.06))
    clink(T_SALUD)
    for i, nn in enumerate([72, 76, 79, 84]):
        add(T_SALUD + 0.25 + i * 0.07, sq(midi(nn), 0.1, 0.06, duty=0.25))
    for nn in (76, 79, 84):
        add(T_SALUD + 0.55, steel(midi(nn), 0.8, 0.05))
    # anochecer: acordes suaves
    for k, ch in enumerate([[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]]):
        for j, nn in enumerate(ch):
            add(19.5 + k * 0.38 + j * 0.03, bell(midi(nn + 12), 0.8, 0.03))
    add(20.3, slide(200, 1200, 0.7, 0.04, duty=0.25))
    # fuegos + estrofa 2
    add(T_TITLE, kick(0.5))
    add(T_TITLE, noise(1.6, 0.2, 3, smooth_k=2))
    play_hb(T_TITLE + 0.3, 0.38, 2, 'rock', harmony=True)
    # caída del pastel
    add(T_CAKE, slide(1500, 250, 0.5, 0.05, duty=0.25))
    add(T_CAKE_LAND, kick(0.6))
    add(T_CAKE_LAND, noise(0.3, 0.12, 12, smooth_k=20))
    # nivel desbloqueado
    for i, nn in enumerate([72, 76, 79, 84, 88, 91, 96]):
        add(T_LEVEL + i * 0.06, sq(midi(nn), 0.08, 0.08, duty=0.25))
    for nn in (84, 88, 91):
        add(T_LEVEL + 0.45, sq(midi(nn), 0.9, 0.05, vib=0.01, decay=1.5))
    add(T_LEVEL + 0.45, tri(midi(48), 0.9, 0.18, decay=1.5))
    add(T_LEVEL, noise(1.5, 0.14, 3, smooth_k=2))
    # botella flotando
    for k in range(8):
        add(T_BOTTLE + 0.2 + k * 0.22, marimba(midi([72, 76, 79, 76, 74, 77, 81, 79][k] + 12), 0.3, 0.04))
    # corcho
    add(T_POP, slide(900, 250, 0.12, 0.08, duty=0.5))
    add(T_POP, noise(0.05, 0.12, 60))
    # caja musical para la carta
    play_hb(T_POP + 0.25, 0.53, 0, 'box')
    for k, (ts, lines) in enumerate(DIALOG):
        txt = lines[0] + lines[1]
        st = ts + (0.3 if k == 0 else 0.0)
        for i, ch in enumerate(txt):
            if ch != ' ':
                add(st + (i + 1) / CPS, sq(1046 if i % 2 else 988, 0.016, 0.018, duty=0.25))
    # menú
    add(49.6, sq(1200, 0.04, 0.07))
    add(50.1, sq(midi(84), 0.07, 0.09))
    add(50.17, sq(midi(91), 0.3, 0.09, decay=6))
    for i, nn in enumerate([72, 76, 79, 84, 88]):
        add(50.5 + i * 0.07, steel(midi(nn), 0.3, 0.06))
    # final
    for i, nn in enumerate([60, 64, 67, 72, 76, 79, 84, 88]):
        add(T_FINAL + i * 0.05, sq(midi(nn), 0.08, 0.05, duty=0.25))
    # contador de nivel
    prev = None
    for k in range(int(3.0 * FPS)):
        tt0 = 52.0 + k / FPS
        lv = level_display(tt0)
        if lv != prev:
            if lv == "∞":
                for j, nn in enumerate([84, 88, 91, 96]):
                    add(tt0 + j * 0.06, bell(midi(nn), 1.2, 0.07))
                prev = lv
                break
            add(tt0, sq(midi(60 + min(36, int(lv) - EDAD) // 2 + 12), 0.03, 0.04, duty=0.25))
            prev = lv
    fin = [(67, .75), (67, .25), (69, 1), (67, 1), (72, 1), (71, 2)]
    tb = 55.4
    for nn, b in [(77, .75), (77, .25), (76, 1), (72, 1), (74, 1), (72, 3)]:
        add(tb, steel(midi(nn + 12), b * 0.42, 0.09))
        add(tb, bell(midi(nn), b * 0.42 + 0.4, 0.05))
        tb += b * 0.42
    add(55.4, tri(midi(41), 0.9, 0.16))
    add(56.3, tri(midi(43), 0.4, 0.16))
    add(56.7, tri(midi(36), 1.8, 0.16, decay=1))
    for nn in (60, 64, 67, 72):
        add(56.7, sq(midi(nn), 1.6, 0.025, duty=0.25, decay=1.2))
    for k in range(8):
        add(56.8 + k * 0.14, bell(midi([84, 88, 91, 96][k % 4]), 0.6, 0.035))
    for fw in FIREWORKS:
        if fw.whistle:
            add(fw.tb - 0.7, slide(500, 1400, 0.6, 0.010, duty=0.5))
        add(fw.tb, noise(0.7, 0.16 if (fw.big or fw.heart) else 0.08, 7, smooth_k=12))
        crack = np.zeros(int(0.8 * SR))
        for ii in NRNG.integers(int(0.2 * SR), len(crack) - 200, 30):
            crack[ii:ii + 120] += NRNG.uniform(-1, 1, 120) * np.exp(-np.arange(120) / 30)
        add(fw.tb, crack * (0.035 if fw.big else 0.022))

    out = BUF[:int(SR * DUR)]
    fade = np.ones(len(out))
    nf = int(0.8 * SR)
    fade[-nf:] = np.linspace(1, 0, nf)
    out = out * fade
    out = out / max(1e-6, np.max(np.abs(out))) * 0.9
    out = np.round(out * 2048) / 2048
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((out * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------------------- main
def upscale(arr):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    up = np.repeat(np.repeat(a, SCALE, axis=0), SCALE, axis=1)
    up[SCALE - 1::SCALE] = (up[SCALE - 1::SCALE].astype(np.uint16) * 3 // 4).astype(np.uint8)
    return up


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--preview':
        for ts in sys.argv[2:]:
            f = int(float(ts) * FPS)
            Image.fromarray(np.clip(render(f), 0, 255).astype(np.uint8)).resize((W * 3, H * 3), Image.NEAREST) \
                .save(os.path.join(os.environ.get('PREVIEW_DIR', '.'), 'amor_%05.1f.png' % float(ts)))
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
