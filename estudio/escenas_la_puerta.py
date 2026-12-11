"""Escenas, animación y sonidos de "La puerta que no está en los planos" (módulo propio, ver README).

Personajes fijos:
  Lorena (mamá, narradora): pelo negro lacio recogido con pinza de carey, sudadera verde olivo arremangada,
                            curita en el índice.
  Andrés: lentes de armazón negro, barba corta, camiseta azul marino con polvo blanco en el hombro.
  Sofi (6): fleco recto, dos coletas, pijama morada con conejos, crayón rojo.
  Mateo (9): pelo corto parado, playera naranja con cohete.
Paleta: casa de noche, paredes blanco hueso bajo un foco pelón cálido; el cuarto secreto blanco frío azulado.
Rojo solo en fechas y cerrojo.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
import escenas as S

W2, H2 = S.W2, S.H2
CHUECA = S.F + "DejaVuSans-Bold.ttf"
CURSIVA = "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"

OLIVO = (78, 84, 50)
OLIVO_OSC = (52, 56, 34)
PIEL = (168, 132, 112)
PELO = (10, 9, 11)
CAREY = (150, 92, 38)
MARINO = (22, 28, 52)
CARTON = (150, 108, 58)
PARED = (206, 198, 182)        # blanco hueso (albedo)
PARED_FRIA = (178, 194, 222)   # cuarto secreto
ROJO_CR = (205, 38, 36)

# crayones
CR = dict(negro=(45, 42, 48), rojo=ROJO_CR, verde=(84, 118, 58), azul=(52, 74, 156), naranja=(226, 128, 40),
          morado=(122, 70, 164), cafe=(120, 78, 46), amarillo=(232, 190, 52), gris=(120, 120, 128), carey=(150, 92, 38))


# ---------------------------------------------------------------- utilidades
def _rgba():
    return Image.new("RGBA", (W2, H2), (0, 0, 0, 0))


def _luz(img, focos, amb=(0.07, 0.09, 0.17), tinte=(1.0, 0.86, 0.64)):
    """Ilumina el albedo con un solo foco (tinte cálido) y un ambiente azul oscuro de noche."""
    m = S.mapa_luz(0.0, focos)
    a = np.asarray(img.convert("RGB"), np.float32)
    k = np.array(amb, np.float32)[None, None] + m[..., None] * np.array(tinte, np.float32)[None, None]
    return Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8))


def _sil(dibujar, color=(6, 7, 12), rim=(150, 170, 220), luz=(1, -1), k=6, fuerza=1.0):
    """Capa RGBA de primer plano: silueta casi negra con borde de luz."""
    m = Image.new("L", (W2, H2), 0)
    dibujar(ImageDraw.Draw(m))
    img = Image.new("RGB", (W2, H2), color)
    u = np.asarray(m, np.float32) / 255
    img = S.borde(img, u, luz, rim, k, fuerza, 3)
    out = img.convert("RGBA"); out.putalpha(m)
    return out


def _add(img, lay, blur=0, glow=0, fuerza=1.0):
    l2 = lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay
    img = ImageChops.add(img, l2)
    if glow: img = S.glow(img, lay, glow, fuerza)
    return img


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def _textura(img, seed=3, k=0.10):
    """Grano de pintura/papel horneado en la imagen (no animado)."""
    n = np.asarray(S.noise_layer(W2, H2, 6, 1.2, seed), np.float32) / 255 - 0.5
    a = np.asarray(img, np.float32) * (1 + k * n[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- crayón
def _cr_linea(d, pts, col, w=9, rr=None, pasadas=3, alpha=225):
    rr = rr or random.Random(1)
    for _ in range(pasadas):
        q = [(x + rr.uniform(-w * 0.3, w * 0.3), y + rr.uniform(-w * 0.3, w * 0.3)) for x, y in pts]
        d.line(q, fill=tuple(col) + (int(alpha * rr.uniform(0.55, 0.95)),), width=max(2, int(w * rr.uniform(0.45, 0.8))), joint="curve")


def _elipse_pts(cx, cy, rx, ry, n=36, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(a0, a1, n)]


def _cr_relleno(d, poly, col, rr, alpha=150, paso=9):
    """Relleno de crayón: rayas diagonales dentro del polígono (bbox + máscara)."""
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    x0, x1, y0, y1 = int(min(xs)), int(max(xs)), int(min(ys)), int(max(ys))
    m = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 0)
    ImageDraw.Draw(m).polygon([(x - x0 + 2, y - y0 + 2) for x, y in poly], fill=255)
    lay = Image.new("RGBA", m.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for k in range(-m.size[1], m.size[0], paso):
        a = int(alpha * rr.uniform(0.6, 1.0))
        ld.line([(k, m.size[1]), (k + m.size[1] * 0.6, 0)], fill=tuple(col) + (a,), width=rr.randint(4, 7))
    al = ImageChops.multiply(lay.getchannel("A"), m)
    lay.putalpha(al)
    return lay, (x0 - 2, y0 - 2)


def _cerosa(lay, seed=5):
    """Textura cerosa: el papel 'se asoma' entre el crayón."""
    n = S.noise_layer(lay.width, lay.height, 3, 0.6, seed).point(lambda v: 110 + v * 0.57)
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), n))
    return lay


def _letras_chuecas(d, x, y, texto, size, col, rr, alpha=230):
    f = ImageFont.truetype(CHUECA, size)
    for ch in texto:
        g = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((size // 2, size // 3), ch, font=f, fill=tuple(col) + (alpha,))
        g = g.rotate(rr.uniform(-18, 18), resample=Image.BICUBIC)
        d._image.alpha_composite(g, (int(x - size // 2), int(y + rr.uniform(-8, 8) - size // 3)))
        x += f.getlength(ch) * rr.uniform(0.95, 1.25)


# figuras de la familia (palito con ropa de color). h = altura total
def _figura(d, cx, base, h, ropa, rr, quien, alpha=230):
    a = alpha
    cab = h * 0.16
    cy = base - h + cab
    torso0, torso1 = cy + cab, base - h * 0.36
    # cuerpo de color (triángulo/trapecio) + contorno
    poly = [(cx - h * 0.07, torso0), (cx + h * 0.07, torso0), (cx + h * 0.15, torso1), (cx - h * 0.15, torso1)]
    lay, pos = _cr_relleno(d, poly, ropa, rr, int(160 * a / 230))
    d._image.alpha_composite(lay, pos)
    _cr_linea(d, poly + [poly[0]], ropa, 7, rr, 2, a)
    _cr_linea(d, _elipse_pts(cx, cy, cab * 0.85, cab), CR["negro"], 7, rr, 2, a)
    # piernas
    _cr_linea(d, [(cx - h * 0.06, torso1), (cx - h * 0.08, base)], CR["negro"], 7, rr, 2, a)
    _cr_linea(d, [(cx + h * 0.06, torso1), (cx + h * 0.08, base)], CR["negro"], 7, rr, 2, a)
    # brazos (de la mano con los vecinos)
    ya = torso0 + h * 0.12
    _cr_linea(d, [(cx - h * 0.08, torso0 + 10), (cx - h * 0.26, ya)], CR["negro"], 7, rr, 2, a)
    _cr_linea(d, [(cx + h * 0.08, torso0 + 10), (cx + h * 0.26, ya)], CR["negro"], 7, rr, 2, a)
    # ojos y sonrisa
    for s in (-1, 1):
        d.ellipse([cx + s * cab * 0.35 - 4, cy - 6, cx + s * cab * 0.35 + 4, cy + 2], fill=CR["negro"] + (a,))
    _cr_linea(d, _elipse_pts(cx, cy + cab * 0.2, cab * 0.4, cab * 0.3, 12, 0.3, math.pi - 0.3), CR["negro"], 5, rr, 1, a)
    # rasgos fijos
    if quien == "papa":
        for s in (-1, 1):
            _cr_linea(d, _elipse_pts(cx + s * cab * 0.36, cy - 2, cab * 0.27, cab * 0.22), CR["negro"], 5, rr, 2, a)
        _cr_linea(d, _elipse_pts(cx, cy + cab * 0.35, cab * 0.6, cab * 0.55, 14, 0.2, math.pi - 0.2), CR["cafe"], 6, rr, 2, a)
        _cr_linea(d, [(cx - cab * 0.8, cy - cab * 0.6), (cx, cy - cab * 1.05), (cx + cab * 0.8, cy - cab * 0.6)], CR["negro"], 9, rr, 2, a)
    elif quien == "mama":
        _cr_linea(d, _elipse_pts(cx, cy - cab * 0.1, cab * 0.95, cab * 1.05, 20, math.pi * 0.95, math.pi * 2.05), CR["negro"], 11, rr, 3, a)
        _cr_linea(d, [(cx + cab * 0.5, cy - cab * 1.05), (cx + cab * 1.0, cy - cab * 1.25)], CR["carey"], 12, rr, 2, a)   # pinza
        d.ellipse([cx + h * 0.24 - 6, ya - 6, cx + h * 0.24 + 6, ya + 6], fill=(230, 200, 160, int(a * 0.8)))             # curita
    elif quien == "mateo":
        for k in range(-3, 4):
            _cr_linea(d, [(cx + k * cab * 0.22, cy - cab * 0.85), (cx + k * cab * 0.3, cy - cab * 1.35)], CR["negro"], 5, rr, 1, a)
        rx, ry = cx, (torso0 + torso1) / 2      # cohete en la playera
        _cr_linea(d, [(rx, ry - h * 0.06), (rx + h * 0.03, ry + h * 0.04), (rx - h * 0.03, ry + h * 0.04), (rx, ry - h * 0.06)], CR["rojo"], 4, rr, 1, a)
    elif quien == "sofi":
        _cr_linea(d, [(cx - cab * 0.8, cy - cab * 0.45), (cx + cab * 0.8, cy - cab * 0.45)], CR["negro"], 9, rr, 2, a)   # fleco
        for s in (-1, 1):
            _cr_linea(d, _elipse_pts(cx + s * cab * 1.25, cy - cab * 0.2, cab * 0.35, cab * 0.55), CR["negro"], 8, rr, 2, a)  # coletas


def _casa(d, cx, base, w, rr, a=230):
    """La misma casa de dos pisos, siempre igual en todos los dibujos."""
    h = w * 0.82
    x0, x1, y0 = cx - w / 2, cx + w / 2, base - h
    _cr_linea(d, [(x0, base), (x0, y0), (x1, y0), (x1, base)], CR["negro"], 8, rr, 3, a)
    _cr_linea(d, [(x0 - 30, y0 + 4), (cx, y0 - w * 0.42), (x1 + 30, y0 + 4)], CR["cafe"], 10, rr, 3, a)
    for (fx, fy) in ((x0 + w * 0.18, y0 + h * 0.15), (x1 - w * 0.36, y0 + h * 0.15)):
        _cr_linea(d, [(fx, fy), (fx + w * 0.18, fy), (fx + w * 0.18, fy + h * 0.2), (fx, fy + h * 0.2), (fx, fy)], CR["azul"], 6, rr, 2, a)
    _cr_linea(d, [(cx - w * 0.09, base), (cx - w * 0.09, base - h * 0.38), (cx + w * 0.09, base - h * 0.38), (cx + w * 0.09, base)], CR["cafe"], 7, rr, 2, a)


ALTURAS = {2028: (0.62, 0.48), 2031: (0.76, 0.63), 2035: (0.92, 0.83), 2037: (0.99, 0.92)}
MAMA_A = {2028: 0.85, 2031: 0.55, 2035: 0.26}
PAPEL = (880, 820)


def _papel(anio, mama=None, final=False, seed=0):
    """Hoja de dibujo (RGBA) con la familia frente a la casa. Iluminada en frío (cuarto secreto)."""
    rr = random.Random(anio + seed)
    pw, ph = PAPEL
    im = Image.new("RGBA", (pw, ph), (236, 232, 220, 255))
    n = np.asarray(S.noise_layer(pw, ph, 4, 1, anio), np.float32)[..., None] / 255
    a = np.asarray(im, np.float32); a[..., :3] *= 0.93 + 0.1 * n
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    dib = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(dib)
    _casa(d, pw * 0.5, 430, 330, rr)
    _cr_linea(d, [(20, 440), (pw - 20, 445)], CR["verde"], 12, rr, 3)
    for k in range(9):  # pasto
        x = 40 + k * 95 + rr.uniform(-20, 20)
        _cr_linea(d, [(x, 445), (x + 8, 420)], CR["verde"], 6, rr, 1)
    hm, hs = ALTURAS[anio]
    H = 330
    base = 760
    if not final:
        xs = (170, 340, 540, 710)
        gente = [("papa", CR["azul"], 1.0, 230), ("mama", CR["verde"], 0.95, int(230 * (mama if mama is not None else MAMA_A[anio]))),
                 ("mateo", CR["naranja"], hm, 230), ("sofi", CR["morado"], hs, 230)]
    else:
        xs = (150, 0, 520, 720)
        gente = [("papa", CR["azul"], 1.0, 230), None, ("mateo", CR["naranja"], hm, 230), ("sofi", CR["morado"], hs, 230)]
    for x, g in zip(xs, gente):
        if g is None: continue
        quien, col, k, al = g
        if al > 6: _figura(d, x, base, H * k, col, rr, quien, al)
    if final:
        f = ImageFont.truetype(CURSIVA, 46)
        for x, nm in zip((150, 520, 720), ("Papá", "Mateo", "Sofi")):
            d.text((x, base + 28), nm, font=f, fill=CR["negro"] + (225,), anchor="mt")
        # la puertita en la esquina, cerrada, con cerrojo rojo
        _cr_linea(d, [(745, 300), (745, 140), (835, 140), (835, 300), (745, 300)], CR["gris"], 6, rr, 3)
        _cr_linea(d, [(758, 210), (790, 210)], CR["rojo"], 9, rr, 3)
        d.ellipse([786, 203, 800, 217], fill=CR["rojo"] + (235,))
        d.text((pw - 40, 40), "2037", font=ImageFont.truetype(CURSIVA, 64), fill=CR["rojo"] + (235,), anchor="ra")
    else:
        _letras_chuecas(d, pw - 250, 34, str(anio), 66, CR["rojo"], rr)
        _letras_chuecas(d, 40, 34, "SOFI" if anio == 2028 else ("Sofi" if anio == 2031 else "Sofía"), 48 if anio < 2035 else 42, CR["morado"], rr)
        if anio == 2028:   # el cohete de Mateo en el cielo
            _cr_linea(d, [(560, 190), (610, 120), (640, 170), (560, 190)], CR["naranja"], 7, rr, 2)
            _cr_linea(d, [(560, 190), (530, 220)], CR["rojo"], 9, rr, 2)
    dib = _cerosa(dib, anio)
    im.alpha_composite(dib)
    # luz fría del cuarto
    a = np.asarray(im, np.float32); a[..., :3] *= np.array([0.80, 0.86, 0.98], np.float32)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def _mesa_fria(n_hojas=2, seed=4):
    """Fondo: la mesita del cuarto blanco vista desde arriba con hojas viejas debajo."""
    img = Image.new("RGB", (W2, H2), (88, 62, 42))
    d = ImageDraw.Draw(img)
    rr = random.Random(seed)
    for _ in range(80):   # vetas de madera
        y = rr.randint(0, H2)
        d.line([(0, y), (W2, y + rr.randint(-40, 40))], fill=(72, 50, 34), width=rr.randint(2, 6))
    for k in range(n_hojas):
        h = Image.new("RGBA", PAPEL, (220, 216, 204, 255))
        h = h.rotate(rr.uniform(-14, 14), resample=Image.BICUBIC, expand=True)
        img.paste(h, (int(150 + rr.uniform(-80, 80)), int(440 + rr.uniform(-60, 60))), h)
    img = _textura(img, seed, 0.12)
    return _luz(img, [(594, 700, 650, 800, 1.05)], amb=(0.10, 0.12, 0.20), tinte=(0.82, 0.90, 1.05))


def _mano_curita(dy=-190):
    """Mano de Lorena (sudadera olivo arremangada, curita en el índice) que sostiene la hoja: capa cercana."""
    m = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(m)
    d.polygon([(1188, 1560), (1100, 1600), (1000, 1760), (1010, 2112), (1188, 2112)], fill=255)           # antebrazo
    d.ellipse([930, 1400, 1120, 1600], fill=255)                                                           # palma
    d.rounded_rectangle([830, 1395, 1000, 1450], 26, fill=255)                                             # pulgar sobre la hoja
    d.rounded_rectangle([870, 1470, 980, 1515], 22, fill=255)                                              # índice
    img = Image.new("RGB", (W2, H2), PIEL)
    dd = ImageDraw.Draw(img)
    dd.polygon([(1188, 1700), (1060, 1720), (1010, 1900), (1010, 2112), (1188, 2112)], fill=OLIVO)        # manga arremangada
    dd.line([(1060, 1722), (1188, 1702)], fill=OLIVO_OSC, width=18)
    dd.rounded_rectangle([890, 1472, 925, 1513], 7, fill=(236, 212, 172))                                 # curita en el índice
    dd.line([(860, 1440), (935, 1440)], fill=(120, 92, 80), width=3)
    img = _luz(img, [(700, 900, 700, 800, 0.85)], amb=(0.12, 0.13, 0.2), tinte=(0.85, 0.92, 1.05))
    img = S.borde(img, np.asarray(m, np.float32) / 255, (-1, -1), (150, 175, 225), 6, 1.0, 3)
    out = img.convert("RGBA"); out.putalpha(m)
    o2 = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); o2.paste(out, (0, dy))
    if dy < 0:  # el antebrazo sigue hasta el borde de abajo
        o2.paste(out.crop((0, H2 - 2, W2, H2)).resize((W2, -dy)), (0, H2 + dy))
    return o2


# ---------------------------------------------------------------- 1. la pared con la puerta casi invisible
def pared_puerta(arg=""):
    img = Image.new("RGB", (W2, H2), PARED)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 330, 860, 430, 1830
    sombra, luzc = (168, 160, 146), (226, 220, 206)
    d.line([(x0, y0), (x1, y0)], fill=sombra, width=4); d.line([(x0, y0 + 4), (x1, y0 + 4)], fill=luzc, width=2)
    d.line([(x0, y0), (x0, y1)], fill=sombra, width=4); d.line([(x0 + 4, y0), (x0 + 4, y1)], fill=luzc, width=2)
    d.line([(x1, y0), (x1, y1)], fill=(150, 142, 128), width=4)
    for yb in (560, 1610):  # bisagras pintadas encima
        d.rectangle([x0 - 6, yb, x0 + 6, yb + 70], fill=(190, 182, 168))
    d.rectangle([0, 1830, W2, H2], fill=(118, 96, 72))   # piso de madera
    d.rectangle([0, 1810, W2, 1830], fill=(220, 214, 200))  # zoclo
    img = _textura(img, 7, 0.06)
    img = _luz(img, [(-60, 150, 900, 1100, 1.15)])
    # luz fría que se cuela por la rendija del lado derecho
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([x1 - 2, y0 + 10, x1 + 3, y1 - 10], fill=(120, 160, 235))
    lay = S.iluminar(lay, S.mapa_luz(0.25, [(x1, 900, 300, 500, 0.9)]))
    img = _add(img, lay, 1, 26, 0.9)
    # caja de mudanza y cinta en primer plano
    def caja(dd):
        dd.polygon([(0, 1560), (430, 1500), (470, 2112), (0, 2112)], fill=255)
    c1 = _sil(caja, color=(26, 19, 12), rim=(220, 170, 110), luz=(-1, -1), k=7)
    cd = ImageDraw.Draw(c1)
    cd.polygon([(190, 1532), (250, 1524), (262, 2112), (200, 2112)], fill=(70, 58, 40, 255))   # cinta canela
    return img, {"capas": [(c1, 0.85)], "rendija": (x1, y0, y1)}


def rendija_cerrojo(arg=""):
    """Por la rendija: el cerrojo echado desde adentro (luz fría al otro lado)."""
    img = Image.new("RGB", (W2, H2), PARED)
    d = ImageDraw.Draw(img)
    gx0, gx1 = 560, 628
    d.rectangle([gx0, 0, gx1, H2], fill=(150, 178, 226))           # el otro lado: cuarto frío
    d.rectangle([gx0 - 10, 0, gx0, H2], fill=(150, 142, 130))      # canto de la puerta
    img = _textura(img, 9, 0.07)
    img = _luz(img, [(-100, 300, 700, 1300, 1.0)])
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([gx0, 0, gx1, H2], fill=(70, 100, 170))
    lay = S.iluminar(lay, S.mapa_luz(0.1, [(594, 1300, 300, 700, 1.0)]))
    img = _add(img, lay, 6, 60, 1.0)
    # sombra interior del cerrojo (pasador de metal) con perilla roja
    b = Image.new("RGBA", (260, 110), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    bd.rounded_rectangle([0, 34, 250, 76], 18, fill=(84, 80, 86, 255), outline=(190, 200, 225, 255), width=3)
    bd.rectangle([40, 38, 210, 44], fill=(220, 230, 250, 255))
    bd.rounded_rectangle([150, 0, 192, 60], 12, fill=(176, 30, 30, 255), outline=(255, 120, 110, 255), width=3)
    return img, {"pasador": b, "y": 1330, "gx": (gx0, gx1)}


# ---------------------------------------------------------------- 2. día de la mudanza
def mudanza(arg=""):
    img = Image.new("RGB", (W2, H2), PARED)
    d = ImageDraw.Draw(img)
    fx0, fx1, fy0, fy1 = 474, 714, 620, 1010     # pared del fondo
    d.polygon([(0, 0), (fx0, fy0), (fx0, fy1), (0, H2)], fill=(196, 188, 172))
    d.polygon([(W2, 0), (fx1, fy0), (fx1, fy1), (W2, H2)], fill=(186, 178, 162))
    d.polygon([(0, 0), (W2, 0), (fx1, fy0), (fx0, fy0)], fill=(214, 208, 194))
    d.polygon([(0, H2), (fx0, fy1), (fx1, fy1), (W2, H2)], fill=(122, 98, 72))
    for k in range(1, 12):   # duelas
        t = k / 12
        d.line([(fx0 + (fx1 - fx0) * t, fy1), (W2 * t, H2)], fill=(104, 82, 60), width=3)
    d.rectangle([fx0, fy0, fx1, fy1], fill=PARED)
    # la puerta del fondo, del mismo blanco: apenas un contorno
    d.rectangle([530, 715, 658, 1010], outline=(186, 178, 164), width=3)
    # cajas a los lados
    def caja(x0, y0, x1, y1, ladox=1):
        dd = ImageDraw.Draw(img)
        dd.rectangle([x0, y0, x1, y1], fill=CARTON)
        dd.polygon([(x0, y0), (x1, y0), (x1 + 30 * ladox, y0 - 26), (x0 + 30 * ladox, y0 - 26)], fill=(176, 132, 76))
        cx = (x0 + x1) // 2
        dd.rectangle([cx - 12, y0 - 26, cx + 12, y1], fill=(120, 98, 64))
    caja(70, 1180, 330, 1420); caja(110, 1010, 300, 1180); caja(360, 1030, 450, 1120)
    caja(860, 1160, 1120, 1420, -1); caja(760, 1040, 880, 1140, -1)
    # foco pelón colgando
    d.line([(594, 0), (594, 470)], fill=(30, 26, 22), width=4)
    img = _textura(img, 11, 0.06)
    img = _luz(img, [(594, 500, 420, 520, 1.15), (594, 900, 800, 900, 0.35)])
    bulbo = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(bulbo).ellipse([572, 470, 616, 530], fill=(255, 230, 170))
    img = _add(img, bulbo, 2, 50, 1.1)
    # Lorena de espaldas (capa media): pelo negro con pinza de carey, sudadera olivo
    parts = []
    cx = 440
    b = S.capa(parts, OLIVO)
    b.polygon([(cx - 120, 900), (cx + 120, 900), (cx + 170, 1000), (cx + 165, 1520), (cx - 165, 1520), (cx - 170, 1000)], fill=255)
    b.polygon([(cx - 170, 1000), (cx - 215, 1240), (cx - 175, 1250), (cx - 140, 1080)], fill=255)   # brazos
    b.polygon([(cx + 170, 1000), (cx + 215, 1240), (cx + 175, 1250), (cx + 140, 1080)], fill=255)
    p = S.capa(parts, PIEL)
    p.rectangle([cx - 28, 840, cx + 28, 905], fill=255)
    p.polygon([(cx - 215, 1240), (cx - 175, 1250), (cx - 185, 1340), (cx - 222, 1330)], fill=255)  # antebrazos arremangados
    p.polygon([(cx + 215, 1240), (cx + 175, 1250), (cx + 185, 1340), (cx + 222, 1330)], fill=255)
    j = S.capa(parts, (60, 34, 30))
    j.rectangle([cx - 165, 1520, cx + 165, 1560], fill=255)
    j.polygon([(cx - 150, 1560), (cx - 10, 1560), (cx - 30, 2112), (cx - 160, 2112)], fill=255)
    j.polygon([(cx + 150, 1560), (cx + 10, 1560), (cx + 30, 2112), (cx + 160, 2112)], fill=255)
    h = S.capa(parts, PELO)
    h.ellipse([cx - 70, 700, cx + 70, 860], fill=255)
    h.ellipse([cx - 50, 650, cx + 40, 730], fill=255)       # recogido
    c = S.capa(parts, CAREY)
    c.rounded_rectangle([cx - 50, 668, cx + 44, 704], 14, fill=255)   # pinza de carey
    k = S.capa(parts, OLIVO_OSC)
    k.ellipse([cx - 110, 880, cx + 110, 960], fill=255)               # capucha
    lore = Image.new("RGB", (W2, H2), (0, 0, 0))
    lore, u = S.rellenar(lore, parts)
    dl = ImageDraw.Draw(lore)
    for (x, y) in ((cx - 30, 680), (cx + 10, 690), (cx + 26, 676)):
        dl.ellipse([x - 6, y - 5, x + 6, y + 5], fill=(80, 46, 18))  # motas del carey
    lore = _luz(lore, [(594, 500, 500, 600, 0.55)], amb=(0.16, 0.16, 0.2))
    lore = S.borde(lore, u, (1, -1), (255, 214, 160), 6, 1.0, 3)
    lore = lore.convert("RGBA"); lore.putalpha(Image.fromarray((u * 255).astype(np.uint8)))
    # cajas cercanas (primer plano)
    def cerca(dd):
        dd.polygon([(800, 1560), (1188, 1500), (1188, 2112), (760, 2112)], fill=255)
        dd.polygon([(0, 1720), (210, 1690), (240, 2112), (0, 2112)], fill=255)
    c1 = _sil(cerca, color=(30, 22, 14), rim=(230, 180, 120), luz=(-1, -1), k=7)
    ImageDraw.Draw(c1).polygon([(960, 1535), (1010, 1528), (1000, 2112), (940, 2112)], fill=(78, 64, 44, 255))
    return img, {"capas": [(lore, 0.35), (c1, 0.85)]}


# ---------------------------------------------------------------- 3. el dibujo en el camión
CAM_PUERTA = [(470, 760), (470, 600), (560, 600), (560, 760)]    # la puerta que dibuja Sofi (coords de la hoja en el lienzo)


def camion_dibujo(arg=""):
    img = Image.new("RGB", (W2, H2), (12, 12, 20))
    d = ImageDraw.Draw(img)
    # piernas de Sofi: pijama morada con conejos
    d.rounded_rectangle([90, 820, 1120, 1500], 200, fill=(104, 64, 132))
    rr = random.Random(3)
    for _ in range(24):
        x, y = rr.randint(120, 1080), rr.randint(1050, 1480)
        d.ellipse([x - 16, y - 12, x + 16, y + 14], fill=(206, 196, 220))
        d.ellipse([x - 12, y - 40, x - 4, y - 8], fill=(206, 196, 220)); d.ellipse([x + 4, y - 40, x + 12, y - 8], fill=(206, 196, 220))
    d.rectangle([0, 1500, W2, H2], fill=(30, 28, 34))   # asiento
    img = _textura(img, 13, 0.08)
    # hoja (se dibuja aquí; el trazo de la puerta se anima)
    hoja = Image.new("RGBA", (720, 560), (236, 230, 214, 255))
    hd = ImageDraw.Draw(hoja); rh = random.Random(8)
    # pasillo largo en perspectiva, a crayón negro (coordenadas de la hoja)
    _cr_linea(hd, [(20, 40), (250, 200), (250, 420), (20, 540)], CR["negro"], 8, rh)
    _cr_linea(hd, [(700, 40), (470, 200), (470, 420), (700, 540)], CR["negro"], 8, rh)
    _cr_linea(hd, [(250, 200), (470, 200)], CR["negro"], 6, rh); _cr_linea(hd, [(250, 420), (470, 420)], CR["negro"], 6, rh)
    _cr_linea(hd, [(360, 0), (360, 120)], CR["negro"], 4, rh)
    _cr_relleno_ = _cr_relleno(hd, [(345, 120), (375, 120), (370, 150), (350, 150)], CR["amarillo"], rh, 200, 5)
    hoja.alpha_composite(_cr_relleno_[0], _cr_relleno_[1])
    _letras_chuecas(hd, 40, 470, "CASA", 46, CR["morado"], rh)
    hoja = _cerosa(hoja.copy(), 8) if False else hoja
    hoja = hoja.rotate(-6, resample=Image.BICUBIC, expand=True)
    img.paste(hoja, (230, 430), hoja)
    oscuro = _luz(img, [(594, 760, 520, 420, 0.65)], amb=(0.10, 0.11, 0.22), tinte=(0.75, 0.82, 1.0))
    claro = _luz(img, [(300, 700, 700, 600, 1.15)], amb=(0.10, 0.11, 0.22), tinte=(1.0, 0.78, 0.5))   # farola que pasa
    # mano de Sofi con el crayón rojo (sprite que sigue el trazo)
    mano = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); md = ImageDraw.Draw(mano)
    md.polygon([(70, 60), (60, 22), (80, 14), (100, 60)], fill=(200, 40, 36, 255))            # crayón
    md.polygon([(70, 30), (64, 20), (76, 14)], fill=(240, 120, 110, 255))
    md.ellipse([60, 50, 190, 160], fill=(176, 140, 118, 255))                                  # mano
    md.polygon([(150, 120), (300, 200), (300, 300), (110, 160)], fill=(112, 68, 140, 255))   # manga morada
    for x, y in ((210, 200), (260, 240)):
        md.ellipse([x - 9, y - 7, x + 9, y + 7], fill=(206, 196, 220, 255))
    # marco de la ventana del camión (primer plano) y respaldo
    def marco(dd):
        dd.polygon([(0, 0), (150, 0), (120, 620), (0, 700)], fill=255)
        dd.rectangle([0, 0, W2, 120], fill=255)
    c1 = _sil(marco, rim=(255, 190, 120), luz=(1, 1), k=6)
    return oscuro, {"capas": [(c1, 0.8)], "claro": claro, "mano": mano, "hoja0": (230, 430)}


# ---------------------------------------------------------------- 4. el desarmador
def desarmador(arg=""):
    img = Image.new("RGB", (W2, H2), PARED)
    d = ImageDraw.Draw(img)
    gx = 700
    d.rectangle([gx, 0, gx + 8, H2], fill=(120, 112, 100))       # ranura de la puerta pintada
    d.rectangle([0, 1830, W2, H2], fill=(118, 96, 72))
    img = _textura(img, 15, 0.07)
    focos = lambda x: [(x, -120, 650, 1200, 1.2)]
    luzA, luzB = _luz(img, focos(380)), _luz(img, focos(820))
    # Andrés: perfil con lentes (arriba izquierda) y brazo con camiseta azul marino
    parts = []
    a = S.capa(parts, MARINO)
    a.polygon([(0, 600), (220, 560), (300, 780), (330, 1040), (250, 1180), (0, 1260)], fill=255)   # hombro y brazo
    a.polygon([(250, 1050), (330, 1000), (440, 1010), (430, 1090), (300, 1180)], fill=255)          # antebrazo hacia el puño
    p = S.capa(parts, PIEL)
    p.ellipse([60, 300, 270, 560], fill=255)                                             # cabeza de perfil
    p.polygon([(250, 400), (300, 440), (268, 470), (262, 520)], fill=255)                 # nariz
    b = S.capa(parts, (34, 24, 20))
    b.polygon([(120, 470), (262, 500), (250, 560), (150, 580), (100, 520)], fill=255)    # barba corta
    hh = S.capa(parts, (14, 12, 12))
    hh.chord([50, 270, 280, 470], 180, 360, fill=255)
    m = S.capa(parts, PIEL)
    m.rounded_rectangle([400, 930, 540, 1050], 40, fill=255)                             # puño en el mango

    img_p = Image.new("RGB", (W2, H2), 0)
    img_p, u = S.rellenar(img_p, parts)
    dp = ImageDraw.Draw(img_p)
    dp.rectangle([196, 410, 262, 444], outline=(10, 10, 10), width=7)                     # lentes armazón negro
    dp.line([(120, 420), (196, 425)], fill=(10, 10, 10), width=6)
    for k in range(4):
        dp.line([(410, 960 + k * 24), (530, 960 + k * 24)], fill=(120, 90, 74), width=3)       # dedos del puño
    for _ in range(40):                                                                   # polvo blanco en el hombro
        x, y = random.randint(40, 240), random.randint(580, 760)
        dp.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(200, 200, 205))
    capa_a = _luz(img_p, [(600, -100, 600, 1200, 1.0)], amb=(0.16, 0.17, 0.24))
    capa_a = S.borde(capa_a, u, (1, -1), (255, 210, 150), 7, 1.1, 3)
    capa_a = capa_a.convert("RGBA"); capa_a.putalpha(Image.fromarray((u * 255).astype(np.uint8)))
    # desarmador (sprite, gira un poco)
    dz = Image.new("RGBA", (420, 120), (0, 0, 0, 0)); zd = ImageDraw.Draw(dz)
    zd.rounded_rectangle([0, 30, 190, 90], 26, fill=(196, 160, 30, 255), outline=(255, 220, 120, 255), width=3)
    zd.rectangle([190, 52, 400, 68], fill=(170, 176, 186, 255)); zd.polygon([(400, 48), (420, 60), (400, 72)], fill=(200, 206, 214, 255))
    return luzA, {"capas": [(capa_a, 0.55)], "luzB": luzB, "dz": dz, "gx": gx}


# ---------------------------------------------------------------- 5. el cuarto limpio
def cuarto_blanco(arg=""):
    img = Image.new("RGB", (W2, H2), PARED_FRIA)
    d = ImageDraw.Draw(img)
    bx0, bx1, by0, by1 = 250, 938, 420, 1300
    d.polygon([(0, 0), (bx0, by0), (bx0, by1), (0, H2)], fill=(160, 176, 204))
    d.polygon([(W2, 0), (bx1, by0), (bx1, by1), (W2, H2)], fill=(152, 168, 198))
    d.polygon([(0, 0), (W2, 0), (bx1, by0), (bx0, by0)], fill=(190, 204, 230))
    d.polygon([(0, H2), (bx0, by1), (bx1, by1), (W2, H2)], fill=(140, 150, 170))
    # mesita de madera
    d.polygon([(400, 1000), (790, 1000), (840, 1060), (350, 1060)], fill=(110, 76, 50))
    d.rectangle([350, 1060, 840, 1090], fill=(80, 54, 36))
    for x in (370, 800):
        d.rectangle([x, 1090, x + 22, 1360], fill=(70, 46, 30))
    for x in (430, 740):
        d.rectangle([x, 1060, x + 16, 1250], fill=(60, 40, 26))
    # caja de zapatos con dibujos
    d.polygon([(470, 900), (720, 900), (740, 1010), (450, 1010)], fill=(200, 190, 175))
    d.polygon([(470, 900), (720, 900), (700, 870), (490, 870)], fill=(225, 218, 206))
    d.polygon([(500, 900), (560, 840), (600, 900)], fill=(240, 236, 226))
    d.line([(520, 880), (560, 860)], fill=ROJO_CR, width=4)
    d.polygon([(600, 900), (660, 830), (690, 900)], fill=(236, 230, 214))
    d.line([(630, 860), (660, 850)], fill=(84, 118, 58), width=4)
    d.polygon([(360, 1330), (830, 1330), (900, 1400), (300, 1400)], fill=(118, 128, 150))   # sombra de la mesita
    img = _textura(img, 17, 0.04)
    img = _luz(img, [(594, 380, 560, 700, 1.05)], amb=(0.10, 0.12, 0.22), tinte=(0.80, 0.90, 1.08))
    foco = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(foco).ellipse([566, 360, 622, 410], fill=(220, 235, 255))
    img = _add(img, foco, 2, 40, 1.0)
    # marco de la puerta en primer plano (vemos desde el pasillo)
    def marco(dd):
        dd.rectangle([0, 0, 150, H2], fill=255); dd.rectangle([1040, 0, W2, H2], fill=255); dd.rectangle([0, 0, W2, 250], fill=255)
    c1 = _sil(marco, color=(14, 13, 12), rim=(170, 195, 240), luz=None, k=6)
    return img, {"capas": [(c1, 0.85)]}


def cuarto_pov(arg=""):
    """Desde la mesita del cuarto blanco, mirando la puerta cerrada: luz del pasillo por abajo."""
    img = Image.new("RGB", (W2, H2), PARED_FRIA)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 360, 830, 380, 1150
    d.rectangle([0, y1, W2, H2], fill=(130, 140, 160))
    d.rectangle([x0 - 26, y0 - 26, x1 + 26, y1], fill=(196, 208, 232))
    d.rectangle([x0, y0, x1, y1], fill=(206, 216, 238))
    d.rectangle([x0 + 50, y0 + 60, x1 - 50, 720], outline=(176, 188, 214), width=5)
    d.rectangle([x0 + 50, 780, x1 - 50, y1 - 60], outline=(176, 188, 214), width=5)
    d.rounded_rectangle([x0 + 30, 760, x0 + 110, 790], 10, fill=(90, 90, 100))           # pasador por dentro
    d.ellipse([x0 + 92, 752, x0 + 124, 798], fill=(176, 30, 30))                          # perilla roja del cerrojo
    img = _textura(img, 19, 0.04)
    img = _luz(img, [(594, 300, 700, 600, 0.9)], amb=(0.07, 0.09, 0.18), tinte=(0.75, 0.86, 1.05))
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.polygon([(x0, y1 + 4), (x1, y1 + 4), (x1 + 110, y1 + 170), (x0 - 110, y1 + 170)], fill=(70, 52, 34))
    img = _add(img, lay.filter(ImageFilter.GaussianBlur(18)))
    # mesita y caja en primer plano (desenfocadas con dof)
    def mesa(dd):
        dd.polygon([(0, 1720), (1188, 1650), (1188, 2112), (0, 2112)], fill=255)
        dd.polygon([(700, 1680), (1060, 1660), (1080, 1560), (720, 1575)], fill=255)    # caja
    c1 = _sil(mesa, color=(22, 16, 12), rim=(150, 180, 230), luz=(0, -1), k=7)
    return img, {"capas": [(c1, 0.85)], "puerta": (x0, x1, y1)}


# ---------------------------------------------------------------- 6. la caja de dibujos
def caja_dibujos(arg=""):
    img = _mesa_fria(0, 21)
    d = ImageDraw.Draw(img)
    d.rectangle([170, 980, 1020, 1700], fill=(112, 104, 96))       # caja de zapatos abierta (vista de arriba)
    d.rectangle([200, 1010, 990, 1670], fill=(70, 64, 60))
    hojas = []
    rr = random.Random(5)
    for k in range(4):
        h0 = Image.new("RGBA", (620, 480), (234, 230, 218, 255))
        h = Image.new("RGBA", (620, 480), (0, 0, 0, 0)); hd = ImageDraw.Draw(h)
        if k % 2 == 0:   # cohetes de Mateo
            for j in range(2):
                bx = 120 + j * 260
                _cr_linea(hd, [(bx, 360), (bx + 50, 140), (bx + 100, 360), (bx, 360)], CR["naranja"], 9, rr)
                _cr_linea(hd, [(bx + 20, 360), (bx + 50, 440)], CR["rojo"], 12, rr)
                _cr_linea(hd, [(bx + 80, 360), (bx + 50, 440)], CR["amarillo"], 12, rr)
                _cr_linea(hd, _elipse_pts(bx + 50, 260, 18, 18), CR["azul"], 6, rr)
        else:            # letra chueca de Sofi
            _letras_chuecas(hd, 50, 60, "MI CASA", 70, CR["morado"], rr)
            _letras_chuecas(hd, 50, 200, "SOFI", 80, CR["rojo"], rr)
            _cr_linea(hd, _elipse_pts(470, 330, 70, 70), CR["amarillo"], 9, rr)
        h0.alpha_composite(_cerosa(h, k)); h = h0
        a = np.asarray(h, np.float32); a[..., :3] *= np.array([0.80, 0.86, 0.98], np.float32)
        hojas.append(Image.fromarray(a.astype(np.uint8), "RGBA"))
    capa_m = _mano_curita()
    return img, {"hojas": hojas, "capas": [(capa_m, 0.6)]}


# ---------------------------------------------------------------- 7. los dibujos con fechas
def dibujo_familia(arg=""):
    bg = _mesa_fria(2, 30)
    if arg == "crece":
        sprites = [_papel(y).rotate(-3, resample=Image.BICUBIC, expand=True) for y in (2028, 2031, 2035)]
        return bg, {"crece": sprites, "pos": (130, 440), "capas": [(_mano_curita(), 0.6)]}
    anio = int(arg or 2028)
    rot = {2028: -4, 2031: 3, 2035: -2}.get(anio, 0)
    sp = _papel(anio).rotate(rot, resample=Image.BICUBIC, expand=True)
    # debajo, las hojas de los años anteriores (ya apiladas)
    for y, r, dx in ((2028, -4, 0), (2031, 3, 0)):
        if y < anio:
            prev = _papel(y).rotate(r, resample=Image.BICUBIC, expand=True)
            bg.paste(prev, (130 + dx - (2031 - y) * 6, 440 + (y - 2028) * 4), prev)
    return bg, {"papel": sp, "pos": (130, 440), "capas": [(_mano_curita(), 0.6)]}


def mama_clara(arg=""):
    """Macro de la figura de la mamá en el dibujo de 2035: casi solo el contorno."""
    def hoja(alpha):
        im = Image.new("RGBA", (W2, H2), (236, 232, 220, 255))
        n = np.asarray(S.noise_layer(W2, H2, 5, 1, 4), np.float32)[..., None] / 255
        a = np.asarray(im, np.float32); a[..., :3] *= 0.92 + 0.12 * n
        im = Image.fromarray(a.astype(np.uint8), "RGBA")
        dib = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(dib)
        rr = random.Random(77)
        _figura(d, 594, 1250, 760, CR["verde"], rr, "mama", int(230 * alpha))
        rr2 = random.Random(78)
        _cr_linea(d, [(0, 830), (240, 830), (390, 830)], CR["negro"], 14, rr2, 3)       # mano de Papá (izquierda)
        _cr_linea(d, [(800, 830), (1000, 836), (1188, 840)], CR["negro"], 14, rr2, 3)   # mano de Mateo (derecha)
        _cr_linea(d, [(0, 600), (60, 560), (90, 600)], CR["azul"], 12, rr2, 2)
        dib = _cerosa(dib, 12)
        im.alpha_composite(dib)
        im = im.convert("RGB")
        return _luz(im, [(594, 700, 650, 800, 1.0)], amb=(0.12, 0.14, 0.24), tinte=(0.8, 0.88, 1.05))
    return hoja(0.55), {"tenue": hoja(0.10), "capas": [(_mano_curita(0), 0.55)]}


def dibujo_final(arg=""):
    bg = _mesa_fria(3, 40)
    sp = _papel(2037, final=True).rotate(1.5, resample=Image.BICUBIC, expand=True)
    bg.paste(sp, (130, 440), sp)
    # fantasma: la mamá en el hueco, apenas perceptible (se anima)
    g = Image.new("RGBA", sp.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    _figura(gd, 336, 760, 330 * 0.95, CR["verde"], random.Random(2035), "mama", 40)
    g = g.rotate(0, expand=False)
    return bg, {"capas": [(_mano_curita(), 0.6)], "fantasma": g, "pos": (130, 440)}


def dibujo_esquina(arg=""):
    """Macro de la esquina del último dibujo: la puertita cerrada y la frase en cursiva."""
    im = Image.new("RGBA", (W2, H2), (236, 232, 220, 255))
    n = np.asarray(S.noise_layer(W2, H2, 5, 1, 9), np.float32)[..., None] / 255
    a = np.asarray(im, np.float32); a[..., :3] *= 0.92 + 0.12 * n
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    dib = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(dib)
    rr = random.Random(37)
    _cr_linea(d, [(420, 980), (420, 480), (770, 480), (770, 980), (420, 980)], CR["gris"], 16, rr, 4)
    _cr_linea(d, [(460, 520), (730, 520), (730, 940), (460, 940), (460, 520)], CR["gris"], 8, rr, 2)
    _cr_linea(d, [(470, 730), (600, 730)], CR["rojo"], 22, rr, 4)        # cerrojo rojo
    f = ImageFont.truetype(CURSIVA, 62)
    frase = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); fd = ImageDraw.Draw(frase)
    fd.text((594, 1040), "Mamá sigue ahí adentro.", font=f, fill=CR["negro"] + (230,), anchor="mt")
    fd.text((594, 1120), "Ya no nos abre.", font=f, fill=CR["negro"] + (230,), anchor="mt")
    if arg == "frase": dib.alpha_composite(frase)
    dib = _cerosa(dib, 3)
    im.alpha_composite(dib)
    img = _luz(im.convert("RGB"), [(594, 700, 600, 700, 1.0)], amb=(0.12, 0.14, 0.24), tinte=(0.8, 0.88, 1.05))
    def borde_hoja(dd):
        dd.polygon([(0, 1900), (1188, 1840), (1188, 2112), (0, 2112)], fill=255)
    c1 = _sil(borde_hoja, color=(20, 16, 14), rim=(150, 180, 230), luz=(0, -1))
    return img, {"capas": [(_mano_curita(0), 0.6), (c1, 0.9)], "perilla": (585, 730)}


# ---------------------------------------------------------------- 8. el ropero
def ropero(arg=""):
    img = Image.new("RGB", (W2, H2), PARED)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1180, W2, H2], fill=(110, 88, 66))
    for k in range(10):
        d.line([(0, 1200 + k * 90), (W2, 1200 + k * 90)], fill=(96, 76, 56), width=3)
    d.rectangle([0, 1160, W2, 1180], fill=(214, 208, 194))
    img = _textura(img, 23, 0.06)
    img = _luz(img, [(1250, 200, 700, 900, 0.55)], amb=(0.05, 0.07, 0.15))
    # ropero viejo (sprite, se arrastra)
    rp = Image.new("RGBA", (520, 860), (0, 0, 0, 0)); rd = ImageDraw.Draw(rp)
    rd.rectangle([0, 0, 519, 800], fill=(52, 34, 22, 255))
    rd.rectangle([20, 20, 255, 780], outline=(32, 20, 12, 255), width=8); rd.rectangle([265, 20, 499, 780], outline=(32, 20, 12, 255), width=8)
    rd.ellipse([230, 380, 250, 400], fill=(150, 120, 70, 255)); rd.ellipse([270, 380, 290, 400], fill=(150, 120, 70, 255))
    for x in (10, 480):
        rd.rectangle([x, 800, x + 30, 860], fill=(40, 26, 16, 255))
    rpa = np.asarray(rp, np.float32); rpa[..., :3] *= np.linspace(0.45, 1.0, 520)[None, :, None] * 0.9
    rp = Image.fromarray(rpa.astype(np.uint8), "RGBA")
    rp_rim = Image.new("RGBA", rp.size, (0, 0, 0, 0))
    ImageDraw.Draw(rp_rim).line([(518, 0), (518, 800)], fill=(255, 210, 150, 255), width=4)
    rp.alpha_composite(rp_rim)
    # pared en primer plano (esquina del pasillo)
    def esquina(dd):
        dd.polygon([(0, 0), (170, 0), (230, H2), (0, H2)], fill=255)
    c1 = _sil(esquina, color=(10, 10, 14), rim=(255, 200, 140), luz=(1, 0), k=6)
    return img, {"ropero": rp, "pos": (334, 320), "linea": (300, 900, 1178), "capas": [(c1, 0.85)]}


def cerrojo(arg=""):
    """El cerrojo por dentro, en el cuarto frío: una mano con curita y manga olivo lo corre."""
    img = Image.new("RGB", (W2, H2), (206, 216, 238))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 600, H2], fill=(200, 210, 232))                  # la puerta (por dentro)
    d.rectangle([600, 0, 640, H2], fill=(150, 160, 186))                 # canto
    d.rectangle([640, 0, W2, H2], fill=(186, 198, 224))                  # marco/pared
    d.rounded_rectangle([700, 890, 820, 1030], 10, fill=(110, 110, 120))  # cerradero en el marco
    d.rounded_rectangle([720, 930, 800, 990], 8, fill=(30, 30, 36))
    d.rounded_rectangle([200, 900, 560, 1020], 14, fill=(120, 120, 130)) # placa del pasador
    img = _textura(img, 25, 0.05)
    img = _luz(img, [(700, 400, 600, 700, 1.0)], amb=(0.07, 0.09, 0.18), tinte=(0.8, 0.9, 1.08))
    pas = Image.new("RGBA", (520, 120), (0, 0, 0, 0)); pd = ImageDraw.Draw(pas)
    pd.rounded_rectangle([0, 34, 500, 86], 22, fill=(150, 150, 162, 255), outline=(230, 236, 250, 255), width=3)
    pd.rounded_rectangle([170, 0, 220, 70], 14, fill=(176, 30, 30, 255), outline=(255, 130, 120, 255), width=3)
    # mano (curita en el índice) y manga olivo
    mano = Image.new("RGBA", (520, 520), (0, 0, 0, 0)); md = ImageDraw.Draw(mano)
    md.polygon([(0, 520), (0, 300), (160, 230), (220, 330), (140, 520)], fill=OLIVO + (255,))
    md.ellipse([120, 120, 300, 300], fill=PIEL + (255,))
    md.rounded_rectangle([220, 120, 360, 170], 22, fill=PIEL + (255,))          # índice
    md.rounded_rectangle([280, 122, 320, 168], 8, fill=(222, 196, 158, 255))   # curita
    md.rounded_rectangle([200, 180, 330, 222], 20, fill=PIEL + (255,))
    md.line([(230, 196), (320, 196)], fill=(120, 92, 80, 255), width=3)
    ma = np.asarray(mano, np.float32); ma[..., :3] *= np.array([0.72, 0.78, 0.92])
    mano = Image.fromarray(ma.astype(np.uint8), "RGBA")
    return img, {"pas": pas, "mano": mano}


# ---------------------------------------------------------------- animación por cuadro
def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    n = nombre.split(":")[0]
    if not extra: return base
    if n == "pared_puerta":
        x1, y0, y1 = extra["rendija"]
        k = 0.5 + 0.5 * math.sin(tt * 1.3) ** 2
        im = base.copy()
        reg = im.crop((x1 - 60, y0, x1 + 60, y1))
        a = np.asarray(reg, np.float32); a += k * 40 * np.exp(-((np.arange(120) - 60) / 12.0) ** 2)[None, :, None] * np.array([0.5, 0.7, 1.0])
        im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x1 - 60, y0))
        return im
    if n == "rendija_cerrojo":
        im = base.copy()
        e = _ease((ts - 0.35) / 0.35)                 # el pasador se corre (se cierra) mientras lo dice
        x = int(extra["gx"][0] - 190 + 60 * e)
        im.paste(extra["pasador"], (x, extra["y"] - 50), extra["pasador"])
        if 0 < ts - 0.7 < 0.25:  # destello en el metal al cerrar
            ImageDraw.Draw(im).ellipse([x + 120, extra["y"] - 20, x + 140, extra["y"]], fill=(255, 255, 255))
        return im
    if n == "camion_dibujo":
        k = max(0.0, math.sin(2 * math.pi * tt / 1.7)) ** 6     # una farola cada 1.7 s
        im = Image.blend(base, extra["claro"], 0.65 * k) if k > 0.02 else base.copy()
        d = ImageDraw.Draw(im)
        # Sofi traza la puerta al fondo del pasillo (rojo)
        ox, oy = extra["hoja0"][0] + 27, extra["hoja0"][1] + 36
        pts = [(ox + x, oy + y) for x, y in ((322, 420), (322, 280), (398, 280), (398, 420))]
        q = min(1.0, p * 1.25)
        seg = len(pts) - 1
        L = q * seg
        dib = [pts[0]]
        for i in range(seg):
            f = min(1.0, max(0.0, L - i))
            if f <= 0: break
            dib.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
        if len(dib) > 1: d.line(dib, fill=(190, 40, 36), width=7, joint="curve")
        tx, ty = dib[-1]
        im.paste(extra["mano"], (int(tx - 66 + 3 * math.sin(tt * 40)), int(ty - 18)), extra["mano"])
        return im
    if n == "desarmador":
        w = 0.5 + 0.5 * math.sin(tt * 2.2)              # el foco pelón se balancea
        im = Image.blend(base, extra["luzB"], w)
        ang = 4 * math.sin(tt * 9) * (1 - _ease((p - 0.75) / 0.1))
        dz = extra["dz"].rotate(ang, resample=Image.BILINEAR, expand=True)
        gx = extra["gx"]
        im.paste(dz, (gx - 380, 930), dz)
        d = ImageDraw.Draw(im)
        rr = random.Random(int(tt * 6))
        for i in range(14):                                # polvo de pintura que cae de la ranura
            y = 930 + ((tt * 260 + i * 97) % 700)
            xp = gx + rr.uniform(-24, 24)
            d.ellipse([xp - 4, y, xp + 3, y + 6], fill=(236, 232, 222))
        if p > 0.78:                                       # se abre: la rendija se ensancha con luz fría
            e = _ease((p - 0.78) / 0.12)
            d.rectangle([gx, 0, gx + 8 + int(26 * e), H2], fill=(150, 180, 235))
        return im
    if n == "cuarto_pov":
        x0, x1, y1 = extra["puerta"]
        im = base.copy(); d = ImageDraw.Draw(im)
        d.rectangle([x0, y1 - 6, x1, y1 + 4], fill=(255, 214, 150))   # luz del pasillo bajo la puerta
        sx = 0.5 * (x0 + x1) + 12 * math.sin(tt * 0.9)
        for dx in (-70, 40):                                            # sombra de unos pies chiquitos
            d.rectangle([sx + dx - 20, y1 - 6, sx + dx + 30, y1 + 4], fill=(20, 16, 18))
        for dx in (-70, 40):
            d.polygon([(sx + dx - 20, y1 + 4), (sx + dx + 30, y1 + 4), (sx + dx * 1.3 + 50, y1 + 150), (sx + dx * 1.3 - 34, y1 + 150)], fill=(26, 26, 36))
        return im
    if n == "caja_dibujos":
        im = base.copy()
        for k, h in enumerate(extra["hojas"]):
            e = 1.0 if arg_de(nombre) == "abierta" else _ease((ts - 0.15 - 0.35 * k) / 0.5)
            ang = (-18 + 12 * k) * e + 4
            hr = h.rotate(ang, resample=Image.BILINEAR, expand=True)
            x = int(290 + 60 * k * e - hr.width / 2 + 310); y = int(1040 - 340 * e - 90 * k * e - hr.height / 2 + 240)
            im.paste(hr, (x, y), hr)
        return im
    if n == "dibujo_familia":
        im = base.copy()
        px, py = extra["pos"]
        if "crece" in extra:
            sp = extra["crece"]
            u = min(1.999, p * 2.2)
            i = int(u); f = _ease((u - i) / 0.5) if (u - i) > 0.5 else 0.0
            f = _ease(((u - i) - 0.55) / 0.45)
            a = sp[i] if f <= 0 else Image.blend(sp[i], sp[i + 1], f)
            im.paste(a, (px, py), a)
            return im
        e = _ease(ts / 0.32)                       # la hoja entra deslizándose y se apila
        sp = extra["papel"]
        im.paste(sp, (int(px + 700 * (1 - e)), int(py - 60 * (1 - e))), sp)
        return im
    if n == "mama_clara":
        f = 0.6 + 0.4 * _ease(p) if arg_de(nombre) == "2" else 0.6 * _ease(p * 1.15)
        return Image.blend(base, extra["tenue"], f)
    if n == "dibujo_final":
        g = extra["fantasma"]
        k = 0.5 + 0.5 * math.sin(tt * 1.6)
        if k < 0.6: return base
        im = base.copy()
        ga = g.copy(); ga.putalpha(g.getchannel("A").point(lambda v: int(v * (k - 0.6) / 0.4)))
        im.paste(ga, extra["pos"], ga)
        return im
    if n == "dibujo_esquina":
        x, y = extra["perilla"]
        im = base.copy()
        k = 0.5 + 0.5 * math.sin(tt * 3.1)
        reg = im.crop((x - 160, y - 60, x + 160, y + 60))
        a = np.asarray(reg, np.float32)
        yy, xx = np.mgrid[-60:60, -160:160]
        g = np.exp(-(xx / 110.0) ** 2 - (yy / 40.0) ** 2)[..., None] * np.array([80, 6, 6]) * k
        im.paste(Image.fromarray(np.clip(a + g, 0, 255).astype(np.uint8)), (x - 160, y - 60))
        return im
    if n == "ropero":
        im = base.copy(); d = ImageDraw.Draw(im)
        lx0, lx1, ly = extra["linea"]
        fl = 1.0
        if "late" in flags: fl = 0.55 + 0.45 * abs(math.sin(tt * 5.3) * math.sin(tt * 2.1))
        c = tuple(int(v * fl) for v in (180, 210, 255))
        d.rectangle([lx0, ly - 5, lx1, ly + 2], fill=c)                 # luz fría que sale por debajo
        d.polygon([(lx0, ly + 2), (lx1, ly + 2), (lx1 + 120, ly + 140), (lx0 - 120, ly + 140)], fill=tuple(int(v * 0.25 * fl) + 30 for v in (120, 140, 180)))
        rx, ry = extra["pos"]
        if arg_de(nombre) == "arrastre":
            rx = int(rx - 520 * (1 - _ease(p / 0.7)))
        im.paste(extra["ropero"], (rx, ry), extra["ropero"])
        return im
    if n == "cerrojo":
        im = base.copy()
        e = _ease((ts - 0.2) / 0.45)
        x = int(220 + 260 * e)
        im.paste(extra["pas"], (x - 170, 900), extra["pas"])
        im.paste(extra["mano"], (x - 120 - 140, 780), extra["mano"])
        return im
    return base


def arg_de(nombre):
    return nombre.partition(":")[2]


ESCENAS = {"pared_puerta": pared_puerta, "rendija_cerrojo": rendija_cerrojo, "mudanza": mudanza, "camion_dibujo": camion_dibujo,
           "desarmador": desarmador, "cuarto_blanco": cuarto_blanco, "cuarto_pov": cuarto_pov, "caja_dibujos": caja_dibujos,
           "dibujo_familia": dibujo_familia, "mama_clara": mama_clara, "dibujo_final": dibujo_final, "dibujo_esquina": dibujo_esquina,
           "ropero": ropero, "cerrojo": cerrojo}

FOCO = {"pared_puerta": (860, 900), "rendija_cerrojo": (594, 1300), "mudanza": (594, 860), "camion_dibujo": (560, 700),
        "desarmador": (640, 900), "cuarto_blanco": (594, 920), "cuarto_pov": (594, 1100), "caja_dibujos": (594, 900),
        "dibujo_familia": (560, 900), "mama_clara": (594, 760), "dibujo_final": (466, 1040), "dibujo_esquina": (594, 760),
        "ropero": (594, 900), "cerrojo": (600, 960)}


# ---------------------------------------------------------------- sonidos
def _env(SR, secs): return np.arange(int(secs * SR)) / SR


def _lp(x, SR, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f > fc] = 0; return np.fft.irfft(X, len(x))


def _hp(x, SR, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f < fc] = 0; return np.fft.irfft(X, len(x))


def _eco(x, SR, retardo=0.11, fb=0.45, n=6):
    y = np.concatenate([x, np.zeros(int(retardo * SR * n))])
    for k in range(1, n):
        i = int(retardo * SR * k); y[i:i + len(x)] += x * fb ** k
    return y


def s_clic(SR, rng, dur):
    t = _env(SR, 0.25)
    return 0.9 * (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 90) + _hp(rng.normal(0, 1, len(t)), SR, 1500) * np.exp(-t * 120) * 0.6)


def s_cerrojo(SR, rng, dur):
    """Pasador metálico que se corre (raspado) y cae en seco, con eco de pasillo vacío."""
    t = _env(SR, 0.45)
    ras = _hp(rng.normal(0, 1, len(t)), SR, 2500) * (0.2 + 0.8 * np.sin(np.pi * t / 0.45)) * 0.35
    ras *= 0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 38 * t))
    golpe = s_clic(SR, rng, dur) * 1.3
    t2 = _env(SR, 0.3); golpe2 = np.sin(2 * np.pi * (180 - 60 * t2) * t2) * np.exp(-t2 * 25) * 0.8
    y = np.concatenate([ras, np.zeros(int(0.3 * SR))])
    i = len(ras) - int(0.02 * SR); y[i:i + len(golpe)] += golpe[:len(y) - i]; y[i:i + len(golpe2)] += golpe2[:len(y) - i]
    return _eco(y, SR, 0.13, 0.4, 6) * 0.9


def s_cinta(SR, rng, dur):
    t = _env(SR, 0.9)
    am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 31 * t + 3 * np.sin(2 * np.pi * 2 * t)))
    return _hp(rng.normal(0, 1, len(t)), SR, 1800) * am * np.sin(np.pi * t / 0.9) * 0.35


def s_pasos_casa(SR, rng, dur):
    y = np.zeros(int(dur * SR)); b = 0.15
    while b < dur - 0.4:
        t = _env(SR, 0.35); p = np.sin(2 * np.pi * (110 - 40 * t) * t) * np.exp(-t * 20) + _lp(rng.normal(0, 1, len(t)), SR, 1800) * np.exp(-t * 45) * 1.5
        p = _eco(p, SR, 0.09, 0.35, 4)
        i = int(b * SR); L = min(len(p), len(y) - i); y[i:i + L] += 0.45 * p[:L]; b += 0.62
    return y


def s_motor_camion(SR, rng, dur):
    t = _env(SR, dur)
    f = 38 + 2 * np.sin(2 * np.pi * 0.3 * t)
    m = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    m = m * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t)) + _lp(rng.normal(0, 1, len(t)), SR, 300) * 1.2
    fade = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.3))
    return 0.35 * m * np.clip(fade, 0, 1)


def s_crayon(SR, rng, dur):
    t = _env(SR, dur)
    am = (np.sin(2 * np.pi * 2.6 * t) > -0.2) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    return _hp(rng.normal(0, 1, len(t)), SR, 2200) * am * 0.22 * np.clip(np.minimum(t / 0.2, (dur - t) / 0.2), 0, 1)


def s_raspa(SR, rng, dur):
    """Metal raspando en la ranura + clic seco al final."""
    t = _env(SR, max(0.5, dur - 0.6))
    f = 900 + 300 * np.sin(2 * np.pi * 3 * t)
    r = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(2 * np.pi * 11 * t) > 0) * 0.15 + _hp(rng.normal(0, 1, len(t)), SR, 2000) * 0.25
    r *= np.clip(np.minimum(t / 0.1, 1), 0, 1)
    c = s_clic(SR, rng, dur) * 1.4
    return np.concatenate([r, c])


def s_zumbido(SR, rng, dur):
    t = _env(SR, dur)
    z = np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t) + 0.2 * np.sin(2 * np.pi * 180 * t)
    return 0.12 * z * np.clip(np.minimum(t / 0.5, (dur - t) / 0.4), 0, 1)


def s_golpe(SR, rng, dur):
    t = _env(SR, 1.2)
    return 0.9 * np.sin(2 * np.pi * (62 * np.exp(-t * 1.2)) * t) * np.exp(-t * 3.5) + _lp(rng.normal(0, 1, len(t)), SR, 250) * np.exp(-t * 6) * 1.2


def s_arrastre(SR, rng, dur):
    t = _env(SR, min(dur, 2.0))
    am = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 9 * t + rng.normal(0, 0.3)))
    y = _lp(rng.normal(0, 1, len(t)), SR, 700) * am * 1.6 + np.sin(2 * np.pi * (70 + 15 * np.sin(2 * np.pi * 4 * t)) * t) * 0.3
    return 0.45 * y * np.clip(np.minimum(t / 0.15, (len(t) / SR - t) / 0.2), 0, 1)


def s_nudillos(SR, rng, dur):
    y = np.zeros(int(1.6 * SR))
    for b in (0.0, 0.32, 0.64):
        t = _env(SR, 0.25)
        k = np.sin(2 * np.pi * (240 - 80 * t) * t) * np.exp(-t * 40) + _lp(rng.normal(0, 1, len(t)), SR, 2000) * np.exp(-t * 70)
        i = int(b * SR); y[i:i + len(t)] += 0.6 * k
    return _eco(y, SR, 0.1, 0.3, 4)


def s_tono(SR, rng, dur):
    """Tono agudo sostenido (revelación), sube un poco y se corta."""
    t = _env(SR, min(dur, 3.5))
    f = 2600 + 80 * t
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.05 * np.clip(np.minimum(t / 0.6, (len(t) / SR - t) / 0.1), 0, 1)
    return y


SONIDOS = {"clic": s_clic, "cerrojo": s_cerrojo, "cinta": s_cinta, "pasos_casa": s_pasos_casa, "motor_camion": s_motor_camion,
           "crayon": s_crayon, "raspa": s_raspa, "zumbido": s_zumbido, "golpe": s_golpe, "arrastre": s_arrastre,
           "nudillos": s_nudillos, "tono": s_tono}
