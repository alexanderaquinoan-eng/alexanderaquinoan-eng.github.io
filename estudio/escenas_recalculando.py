"""Escenas, animación y sonidos de "Recalculando" (módulo propio, ver README).

Personajes fijos:
  Daniela (narradora, chofer): cola de caballo alta, chamarra de mezclilla con cuello de borrega, aretes de aro plateados,
                               uñas cortas rojas (se ven en el volante).
  El pasajero: gorra gris oscuro, chamarra negra cerrada hasta el cuello, cara a medias en sombra; solo boca y manos.
               Reloj de correa café.
  Oficial Marisol: uniforme azul marino, chaleco reflejante, trenza en la nuca, linterna.
  Rocío (la voz del GPS): no se ve; en la foto final, mujer de 30 con la misma chamarra de chofer y gafete.
Paleta: negro azulado de carretera, verde-azul del celular, rojo de luces traseras; al final rojo/azul del retén.
Pantallas genéricas: sin logos ni marcas reales.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
import escenas as S

W2, H2 = S.W2, S.H2
FB = S.F + "DejaVuSans-Bold.ttf"
FR = S.F + "DejaVuSans.ttf"
def _f(n, b=True): return ImageFont.truetype(FB if b else FR, n)

PIEL = (170, 132, 112)
UNAS = (200, 30, 40)
MEZCLILLA = (52, 74, 112)
BORREGA = (196, 184, 160)
GORRA = (58, 60, 66)
NEGRO = (8, 8, 11)
MARINO = (20, 26, 48)
CHALECO = (170, 190, 60)
PANT = (14, 22, 30)      # fondo de la pantalla del GPS (modo noche)
RUTA = (60, 150, 255)
VP = (600, 610)          # punto de fuga de la carretera
DASH_Y = 1090            # borde del tablero


# ---------------------------------------------------------------- utilidades
def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def _luz(img, focos, amb=(0.08, 0.10, 0.18), tinte=(1.0, 0.95, 0.85)):
    a = np.asarray(img.convert("RGB"), np.float32)
    if a.shape[:2] == (H2, W2):
        m = S.mapa_luz(0.0, focos)
    else:
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
        m = np.zeros(a.shape[:2], np.float32)
        for cx, cy, rx, ry, k in focos: m += k * np.exp(-((xx - cx) / rx) ** 2 - ((yy - cy) / ry) ** 2)
    k = np.array(amb, np.float32)[None, None] + m[..., None] * np.array(tinte, np.float32)[None, None]
    return Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8))


def _sil(dibujar, color=(5, 6, 9), rim=(120, 150, 210), luz=(1, -1), k=6, fuerza=1.0):
    m = Image.new("L", (W2, H2), 0)
    dibujar(ImageDraw.Draw(m))
    img = Image.new("RGB", (W2, H2), color)
    img = S.borde(img, np.asarray(m, np.float32) / 255, luz, rim, k, fuerza, 3)
    out = img.convert("RGBA"); out.putalpha(m)
    return out


def _add(img, lay, blur=0, glow=0, fuerza=1.0):
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay)
    return S.glow(img, lay, glow, fuerza) if glow else img


def _carretera(curva=0.0, baranda_rota=True, oscuro=False):
    """Vista por el parabrisas: carretera de montaña de noche, barranco a la izquierda, faros encendidos."""
    img = S.vgrad(W2, H2, (6, 9, 20), (2, 3, 6))
    d = ImageDraw.Draw(img)
    vx, vy = VP[0] + curva, VP[1]
    # cerros al fondo
    rr = random.Random(4)
    pts = [(0, vy - 40)] + [(x, vy - 60 - 70 * abs(math.sin(x / 210.0 + 1)) - rr.uniform(0, 30)) for x in range(0, W2 + 60, 60)] + [(W2, vy)]
    d.polygon(pts + [(W2, vy + 10), (0, vy + 10)], fill=(10, 13, 24))
    # ladera derecha (monte) y barranco izquierdo (negro)
    d.polygon([(vx + 40, vy), (W2, vy - 200), (W2, DASH_Y), (vx + 600, DASH_Y)], fill=(8, 10, 12))
    d.polygon([(0, vy + 20), (vx - 40, vy), (vx - 480, DASH_Y), (0, DASH_Y)], fill=(1, 1, 3))
    # carretera
    d.polygon([(vx - 14, vy), (vx + 14, vy), (vx + 620, DASH_Y), (vx - 520, DASH_Y)], fill=(44, 44, 50))
    d.line([(vx - 12, vy), (vx - 500, DASH_Y)], fill=(170, 170, 160), width=6)   # orilla izquierda
    d.line([(vx + 12, vy), (vx + 600, DASH_Y)], fill=(150, 150, 140), width=6)
    # guardarraíl de la izquierda (roto a media distancia)
    for k in range(14):
        u = (k + 1) / 14
        y = vy + (DASH_Y - vy) * u ** 1.8; x = vx - 20 - (480) * u ** 1.8 - 20 * u
        h = 6 + 60 * u ** 1.8
        roto = baranda_rota and 6 <= k <= 8
        if not roto:
            d.rectangle([x - 2 - 4 * u, y - h, x + 2 + 4 * u, y], fill=(120, 120, 118))
    for a, b in ((0, 6), (9, 14)) if baranda_rota else ((0, 14),):
        u0, u1 = (a + 1) / 14, b / 14
        y0 = vy + (DASH_Y - vy) * u0 ** 1.8; y1 = vy + (DASH_Y - vy) * u1 ** 1.8
        x0 = vx - 20 - 480 * u0 ** 1.8 - 20 * u0; x1 = vx - 20 - 480 * u1 ** 1.8 - 20 * u1
        h0, h1 = 6 + 60 * u0 ** 1.8, 6 + 60 * u1 ** 1.8
        d.polygon([(x0, y0 - h0), (x1, y1 - h1), (x1, y1 - h1 * 0.55), (x0, y0 - h0 * 0.55)], fill=(160, 160, 155))
    if baranda_rota:   # tramo roto doblado hacia el vacío
        u = 7.5 / 14; y = vy + (DASH_Y - vy) * u ** 1.8; x = vx - 20 - 480 * u ** 1.8
        d.line([(x + 30, y - 20), (x - 60, y + 30), (x - 120, y + 90)], fill=(150, 150, 145), width=7)
    k = 0.45 if oscuro else 1.0
    img = _luz(img, [(vx, 980, 420, 260, 1.5 * k), (vx, 760, 220, 160, 0.8 * k)], amb=(0.5, 0.55, 0.75), tinte=(1.0, 0.95, 0.8))
    return img


def _tablero_capas(manos=True):
    """Volante, manos de Daniela (uñas rojas, mezclilla) y tablero: capas cercanas."""
    def dash(d):
        d.polygon([(0, DASH_Y + 20), (300, DASH_Y - 10), (900, DASH_Y - 10), (W2, DASH_Y + 30), (W2, H2), (0, H2)], fill=255)
        d.polygon([(0, 200), (90, 200), (40, DASH_Y + 40), (0, DASH_Y + 60)], fill=255)          # poste A izquierdo
        d.polygon([(W2, 200), (W2 - 70, 200), (W2 - 20, DASH_Y + 40), (W2, DASH_Y + 60)], fill=255)
        d.rectangle([0, 0, W2, 215], fill=255)                                                   # techo
    c_dash = _sil(dash, color=(6, 7, 10), rim=(70, 120, 150), luz=(0, -1), k=5, fuerza=0.9)
    m = Image.new("L", (W2, H2), 0); d = ImageDraw.Draw(m)
    cx, cy, R = 360, 1820, 560
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255); d.ellipse([cx - R + 62, cy - R + 62, cx + R - 62, cy + R - 62], fill=0)
    d.polygon([(cx - 60, cy - 60), (cx + 60, cy - 60), (cx + 40, cy - R + 50), (cx - 40, cy - R + 50)], fill=255)  # rayo del volante
    img = Image.new("RGB", (W2, H2), (12, 12, 15))
    if manos:
        dm = ImageDraw.Draw(img)
        for (hx, hy, s) in ((cx - 420, 1420, 1), (cx + 400, 1400, -1)):
            d.polygon([(hx - 60 * s, hy + 40), (hx + 30 * s, hy - 70), (hx + 120 * s, hy - 40), (hx + 70 * s, hy + 80)], fill=255)   # mano
            d.polygon([(hx - 60 * s, hy + 40), (hx + 70 * s, hy + 80), (hx + 40 * s, H2), (hx - 220 * s, H2)], fill=255)            # manga
            dm.polygon([(hx - 60 * s, hy + 40), (hx + 30 * s, hy - 70), (hx + 120 * s, hy - 40), (hx + 70 * s, hy + 80)], fill=PIEL)
            dm.polygon([(hx - 60 * s, hy + 40), (hx + 70 * s, hy + 80), (hx + 40 * s, H2), (hx - 220 * s, H2)], fill=MEZCLILLA)
            for j in range(4):    # uñas rojas sobre el volante
                ux, uy = hx + (20 + j * 26) * s, hy - 58 + j * 16
                dm.ellipse([ux - 9, uy - 7, ux + 9, uy + 7], fill=UNAS)
    m2 = m
    img = _luz(img, [(800, 900, 500, 500, 0.9)], amb=(0.3, 0.33, 0.45), tinte=(0.7, 0.95, 1.0))
    img = S.borde(img, np.asarray(m2, np.float32) / 255, (1, -1), (90, 170, 200), 6, 1.0, 3)
    c_vol = img.convert("RGBA"); c_vol.putalpha(m2)
    return [(c_dash, 0.45), (c_vol, 0.8)]


# ---------------------------------------------------------------- pantalla del GPS (genérica)
CEL = (590, 600, 1000, 1150)


def _pantalla(modo):
    w, h = CEL[2] - CEL[0], CEL[3] - CEL[1]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 36, fill=(10, 10, 12, 255), outline=(60, 64, 72, 255), width=4)
    sc = Image.new("RGBA", (w - 28, h - 28), PANT + (255,)); sd = ImageDraw.Draw(sc)
    sw, sh = sc.size
    # mapa: barranco (zona sombreada) a la izquierda, ruta que sube y gira a la izquierda
    sd.polygon([(0, 160), (130, 170), (150, sh), (0, sh)], fill=(30, 32, 36, 255))
    for k in range(-10, 30):
        sd.line([(k * 18, 150), (k * 18 - 120, sh)], fill=(44, 46, 52, 255), width=3)
    sd.line([(130, 170), (150, sh)], fill=(210, 70, 60, 255), width=4)                    # borde del barranco
    for yy in range(180, sh, 40):
        sd.line([(140, yy), (128, yy + 14)], fill=(210, 70, 60, 255), width=3)
    sd.line([(sw * 0.62, sh), (sw * 0.62, 260)], fill=(70, 74, 84, 255), width=26)        # calles grises
    sd.line([(sw * 0.62, 260), (sw, 200)], fill=(70, 74, 84, 255), width=22)
    if modo == "llegaste":
        sd.line([(sw * 0.62, sh), (sw * 0.62, 300)], fill=RUTA + (255,), width=16)
        sd.ellipse([sw * 0.62 - 26, 250, sw * 0.62 + 26, 302], fill=(220, 60, 60, 255))
        sd.polygon([(sw * 0.62 - 20, 290), (sw * 0.62 + 20, 290), (sw * 0.62, 330)], fill=(220, 60, 60, 255))
    else:
        sd.line([(sw * 0.62, sh), (sw * 0.62, 300), (60, 290)], fill=RUTA + (255,), width=16, joint="curve")
    sd.polygon([(sw * 0.62 - 22, sh - 70), (sw * 0.62 + 22, sh - 70), (sw * 0.62, sh - 118)], fill=(240, 240, 250, 255))   # flecha del auto
    # barra de instrucción
    col = {"izquierda": (22, 110, 70), "recalcula": (90, 90, 100), "suplica": (150, 40, 40), "llegaste": (22, 110, 70)}[modo]
    sd.rectangle([0, 0, sw, 160], fill=col + (255,))
    if modo == "llegaste":
        sd.text((sw / 2, 46), "Ha llegado", font=_f(42), fill=(245, 245, 245, 255), anchor="mm")
        sd.text((sw / 2, 96), "a su destino", font=_f(42), fill=(245, 245, 245, 255), anchor="mm")
    elif modo == "recalcula":
        sd.text((sw / 2 + 36, 80), "Recalculando…", font=_f(36), fill=(240, 240, 245, 255), anchor="mm")
    else:
        # flecha a la izquierda
        sd.line([(110, 92), (110, 46), (44, 46)], fill=(255, 255, 255, 255), width=14, joint="curve")
        sd.polygon([(22, 46), (54, 18), (54, 74)], fill=(255, 255, 255, 255))
        sd.text((150, 16), "300 m" if modo == "izquierda" else "AHORA", font=_f(54), fill=(255, 255, 255, 255))
        sd.text((sw / 2, 128), "Gire a la izquierda", font=_f(30), fill=(230, 240, 235, 255), anchor="mm")
    im.alpha_composite(sc, (14, 14))
    return im


def gps(arg=""):
    modo = arg or "izquierda"
    img = _carretera(oscuro=(modo == "llegaste"), baranda_rota=(modo != "llegaste"))
    d = ImageDraw.Draw(img)
    # soporte del celular
    d.rectangle([760, 1090, 820, 1180], fill=(14, 14, 18))
    ph = _pantalla(modo)
    img.paste(ph, CEL[:2], ph)
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rounded_rectangle(CEL, 36, fill=(20, 50, 70))
    img = _add(img, lay, 0, 90, 1.0)
    return img, {"capas": _tablero_capas(), "modo": modo}


# ---------------------------------------------------------------- tablero con el reloj
def tablero(arg=""):
    hora = arg or "2:20"
    img = Image.new("RGB", (W2, H2), (4, 5, 8))
    d = ImageDraw.Draw(img)
    # vista por el parabrisas arriba
    top = _carretera().crop((0, 300, W2, 700))
    img.paste(top, (0, 0)); img.paste(Image.new("RGB", (W2, 520), (4, 5, 8)), (0, 400))
    d.rounded_rectangle([90, 460, 1100, 1260], 140, fill=(10, 11, 15), outline=(30, 34, 44), width=6)   # cuadro de instrumentos
    for cxs in (330, 860):
        d.ellipse([cxs - 200, 620, cxs + 200, 1020], outline=(40, 50, 60), width=8)
        for k in range(11):
            a = math.radians(140 + k * 26)
            d.line([(cxs + 175 * math.cos(a), 820 + 175 * math.sin(a)), (cxs + 195 * math.cos(a), 820 + 195 * math.sin(a))], fill=(120, 200, 230), width=5)
    d.rounded_rectangle([450, 650, 740, 830], 22, fill=(4, 10, 14), outline=(40, 70, 80), width=3)
    d.text((595, 742), hora, font=_f(120), fill=(120, 230, 255), anchor="mm")
    d.text((595, 880), "ODO 148 203 km", font=_f(28, False), fill=(80, 130, 150), anchor="mm")
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).text((595, 742), hora, font=_f(120), fill=(40, 110, 140), anchor="mm")
    img = _add(img, lay, 0, 30, 1.2)
    def vol(dd):
        cx, cy, R = 594, 2000, 720
        dd.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255); dd.ellipse([cx - R + 70, cy - R + 70, cx + R - 70, cy + R - 70], fill=0)
    c = _sil(vol, rim=(90, 170, 210), luz=(0, -1), k=6)
    return img, {"capas": [(c, 0.8)], "agujas": (330, 860, 820)}


# ---------------------------------------------------------------- app de viajes (genérica)
def app(arg=""):
    modo = arg or "perfil"
    img = S.vgrad(W2, H2, (6, 7, 12), (2, 2, 4))
    x0, y0, x1, y1 = 250, 420, 940, 1740
    w, h = x1 - x0, y1 - y0
    ph = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 60, fill=(10, 10, 12, 255), outline=(50, 52, 60, 255), width=5)
    sc = Image.new("RGBA", (w - 40, h - 40), (24, 26, 32, 255)); sd = ImageDraw.Draw(sc)
    sw = sc.width
    sd.text((sw / 2, 70), "Nuevo viaje" if modo == "aceptar" else "Tu pasajero", font=_f(50), fill=(240, 240, 245, 255), anchor="mm")
    sd.ellipse([sw / 2 - 120, 150, sw / 2 + 120, 390], fill=(70, 72, 80, 255))
    sd.ellipse([sw / 2 - 48, 190, sw / 2 + 48, 290], fill=(120, 122, 130, 255))             # silueta sin foto
    sd.chord([sw / 2 - 95, 290, sw / 2 + 95, 450], 180, 360, fill=(120, 122, 130, 255))
    sd.ellipse([sw / 2 - 120, 150, sw / 2 + 120, 390], outline=(90, 92, 100, 255), width=4)
    sd.text((sw / 2, 440), "Sin foto", font=_f(40, False), fill=(170, 172, 180, 255), anchor="mm")
    nv = "2 viajes" if modo == "aceptar" else "1 viaje"
    sd.rounded_rectangle([60, 500, sw - 60, 640], 24, fill=(34, 36, 44, 255))
    sd.text((sw / 2, 545), nv, font=_f(48), fill=(255, 255, 255, 255), anchor="mm")
    sd.text((sw / 2, 605), "último: hace 1 año" if modo == "perfil" else "último: ayer", font=_f(34, False), fill=(235, 80, 80, 255), anchor="mm")
    if modo == "aceptar":
        sd.rounded_rectangle([60, 1110, sw - 60, 1250], 40, fill=(200, 36, 40, 255))
        sd.text((sw / 2, 1180), "Aceptar", font=_f(62), fill=(255, 255, 255, 255), anchor="mm")
    else:
        sd.text((sw / 2, 1180), "Viaje terminado", font=_f(36, False), fill=(150, 150, 160, 255), anchor="mm")
    ph.alpha_composite(sc, (20, 20))
    img.paste(ph, (x0, y0), ph)
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rounded_rectangle([x0, y0, x1, y1], 60, fill=(30, 32, 44))
    img = _add(img, lay, 0, 120, 1.0)
    # mano de Daniela con uñas rojas y manga de mezclilla (capa)
    m = Image.new("L", (W2, H2), 0); dm = ImageDraw.Draw(m)
    mi = Image.new("RGB", (W2, H2), PIEL); di = ImageDraw.Draw(mi)
    dm.polygon([(1188, 1560), (900, 1620), (880, 1720), (1188, 1860)], fill=255)
    dm.rounded_rectangle([720, 1600, 960, 1660], 30, fill=255)      # pulgar a punto de tocar
    di.rounded_rectangle([720, 1600, 780, 1660], 20, fill=UNAS)
    dm.polygon([(1188, 1720), (1000, 1780), (1060, 2112), (1188, 2112)], fill=255)
    di.polygon([(1188, 1720), (1000, 1780), (1060, 2112), (1188, 2112)], fill=MEZCLILLA)
    di.polygon([(1188, 1740), (1010, 1790), (1020, 1860), (1188, 1820)], fill=BORREGA)
    mi = _luz(mi, [(600, 1000, 500, 600, 0.9)], amb=(0.18, 0.2, 0.3), tinte=(0.8, 0.85, 1.0))
    mi = S.borde(mi, np.asarray(m, np.float32) / 255, (-1, -1), (120, 140, 200), 6, 1.0, 3)
    cm = mi.convert("RGBA"); cm.putalpha(m)
    boton = (x0 + 20 + 60, y0 + 20 + 1110, x1 - 20 - 60, y0 + 20 + 1250)
    return img, {"capas": [(cm, 0.7)], "modo": modo, "boton": boton}


# ---------------------------------------------------------------- retrovisor
def _vista_espejo(w, h, boca=False):
    """Lo que se ve en el espejo: asiento de atrás, el pasajero justo detrás de la chofer."""
    im = S.vgrad(w, h, (10, 12, 20), (4, 4, 8))
    d = ImageDraw.Draw(im)
    if not boca:
        d.rectangle([w * 0.1, h * 0.06, w * 0.9, h * 0.42], fill=(14, 18, 32))          # medallón trasero
        for k in range(5):
            x = w * (0.18 + 0.15 * k); d.ellipse([x - 4, h * 0.3, x + 4, h * 0.3 + 6], fill=(150, 120, 80))   # luces lejanas
        s, cx, oy = h / 230.0, w * 0.36, 0.0
    else:
        s, cx = h / 165.0, w * 0.5
        oy = -50 * s
    Y = lambda v: v * s + oy
    X = lambda v: cx + v * s
    d.polygon([(X(-125), h), (X(-95), Y(170)), (X(95), Y(170)), (X(125), h)], fill=(6, 6, 8))          # chamarra negra
    d.rectangle([X(-32), Y(148), X(32), Y(185)], fill=(9, 9, 11))                                   # cuello cerrado
    d.line([(X(0), Y(160)), (X(0), h)], fill=(30, 30, 34), width=max(2, int(1.2 * s)))              # cierre
    d.ellipse([X(-44), Y(70), X(44), Y(170)], fill=(40, 32, 31))                                    # cara en sombra
    d.ellipse([X(-34), Y(120), X(34), Y(168)], fill=(56, 44, 42))                                   # mentón
    for k in range(40):                                                                             # barba de días
        rr = random.Random(k); d.point((X(rr.uniform(-28, 28)), Y(rr.uniform(150, 166))), fill=(20, 16, 16))
    d.chord([X(-19), Y(134), X(19), Y(147)], 0, 180, fill=(104, 64, 60))                           # sonrisa
    d.line([(X(-23), Y(139)), (X(23), Y(137))], fill=(30, 14, 14), width=max(2, int(1.5 * s)))
    d.chord([X(-52), Y(48), X(52), Y(128)], 180, 360, fill=GORRA)                                   # gorra gris oscuro
    d.polygon([(X(-56), Y(88)), (X(70), Y(88)), (X(62), Y(103)), (X(-50), Y(101))], fill=(46, 48, 52))
    d.rectangle([X(-48), Y(101), X(48), Y(116)], fill=(5, 5, 7))                                    # sombra de la visera: sin ojos
    im = _luz(im, [(cx, Y(142), 55 * s, 34 * s, 1.7)], amb=(0.5, 0.55, 0.8), tinte=(0.75, 1.0, 1.05))
    return im


def retrovisor(arg=""):
    boca = arg == "boca"
    img = _carretera()
    img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), 0.35)
    if boca:
        ex0, ey0, ex1, ey1 = 70, 430, 1118, 1060
    else:
        ex0, ey0, ex1, ey1 = 150, 470, 1040, 860
    w, h = ex1 - ex0, ey1 - ey0
    vista = _vista_espejo(w + 40, h + 40, boca)
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], 50, fill=255)
    def marco(d):
        d.rounded_rectangle([ex0 - 18, ey0 - 18, ex1 + 18, ey1 + 18], 64, fill=255)
        d.rounded_rectangle([ex0, ey0, ex1, ey1], 50, fill=0)
        if not boca: d.rectangle([(ex0 + ex1) // 2 - 20, 200, (ex0 + ex1) // 2 + 20, ey0], fill=255)
    capa_m = _sil(marco, rim=(120, 170, 210), luz=(0, -1), k=4)
    capas = [(capa_m, 0.35)]
    if not boca: capas += _tablero_capas()
    return img, {"capas": capas, "vista": vista, "mask": mask, "pos": (ex0, ey0)}


# ---------------------------------------------------------------- bifurcación CUOTA / LIBRE
def bifurcacion(arg=""):
    img = S.vgrad(W2, H2, (6, 9, 20), (2, 3, 6))
    d = ImageDraw.Draw(img)
    vy = 640
    d.polygon([(0, vy), (W2, vy), (W2, DASH_Y), (0, DASH_Y)], fill=(6, 7, 9))
    d.polygon([(330, vy), (370, vy), (600, DASH_Y), (-200, DASH_Y)], fill=(44, 44, 50))      # izquierda: cuota
    d.polygon([(820, vy), (860, vy), (1400, DASH_Y), (580, DASH_Y)], fill=(34, 32, 30))      # derecha: libre (más vieja)
    d.polygon([(370, vy), (820, vy), (600, DASH_Y)], fill=(10, 12, 10))                      # camellón
    for x0, txt, encendido in ((160, "CUOTA", True), (700, "LIBRE", False)):
        d.rectangle([x0 + 150, 560, x0 + 166, vy], fill=(50, 50, 50))
        col = (20, 110, 60) if encendido else (8, 34, 20)
        d.rounded_rectangle([x0, 420, x0 + 330, 570], 14, fill=col, outline=(220, 230, 220) if encendido else (60, 70, 64), width=6)
        d.text((x0 + 165, 470), txt, font=_f(66), fill=(240, 245, 240) if encendido else (70, 84, 76), anchor="mm")
        d.polygon([(x0 + 140, 545), (x0 + 190, 545), (x0 + 165, 515)], fill=(240, 245, 240) if encendido else (70, 84, 76))
    img = _luz(img, [(300, 500, 260, 200, 0.9), (900, 980, 380, 240, 1.4)], amb=(0.45, 0.5, 0.7), tinte=(1.0, 0.95, 0.8))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rounded_rectangle([160, 420, 490, 570], 14, fill=(30, 90, 50))
    img = _add(img, lay, 0, 40, 0.9)
    return img, {"capas": _tablero_capas(manos=True)}


# ---------------------------------------------------------------- curva con barranco
def curva(arg=""):
    img = _carretera(curva=-120)
    return img, {"capas": _tablero_capas(), "giro": arg == "giro"}


# ---------------------------------------------------------------- cinturón
def cinturon(arg=""):
    img = S.vgrad(W2, H2, (20, 8, 10), (6, 3, 4))
    d = ImageDraw.Draw(img)
    rr = random.Random(2)
    for _ in range(300):   # tela del asiento
        x, y = rr.randint(0, W2), rr.randint(0, H2)
        d.line([(x, y), (x + 30, y)], fill=(26, 12, 14), width=2)
    d.rounded_rectangle([520, 900, 900, 1120], 40, fill=(22, 22, 26), outline=(90, 90, 100), width=5)   # hebilla (receptor)
    d.rounded_rectangle([640, 960, 790, 1020], 16, fill=(170, 30, 34))                       # botón rojo
    d.polygon([(900, 1120), (1188, 1500), (1188, 1600), (880, 1180)], fill=(30, 30, 34))
    img = _luz(img, [(650, 900, 600, 500, 1.2)], amb=(0.25, 0.12, 0.14), tinte=(1.0, 0.45, 0.42))
    # lengüeta metálica (sprite que sale)
    lg = Image.new("RGBA", (200, 150), (0, 0, 0, 0)); ld = ImageDraw.Draw(lg)
    ld.rounded_rectangle([0, 10, 110, 140], 26, fill=(120, 112, 112, 255), outline=(255, 200, 190, 255), width=4)   # lengüeta con ranura
    ld.rounded_rectangle([28, 50, 84, 76], 10, fill=(20, 16, 16, 255))
    ld.rectangle([110, 50, 200, 100], fill=(170, 160, 160, 255))
    # mano del pasajero con reloj de correa café (capa con el pulgar)
    def mano(dd):
        dd.polygon([(1188, 640), (900, 760), (760, 900), (820, 980), (1000, 900), (1188, 900)], fill=255)
        dd.rounded_rectangle([680, 930, 820, 990], 28, fill=255)
    cm = _sil(mano, color=(46, 30, 28), rim=(255, 110, 100), luz=(-1, -1), k=6)
    cd = ImageDraw.Draw(cm)
    cd.polygon([(1060, 700), (1120, 676), (1170, 860), (1110, 884)], fill=(96, 60, 30, 255))      # correa café
    cd.ellipse([1080, 740, 1160, 820], fill=(130, 130, 140, 255)); cd.ellipse([1092, 752, 1148, 808], fill=(20, 20, 24, 255))
    cd.polygon([(1188, 600), (1060, 660), (1100, 760), (1188, 720)], fill=(5, 5, 7, 255))         # manga negra
    return img, {"lengueta": lg, "capas": [(cm, 0.6)], "suelta": arg == "suelta"}


# ---------------------------------------------------------------- brecha al retén
def brecha(arg=""):
    img = S.vgrad(W2, H2, (5, 7, 14), (2, 2, 4))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 760), (W2, 740), (W2, H2), (0, H2)], fill=(6, 8, 8))                      # monte oscuro
    d.polygon([(560, 760), (640, 760), (1050, DASH_Y + 60), (140, DASH_Y + 60)], fill=(58, 46, 34))  # brecha de tierra
    rr = random.Random(8)
    for _ in range(90):   # piedras y surcos
        y = rr.uniform(770, DASH_Y + 40); half = 40 + (y - 760) * 1.3
        x = rr.uniform(600 - half, 600 + half); r = 2 + (y - 760) / 60
        d.ellipse([x - r, y - r * 0.5, x + r, y + r * 0.5], fill=(60, 48, 34))
    # retén al fondo: dos patrullas y conos
    for px in (400, 640):
        d.rounded_rectangle([px, 690, px + 160, 756], 18, fill=(16, 16, 20))
        d.rectangle([px + 40, 670, px + 120, 690], fill=(22, 22, 28))
        for wx in (px + 30, px + 130): d.ellipse([wx - 18, 740, wx + 18, 776], fill=(6, 6, 8))
    for cx in (540, 600, 660):
        d.polygon([(cx - 12, 770), (cx + 12, 770), (cx, 730)], fill=(230, 110, 30))
    img = _luz(img, [(594, 1050, 500, 330, 1.5), (594, 740, 260, 70, 0.6)], amb=(0.5, 0.55, 0.7), tinte=(1.0, 0.92, 0.75))
    def arboles(dd):
        rr = random.Random(6)
        for x, w in ((0, 260), (230, 70), (900, 120), (1060, 160)):
            dd.polygon([(x, 0), (x + w, 0), (x + w + rr.randint(-20, 20), H2), (x - 10, H2)], fill=255)
        for _ in range(20):
            x = rr.choice([rr.randint(0, 300), rr.randint(880, W2)]); y = rr.randint(0, 900)
            dd.line([(x, y), (x + rr.randint(-200, 200), y + rr.randint(-100, 60))], fill=255, width=rr.randint(8, 20))
    ca = _sil(arboles, color=(3, 4, 6), rim=(160, 160, 190), luz=(0, 1), k=5)
    return img, {"capas": [(ca, 0.7)] + _tablero_capas(manos=False), "huye": arg == "huye", "luces": [(480, 672), (720, 672)]}


# ---------------------------------------------------------------- la oficial Marisol
def _marisol(boca=False):
    parts = []
    cx, cy = 560, 700
    b = S.capa(parts, MARINO)
    b.polygon([(cx - 260, 1000), (cx - 120, 880), (cx + 120, 880), (cx + 270, 1000), (cx + 300, H2), (cx - 300, H2)], fill=255)
    v = S.capa(parts, CHALECO)
    v.polygon([(cx - 230, 1000), (cx - 90, 900), (cx - 40, 1100), (cx - 60, H2), (cx - 280, H2)], fill=255)
    v.polygon([(cx + 230, 1000), (cx + 90, 900), (cx + 40, 1100), (cx + 60, H2), (cx + 280, H2)], fill=255)
    p = S.capa(parts, PIEL)
    p.rectangle([cx - 45, 820, cx + 45, 900], fill=255)
    p.ellipse([cx - 105, cy - 130, cx + 105, cy + 140], fill=255)
    h = S.capa(parts, (16, 12, 12))
    h.chord([cx - 112, cy - 145, cx + 112, cy + 60], 180, 360, fill=255)
    h.polygon([(cx + 90, cy - 40), (cx + 130, cy + 40), (cx + 150, cy + 200), (cx + 110, cy + 210), (cx + 92, cy + 60)], fill=255)  # trenza hacia la nuca
    for k in range(4):
        h.ellipse([cx + 108, cy + 70 + k * 40, cx + 150, cy + 112 + k * 40], fill=255)
    gorra = S.capa(parts, (14, 18, 34))
    gorra.chord([cx - 120, cy - 175, cx + 120, cy - 30], 180, 360, fill=255)
    gorra.polygon([(cx - 130, cy - 100), (cx + 130, cy - 100), (cx + 150, cy - 72), (cx - 150, cy - 72)], fill=255)
    if boca:
        mm = S.capa(parts, PIEL)
        mm.rounded_rectangle([cx - 90, cy + 30, cx + 110, cy + 120], 40, fill=255)      # mano tapando la boca
        mm.polygon([(cx - 60, cy + 100), (cx + 60, cy + 110), (cx + 150, 1000), (cx + 20, 1040)], fill=255)
        mg = S.capa(parts, MARINO)
        mg.polygon([(cx + 20, 980), (cx + 150, 960), (cx + 200, 1200), (cx + 40, 1220)], fill=255)
    else:
        mm = S.capa(parts, MARINO)
        mm.polygon([(cx + 230, 1000), (cx + 330, 1080), (870, 1150), (850, 1210), (cx + 220, 1160)], fill=255)  # brazo con linterna
        l = S.capa(parts, (30, 30, 34))
        l.rounded_rectangle([850, 1130, 960, 1190], 14, fill=255)
    img = Image.new("RGB", (W2, H2), (0, 0, 0))
    img, u = S.rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for y in (1150, 1260):   # franjas reflejantes
        d.rectangle([cx - 280, y, cx - 60, y + 26], fill=(220, 225, 220)); d.rectangle([cx + 60, y, cx + 280, y + 26], fill=(220, 225, 220))
    for s in (-1, 1):        # ojos muy abiertos
        ex = cx + s * 42
        d.ellipse([ex - 22, cy - 18, ex + 22, cy + 12], fill=(225, 222, 220)); d.ellipse([ex - 9, cy - 12, ex + 9, cy + 6], fill=(30, 20, 18))
        d.line([(ex - 26, cy - 34), (ex + 22, cy - 40 + (8 if boca else 0) * s)], fill=(20, 14, 12), width=7)
    if not boca:
        d.line([(cx - 30, cy + 80), (cx + 30, cy + 80)], fill=(90, 50, 48), width=7)
    d.ellipse([cx - 14, cy - 140, cx + 14, cy - 112], fill=(180, 160, 70))                 # placa de la gorra
    img = _luz(img, [(cx, cy + 300, 380, 500, 1.1)], amb=(0.25, 0.27, 0.38), tinte=(1.0, 0.98, 0.92))
    img = S.borde(img, u, None, (170, 180, 220), 6, 1.0, 3)
    return img, u


def oficial(arg=""):
    boca = arg == "boca"
    img = S.vgrad(W2, H2, (8, 10, 20), (3, 3, 6))
    fig, u = _marisol(boca)
    img = Image.composite(fig, img, Image.fromarray((u * 255).astype(np.uint8)))
    def marco(d):   # ventanilla del conductor vista desde adentro
        d.rectangle([0, 0, W2, 300], fill=255); d.rectangle([0, 0, 120, H2], fill=255); d.rectangle([1060, 0, W2, H2], fill=255)
        d.polygon([(0, 1460), (W2, 1380), (W2, H2), (0, H2)], fill=255)
    c = _sil(marco, rim=(150, 160, 210), luz=None, k=5)
    return img, {"capas": [(c, 0.8)]}


def foto(arg=""):
    """El celular de Marisol con la foto de su hermana (misma chamarra de chofer, gafete)."""
    img = S.vgrad(W2, H2, (6, 6, 12), (2, 2, 4))
    x0, y0, x1, y1 = 260, 430, 930, 1560
    ph = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, ph.width - 1, ph.height - 1], 60, fill=(10, 10, 12, 255), outline=(50, 52, 60, 255), width=5)
    fw, fh = ph.width - 40, ph.height - 40
    f = S.vgrad(fw, fh, (120, 140, 170), (60, 70, 90)); fd = ImageDraw.Draw(f)
    cx = fw // 2
    fd.polygon([(cx - 260, fh), (cx - 220, 640), (cx + 220, 640), (cx + 260, fh)], fill=MEZCLILLA)    # chamarra de mezclilla
    fd.polygon([(cx - 200, 640), (cx - 40, 640), (cx - 70, 820), (cx - 230, 740)], fill=BORREGA)      # cuello de borrega
    fd.polygon([(cx + 200, 640), (cx + 40, 640), (cx + 70, 820), (cx + 230, 740)], fill=BORREGA)
    fd.rectangle([cx - 40, 560, cx + 40, 650], fill=PIEL)
    fd.ellipse([cx - 120, 280, cx + 120, 580], fill=PIEL)
    fd.chord([cx - 140, 240, cx + 140, 520], 180, 360, fill=(40, 26, 20))
    fd.rectangle([cx - 140, 380, cx - 100, 640], fill=(40, 26, 20)); fd.rectangle([cx + 100, 380, cx + 140, 640], fill=(40, 26, 20))
    for s in (-1, 1):
        fd.ellipse([cx + s * 45 - 12, 410, cx + s * 45 + 12, 430], fill=(30, 20, 18))
    fd.arc([cx - 50, 460, cx + 50, 520], 20, 160, fill=(120, 50, 50), width=6)   # sonrisa
    fd.rounded_rectangle([cx + 60, 860, cx + 200, 1040], 10, fill=(235, 235, 230))   # gafete
    fd.rectangle([cx + 80, 880, cx + 140, 950], fill=(120, 130, 150)); fd.text((cx + 130, 990), "CHOFER", font=_f(24), fill=(40, 40, 50), anchor="mm")
    f = f.convert("RGBA")
    ph.alpha_composite(f, (20, 20))
    img.paste(ph, (x0, y0), ph)
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rounded_rectangle([x0, y0, x1, y1], 60, fill=(40, 46, 60))
    img = _add(img, lay, 0, 120, 1.0)
    def mano(dd):
        dd.polygon([(0, 1300), (300, 1240), (330, 1500), (0, 1700)], fill=255)
        dd.rounded_rectangle([240, 1250, 360, 1310], 26, fill=255)
    cm = _sil(mano, color=(60, 46, 42), rim=(150, 160, 220), luz=(1, -1))
    ImageDraw.Draw(cm).polygon([(0, 1500), (220, 1440), (260, 1620), (0, 1760)], fill=MARINO + (255,))
    return img, {"capas": [(cm, 0.65)]}


# ---------------------------------------------------------------- animación por cuadro
def _limpiadores(im, tt, pivote=(300, DASH_Y - 10), largo=720):
    """Limpiaparabrisas que barre (ciclo de 1.6 s)."""
    ph = (tt % 1.6) / 1.6
    ang = 180 - 80 * math.sin(math.pi * ph) ** 2      # tumbado a la izquierda → arriba → regresa
    a = math.radians(ang)
    px, py = pivote
    ex, ey = px - largo * math.cos(math.pi - a) * -1, py - largo * math.sin(a)
    ex = px + largo * math.cos(a); ey = py - largo * math.sin(a)
    d = ImageDraw.Draw(im)
    d.line([(px, py), (ex, ey)], fill=(4, 4, 6), width=16)
    d.line([(px, py - 6), (ex, ey - 6)], fill=(60, 80, 110), width=2)


def _rayas(im, tt, vx=VP[0], vy=VP[1], vel=1.2, parada=False):
    """Rayas centrales que avanzan hacia la cámara."""
    d = ImageDraw.Draw(im)
    fase = 0 if parada else (tt * vel) % 1.0
    for k in range(7):
        u0 = (k + fase) / 7; u1 = u0 + 0.06
        if u1 > 1: continue
        y0 = vy + (DASH_Y - vy) * u0 ** 2.2; y1 = vy + (DASH_Y - vy) * u1 ** 2.2
        w0, w1 = 2 + 14 * u0 ** 2.2, 2 + 14 * u1 ** 2.2
        x0 = vx + 40 * u0 ** 2.2; x1 = vx + 40 * u1 ** 2.2
        c = (210, 190, 120)
        d.polygon([(x0 - w0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1 - w1, y1)], fill=c)


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    n = nombre.split(":")[0]
    h0, hd = info.get("habla", (0.0, 1.0))
    if extra is None: return base
    if n == "gps":
        im = base.copy()
        modo = extra["modo"]
        _rayas(im, tt, parada=(modo == "llegaste"))
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = CEL
        habla = h0 <= ts <= h0 + hd
        if modo == "recalcula":   # ruedita girando
            cx, cy = x0 + 14 + 46, y0 + 14 + 70
            for k in range(8):
                a = tt * 6 + k * math.pi / 4
                c = int(80 + 170 * (k / 7))
                d.ellipse([cx + 22 * math.cos(a) - 5, cy + 22 * math.sin(a) - 5, cx + 22 * math.cos(a) + 5, cy + 22 * math.sin(a) + 5], fill=(c, c, c))
        if habla and modo != "llegaste":   # la flecha del mapa parpadea cuando ella habla
            if (tt * 4) % 1 < 0.5:
                sx = x0 + 14 + int((x1 - x0 - 28) * 0.62)
                d.polygon([(sx - 22, y1 - 14 - 70), (sx + 22, y1 - 14 - 70), (sx, y1 - 14 - 118)], fill=(90, 200, 255))
        if habla and modo in ("recalcula", "suplica", "llegaste"):   # la pantalla "respira" con la voz
            k = 0.5 + 0.5 * math.sin(tt * 9)
            reg = im.crop((x0 + 14, y0 + 14, x1 - 14, y1 - 14))
            a = np.asarray(reg, np.float32) * (1.0 + 0.18 * k)
            im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x0 + 14, y0 + 14))
        if "lluvia" in flags: _limpiadores(im, tt)
        return im
    if n == "tablero":
        im = base.copy(); d = ImageDraw.Draw(im)
        if (tt % 0.8) < 0.4:   # intermitente izquierda
            d.polygon([(470, 560), (540, 520), (540, 600)], fill=(40, 230, 90)); d.rectangle([540, 545, 600, 575], fill=(40, 230, 90))
        a1, a2, cyy = extra["agujas"]
        for cxs, base_a in ((a1, 200), (a2, 250)):
            ang = math.radians(base_a + 3 * math.sin(tt * 2.3))
            d.line([(cxs, cyy), (cxs + 160 * math.cos(ang), cyy + 160 * math.sin(ang))], fill=(230, 60, 50), width=7)
        return im
    if n == "app":
        im = base.copy()
        if extra["modo"] == "aceptar":
            bx0, by0, bx1, by1 = extra["boton"]
            k = 0.5 + 0.5 * math.sin(tt * 2 * math.pi * 1.1)
            d = ImageDraw.Draw(im)
            g = int(10 + 18 * k)
            d.rounded_rectangle([bx0 - g, by0 - g, bx1 + g, by1 + g], 40 + g, outline=(255, 60, 60), width=4)
        return im
    if n == "retrovisor":
        im = base.copy()
        ex0, ey0 = extra["pos"]
        v = extra["vista"]
        dx = int(6 * math.sin(tt * 1.7)); dy = int(4 * math.sin(tt * 2.9))
        w, h = extra["mask"].size
        crop = v.crop((20 + dx, 20 + dy, 20 + dx + w, 20 + dy + h))
        # luz de un auto que pasa: banda que cruza el espejo cada 2.6 s
        ph = (tt % 2.6) / 2.6
        if ph < 0.35:
            a = np.asarray(crop, np.float32)
            xs = np.arange(w)[None, :, None]
            band = np.exp(-((xs - (ph / 0.35) * w * 1.4 + 0.2 * w) / (0.12 * w)) ** 2)
            a = a + band * np.array([90, 80, 60]) * 0.8
            crop = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        im.paste(crop, (ex0, ey0), extra["mask"])
        if "late" not in flags and "lluvia" in flags: pass
        return im
    if n == "bifurcacion":
        im = base.copy()
        _rayas(im, tt, vx=880 + (int(-260 * _ease(p)) if "libre" in nombre else 0), vy=640)
        if "lluvia" in flags: _limpiadores(im, tt)
        return im
    if n == "curva":
        im = base.copy()
        _rayas(im, tt, vx=VP[0] - 120, vel=1.6)
        if extra["giro"]:   # volantazo: el mundo gira y se va hacia la "nada"
            e = _ease((ts - 0.35) / 0.5)
            im = im.rotate(-14 * e, resample=Image.BILINEAR, center=(594, 900))
            im = ImageChops.offset(im, int(380 * e), int(-60 * e))
        if "lluvia" in flags: _limpiadores(im, tt)
        return im
    if n == "cinturon":
        im = base.copy(); d = ImageDraw.Draw(im)
        e = _ease((ts - 0.5) / 0.22) if extra["suelta"] else 0.0
        x, y = int(420 - 330 * e), int(930 - 330 * e)      # la lengüeta sale y la cinta se recoge
        d.polygon([(-40, 200), (80, 160), (x + 60, y + 20), (x - 10, y + 120)], fill=(46, 44, 50))
        d.line([(80, 160), (x + 60, y + 20)], fill=(140, 70, 70), width=3)
        lg = extra["lengueta"].rotate(-20 + 35 * e, resample=Image.BILINEAR, expand=True)
        im.paste(lg, (x, y), lg)
        return im
    if n == "brecha":
        im = base.copy(); d = ImageDraw.Draw(im)
        w = math.sin(2 * math.pi * 1.25 * tt)
        for k, (lx, ly) in enumerate(extra["luces"]):   # torretas rojo / azul
            c = (255, 40, 40) if (w > 0) == (k == 0) else (50, 90, 255)
            d.rectangle([lx - 26, ly - 6, lx + 26, ly + 6], fill=c)
        if extra["huye"]:   # silueta con gorra que corre hacia el monte
            u = _ease(p)
            sx, sy, s = 660 + 300 * u, 1060 - 140 * u, 1.7 - 0.7 * u
            st = math.sin(tt * 14)
            body = [(sx - 30 * s, sy - 150 * s), (sx + 30 * s, sy - 150 * s), (sx + 36 * s, sy - 40 * s), (sx - 36 * s, sy - 40 * s)]
            d.polygon(body, fill=(4, 4, 6))
            d.ellipse([sx - 22 * s, sy - 200 * s, sx + 22 * s, sy - 150 * s], fill=(4, 4, 6))
            d.polygon([(sx - 26 * s, sy - 190 * s), (sx + 40 * s, sy - 186 * s), (sx + 26 * s, sy - 176 * s), (sx - 24 * s, sy - 176 * s)], fill=(30, 32, 36))  # gorra
            d.line([(sx - 14 * s, sy - 44 * s), (sx - 14 * s - 40 * s * st, sy + 40 * s)], fill=(4, 4, 6), width=int(18 * s))
            d.line([(sx + 14 * s, sy - 44 * s), (sx + 14 * s + 40 * s * st, sy + 40 * s)], fill=(4, 4, 6), width=int(18 * s))
            d.line([(sx - 30 * s, sy - 140 * s), (sx - 60 * s - 30 * s * st, sy - 80 * s)], fill=(4, 4, 6), width=int(14 * s))
        return im
    return base


ESCENAS = {"gps": gps, "tablero": tablero, "app": app, "retrovisor": retrovisor, "bifurcacion": bifurcacion,
           "curva": curva, "cinturon": cinturon, "brecha": brecha, "oficial": oficial, "foto": foto}

FOCO = {"gps": (795, 780), "tablero": (595, 742), "app": (594, 1100), "retrovisor": (480, 700), "bifurcacion": (860, 560),
        "curva": (380, 800), "cinturon": (700, 980), "brecha": (600, 800), "oficial": (560, 760), "foto": (594, 850)}

LINTERNA = {"oficial": ((905, 1160), 90)}


# ---------------------------------------------------------------- sonidos
def _env(SR, secs): return np.arange(int(secs * SR)) / SR


def _lp(x, SR, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f > fc] = 0; return np.fft.irfft(X, len(x))


def _hp(x, SR, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f < fc] = 0; return np.fft.irfft(X, len(x))


def _fade(y, SR, a=0.2, b=0.3):
    t = np.arange(len(y)) / SR; L = len(y) / SR
    return y * np.clip(np.minimum(t / a, (L - t) / b), 0, 1)


def s_tono_gps(SR, rng, dur):
    """Aviso de navegación: dos notas limpias."""
    y = np.zeros(int(0.7 * SR))
    for t0, f in ((0.0, 880), (0.18, 1318)):
        t = _env(SR, 0.45); n = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) * np.minimum(1, t * 300)
        i = int(t0 * SR); y[i:i + len(t)] += 0.35 * n[:len(y) - i]
    return y


def s_intermitente(SR, rng, dur):
    y = np.zeros(int(dur * SR)); b = 0.0
    while b < dur - 0.1:
        for off, f in ((0.0, 1800), (0.4, 1500)):
            t = _env(SR, 0.04); c = np.sin(2 * np.pi * f * t) * np.exp(-t * 160) + _hp(rng.normal(0, 1, len(t)), SR, 2000) * np.exp(-t * 200) * 0.4
            i = int((b + off) * SR)
            if i + len(t) < len(y): y[i:i + len(t)] += 0.35 * c
        b += 0.8
    return y


def s_motor(SR, rng, dur):
    t = _env(SR, dur)
    f = 32 + 1.5 * np.sin(2 * np.pi * 0.2 * t)
    m = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR) + _lp(rng.normal(0, 1, len(t)), SR, 220) * 1.4
    return _fade(0.22 * m, SR, 0.3, 0.3)


def s_lluvia_carro(SR, rng, dur):
    """Lluvia sobre el techo del carro: siseo + gotas."""
    t = _env(SR, dur)
    y = _lp(_hp(rng.normal(0, 1, len(t)), SR, 400), SR, 6000) * 0.12
    for _ in range(int(dur * 60)):
        i = rng.integers(0, len(t) - 400); k = np.arange(300) / SR
        y[i:i + 300] += rng.uniform(0.05, 0.2) * np.sin(2 * np.pi * rng.uniform(1500, 4000) * k) * np.exp(-k * 300)
    return _fade(y, SR, 0.25, 0.25)


def s_puerta_carro(SR, rng, dur):
    t = _env(SR, 0.6)
    return 0.9 * (np.sin(2 * np.pi * (90 - 40 * t) * t) * np.exp(-t * 14) + _lp(rng.normal(0, 1, len(t)), SR, 900) * np.exp(-t * 30) * 1.5)


def s_grava(SR, rng, dur):
    t = _env(SR, dur)
    y = np.zeros(len(t))
    for _ in range(int(dur * 260)):
        i = rng.integers(0, len(t) - 200); k = np.arange(150) / SR
        y[i:i + 150] += rng.uniform(0.05, 0.25) * rng.normal(0, 1, 150) * np.exp(-k * 500)
    return _fade(_lp(y, SR, 3500) * 1.6, SR, 0.3, 0.3)


def s_estatica(SR, rng, dur):
    t = _env(SR, 0.9)
    am = (np.sin(2 * np.pi * 13 * t) > -0.3).astype(float)
    return _hp(rng.normal(0, 1, len(t)), SR, 1500) * am * np.exp(-t * 2.5) * 0.35


def s_llantas(SR, rng, dur):
    t = _env(SR, 1.3)
    f = 1100 + 250 * np.sin(2 * np.pi * 3 * t)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + _hp(rng.normal(0, 1, len(t)), SR, 1200) * 0.3
    return _fade(y * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t)), SR, 0.08, 0.4)


def s_clic_cinturon(SR, rng, dur):
    t = _env(SR, 0.3)
    c = np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 120) + np.sin(2 * np.pi * 1400 * t) * np.exp(-t * 60) * 0.6 + _hp(rng.normal(0, 1, len(t)), SR, 2500) * np.exp(-t * 150) * 0.6
    return 1.1 * c


def s_frenazo(SR, rng, dur):
    sk = s_llantas(SR, rng, dur)
    t = _env(SR, 0.5); golpe = np.sin(2 * np.pi * (70 - 30 * t) * t) * np.exp(-t * 10) * 0.8
    y = np.concatenate([sk, np.zeros(int(0.2 * SR))]); i = len(sk) - int(0.2 * SR)
    y[i:i + len(golpe)] += golpe[:len(y) - i]
    puerta = s_puerta_carro(SR, rng, dur) * 0.6
    y = np.concatenate([y, np.zeros(int(0.5 * SR))]); j = int(1.1 * SR); y[j:j + len(puerta)] += puerta
    return y


def s_pasos_monte(SR, rng, dur):
    y = np.zeros(int(dur * SR)); b = 0.2; k = 0
    while b < dur - 0.2:
        t = _env(SR, 0.2)
        p = _lp(rng.normal(0, 1, len(t)), SR, 1200) * np.exp(-t * 35) + np.sin(2 * np.pi * 80 * t) * np.exp(-t * 30)
        i = int(b * SR); g = 0.5 * math.exp(-b / (dur * 0.5)); L = min(len(t), len(y) - i)
        y[i:i + L] += g * p[:L]; b += 0.3; k += 1
    return y


def s_notificacion(SR, rng, dur):
    y = np.zeros(int(0.9 * SR))
    for t0, f in ((0.0, 1046), (0.12, 1568), (0.24, 2093)):
        t = _env(SR, 0.5); n = np.sin(2 * np.pi * f * t) * np.exp(-t * 8) * np.minimum(1, t * 300)
        i = int(t0 * SR); y[i:i + len(t)] += 0.3 * n[:len(y) - i]
    return y


SONIDOS = {"tono_gps": s_tono_gps, "intermitente": s_intermitente, "motor": s_motor, "lluvia_carro": s_lluvia_carro,
           "puerta_carro": s_puerta_carro, "grava": s_grava, "estatica": s_estatica, "llantas": s_llantas,
           "clic_cinturon": s_clic_cinturon, "frenazo": s_frenazo, "pasos_monte": s_pasos_monte, "notificacion": s_notificacion}
