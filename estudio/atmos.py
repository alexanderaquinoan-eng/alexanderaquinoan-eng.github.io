"""Atmósfera y profundidad para el render (gratis, solo numpy/PIL).

Flags que activa en cualquier segmento:
  niebla, niebla:0.6        niebla que se desliza (más densa abajo); el número es la densidad (0–1)
  polvo                     motas de polvo flotando, iluminadas
  lluvia, lluvia:fuerte     lluvia en diagonal
  ceniza                    partículas que caen lentas (ceniza / nieve sucia)
  brasas                    chispas cálidas que suben
  rayos:x,y                 rayos de luz volumétricos desde (x,y) del lienzo 1188x2112 (ventana, puerta, linterna)
  dof                       desenfoque de profundidad: el fondo se desenfoca y las capas cercanas quedan nítidas
  aberracion                separación de color leve en los bordes (lente)
  luz_parpadea              foco que falla (parpadeos irregulares fuertes)

Paralaje 2.5D: una escena puede devolver extra = {"capas": [(imagen_RGBA_1188x2112, profundidad), ...]}.
profundidad 0 = pegada al fondo, 1 = muy cerca de cámara. Se dibujan encima del fondo y se mueven más que él
con la cámara, lo que da sensación de profundidad real.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920


def _ruido_tile(w, h, escala, blur, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((h // escala + 2, w // escala + 2)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8), "L").resize((w + 2 * escala, h + 2 * escala), Image.BICUBIC)
    im = im.crop((escala, escala, escala + w, escala + h)).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(im).astype(np.float32) / 255.0
    # hacerla repetible en horizontal (mezcla de bordes)
    k = w // 6
    r = np.linspace(0, 1, k)[None, :]
    a[:, :k] = a[:, :k] * r + a[:, -k:] * (1 - r)
    return a[:, : w - k]


_cache = {}


def _niebla_tex():
    if "niebla" not in _cache:
        hw, hh = W // 2, H // 2
        t1 = _ruido_tile(hw + hw // 5, hh, 90, 28, 101)
        t2 = _ruido_tile(hw + hw // 5, hh, 45, 14, 202)
        grad = np.linspace(0.35, 1.0, hh, dtype=np.float32)[:, None] ** 1.3
        _cache["niebla"] = (t1, t2, grad)
    return _cache["niebla"]


def niebla(arr, tt, dens=0.5, color=(120, 130, 150)):
    t1, t2, grad = _niebla_tex()
    hw = W // 2
    o1 = int(tt * 14) % t1.shape[1]; o2 = int(-tt * 26) % t2.shape[1]
    a = np.roll(t1, -o1, 1)[:, :hw] * 0.6 + np.roll(t2, -o2, 1)[:, :hw] * 0.4
    a = np.clip((a - 0.35) * 1.8, 0, 1) * grad * dens * 0.55
    a = np.repeat(np.repeat(a, 2, 0), 2, 1)[..., None]
    arr[:] = arr * (1 - a) + np.array(color, np.float32) * a


def _sprite(r, suave=True):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    d = np.sqrt(x * x + y * y) / r
    return (np.clip(1 - d, 0, 1) ** (2.2 if suave else 1.0))[..., None]


def _particulas(arr, tt, n, seed, vel, amp, tam, color, brillo, sube=False):
    rng = np.random.default_rng(seed)
    x0 = rng.random(n) * W; y0 = rng.random(n) * H
    vx = (rng.random(n) - 0.5) * vel[0]; vy = (0.4 + rng.random(n)) * vel[1] * (-1 if sube else 1)
    ph = rng.random(n) * 6.28; ws = 0.3 + rng.random(n) * 0.8
    tams = (tam * (0.5 + rng.random(n))).astype(int) + 1
    al = brillo * (0.4 + 0.6 * rng.random(n)) * (0.6 + 0.4 * np.sin(tt * 2.1 + ph * 3))
    xs = (x0 + vx * tt + amp * np.sin(ws * tt + ph)) % W
    ys = (y0 + vy * tt + amp * 0.5 * np.cos(ws * 0.7 * tt + ph)) % H
    col = np.array(color, np.float32)
    for x, y, r, a in zip(xs.astype(int), ys.astype(int), tams, al):
        sp = _cache.setdefault(("sp", r), _sprite(r))
        x0_, y0_ = x - r, y - r
        ax0, ay0, ax1, ay1 = max(0, x0_), max(0, y0_), min(W, x0_ + 2 * r + 1), min(H, y0_ + 2 * r + 1)
        if ax1 <= ax0 or ay1 <= ay0: continue
        arr[ay0:ay1, ax0:ax1] += sp[ay0 - y0_:ay1 - y0_, ax0 - x0_:ax1 - x0_] * col * a


def lluvia(arr, tt, fuerte=False):
    n = 380 if fuerte else 200
    rng = np.random.default_rng(7)
    x0 = rng.random(n) * (W + 400); y0 = rng.random(n) * H
    sp = 2300 + rng.random(n) * 900; L = 40 + rng.random(n) * 60
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for x, y, v, l in zip(x0, y0, sp, L):
        yy = (y + v * tt) % (H + 200) - 100; xx = (x - 0.28 * v * tt) % (W + 400) - 200
        d.line([(xx, yy), (xx + 0.28 * l, yy - l)], fill=int(70 + 60 * (v > 2800)), width=2)
    a = np.asarray(im).astype(np.float32)[..., None] / 255.0
    arr += a * np.array([150, 165, 190], np.float32) * (0.9 if fuerte else 0.7)
    arr *= 0.97


def rayos(arr, tt, fx, fy, color=(150, 170, 220), fuerza=0.35):
    key = ("rayos_bandas",)
    if key not in _cache:
        rng = np.random.default_rng(31)
        b = np.convolve(rng.random(2048), np.ones(24) / 24, "same")
        _cache[key] = (b - b.min()) / (b.max() - b.min() + 1e-9)
    bandas = _cache[key]
    ys, xs = _cache.setdefault("grid", np.mgrid[0:H:2, 0:W:2].astype(np.float32))
    dx, dy = xs - fx, ys - fy
    ang = np.arctan2(dy, dx)
    r = np.sqrt(dx * dx + dy * dy)
    idx = ((ang / (2 * np.pi) + 0.5 + 0.004 * math.sin(tt * 0.6)) * 2047).astype(int) % 2048
    b = bandas[idx] ** 2.2
    cono = np.clip(np.cos(ang - math.pi / 2), 0, 1) ** 1.5 if fy < H * 0.6 else 1.0   # desde arriba: caen hacia abajo
    caida = np.exp(-r / 900.0) * np.clip(r / 60.0, 0, 1)
    a = b * cono * caida * fuerza * (0.85 + 0.15 * math.sin(tt * 1.7))
    a = np.repeat(np.repeat(a, 2, 0), 2, 1)[:H, :W, None]
    arr += a * np.array(color, np.float32)


def desenfocar(img, radio=4):
    w, h = img.size
    small = img.resize((w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radio / 4 * 2))
    return small.resize((w, h), Image.BILINEAR)


def aberracion(arr, k=5):
    arr[..., 0] = np.roll(arr[..., 0], k, 1)
    arr[..., 2] = np.roll(arr[..., 2], -k, 1)


def aplicar(arr, flags, tt, ts, rng, to_frame, fval):
    """Efectos en espacio de cuadro (arr float32 HxWx3)."""
    if "luz_parpadea" in flags:
        ph = (tt * 3.7) % 1.0
        if ph < 0.08 or (0.31 < ph < 0.35) or rng.random() < 0.03: arr *= 0.25
    r = fval(flags, "rayos:")
    if r:
        x, y = (float(v) for v in r.split(","))
        fx, fy = to_frame(x, y)
        rayos(arr, tt, fx, fy)
    if "polvo" in flags:
        _particulas(arr, tt, 70, 11, (30, 18), 26, 4, (210, 215, 230), 0.55)
    if "ceniza" in flags:
        _particulas(arr, tt, 110, 13, (40, 90), 30, 3, (170, 170, 175), 0.6)
    if "brasas" in flags:
        _particulas(arr, tt, 60, 17, (50, 140), 22, 3, (255, 140, 50), 1.1, sube=True)
    n = fval(flags, "niebla:")
    if n or "niebla" in flags:
        niebla(arr, tt, float(n) if n else 0.5)
    lv = fval(flags, "lluvia:")
    if lv or "lluvia" in flags:
        lluvia(arr, tt, fuerte=(lv == "fuerte"))
    if "aberracion" in flags:
        aberracion(arr)
