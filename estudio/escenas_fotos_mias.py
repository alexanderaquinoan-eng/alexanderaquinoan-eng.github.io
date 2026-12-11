"""Escenas, animación y sonidos de "Fotos mías dormida" (módulo propio, ver README: "Módulo propio por historia").

Personajes fijos:
  Daniela (27): pelo CASTAÑO a los hombros CON FLECO; playera GRIS oversize con un SOL AMARILLO deslavado;
                lentes de armazón negro en la compu; liga NEGRA en la muñeca DERECHA; duerme de lado mirando a la ventana.
  La vecina:    silueta sin cara tras una cortina blanca, celular alzado, lámpara NARANJA detrás.
  El del clóset: nunca completo: dos ojos entre la ropa a altura de alguien agachado; al final, silueta alta e inmóvil.
Clóset: CORREDIZO de madera CLARA (distinto al de persianas de "No hagas ruido").
Look: fotos nocturnas con zoom, gris verdoso lavado, grano, reflejo diagonal del vidrio y el parteluz de la ventana.
Rojo solo en la hora (2:50) y en "dos ojos" (texto).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import escenas as S
from escenas import W2, H2, vgrad, glow, capa, rellenar, borde, mapa_luz, iluminar, font

PELO_D = (86, 58, 38)
PIEL_D = (176, 140, 118)
PLAYERA = (112, 112, 118)
SOL = (176, 150, 80)
MADERA = (176, 146, 104)
MADERA_O = (140, 112, 76)
NARANJA = (255, 150, 50)
RIM = (130, 160, 220)

_C = {}


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def a_rgba(img, mask):
    out = img.convert("RGBA"); out.putalpha(mask); return out


def capa_silueta(mask, color, luz=(1, -1), rim=RIM, k=8, fuerza=1.2, blur=3):
    im = Image.new("RGB", (W2, H2), color)
    im = borde(im, np.asarray(mask, np.float32) / 255, luz, rim, k, fuerza, blur)
    return a_rgba(im, mask)


def oscurecer(img, k):
    return Image.fromarray(np.clip(np.asarray(img, np.float32) * k, 0, 255).astype(np.uint8))


def foto_look(img, k=1.0):
    """Foto nocturna con zoom: gris verdoso lavado, negros levantados, un poco blanda."""
    a = np.asarray(img.filter(ImageFilter.GaussianBlur(1.6)), np.float32)
    g = a.mean(2, keepdims=True)
    g = (g * 1.35 + 16) * k
    out = np.concatenate([g * 0.86, g * 1.0, g * 0.9], 2)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


_GR = None


def grano(im, fuerza=1.0, tt=0.0):
    """Grano fuerte de foto nocturna (4 texturas precalculadas que se turnan)."""
    global _GR
    if _GR is None:
        r = np.random.default_rng(5)
        _GR = [np.clip(r.normal(0, 14, (H2, W2)), -40, 40).astype(np.int16) for _ in range(4)]
    a = np.asarray(im, np.int16) + (_GR[int(tt * 15) % 4] * fuerza).astype(np.int16)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------- Daniela ----------------
def sol(d, x, y, r, col=SOL):
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=max(3, int(r * 0.22)))
    for k in range(8):
        a = k * math.pi / 4
        d.line([(x + r * 1.35 * math.cos(a), y + r * 1.35 * math.sin(a)), (x + r * 1.8 * math.cos(a), y + r * 1.8 * math.sin(a))], fill=col, width=max(3, int(r * 0.18)))


def daniela_dormida(img, hx, hy, s=1.0):
    """Acostada de lado mirando a la ventana (a cámara), ojos cerrados. Cobija sobre el cuerpo."""
    S_ = lambda v: v * s
    d = ImageDraw.Draw(img)
    d.ellipse([hx - S_(190), hy - S_(70), hx + S_(190), hy + S_(110)], fill=(150, 150, 160))      # almohada
    d.ellipse([hx - S_(150), hy - S_(120), hx + S_(120), hy + S_(90)], fill=PELO_D)              # pelo en la almohada
    d.ellipse([hx - S_(80), hy - S_(70), hx + S_(70), hy + S_(85)], fill=PIEL_D)                 # cara
    d.chord([hx - S_(88), hy - S_(90), hx + S_(78), hy + S_(20)], 180, 360, fill=PELO_D)         # fleco
    d.polygon([(hx - S_(88), hy - S_(35)), (hx + S_(78), hy - S_(35)), (hx + S_(70), hy - S_(10)), (hx - S_(80), hy - S_(10))], fill=PELO_D)
    for sd in (-1, 1):
        ex, ey = hx + sd * S_(30), hy + S_(12)
        d.arc([ex - S_(20), ey - S_(8), ex + S_(20), ey + S_(8)], 15, 165, fill=(50, 34, 28), width=max(2, int(S_(5))))
    d.line([(hx - S_(14), hy + S_(52)), (hx + S_(14), hy + S_(52))], fill=(110, 70, 66), width=max(2, int(S_(5))))
    # hombro con la playera gris y la mano bajo la almohada
    d.ellipse([hx + S_(40), hy + S_(40), hx + S_(260), hy + S_(200)], fill=PLAYERA)
    d.ellipse([hx - S_(60), hy + S_(90), hx + S_(40), hy + S_(150)], fill=PIEL_D)
    d.line([(hx - S_(10), hy + S_(95)), (hx - S_(4), hy + S_(150))], fill=(20, 20, 22), width=max(3, int(S_(8))))   # liga negra


def _closet(d, x0, y0, x1, y1, ab, ropa=True):
    """Clóset corredizo de madera clara. ab = ancho de la abertura (px) entre las dos hojas."""
    mid = (x0 + x1) // 2
    d.rectangle([x0 - 18, y0 - 18, x1 + 18, y1], fill=(120, 100, 74))    # marco
    d.rectangle([x0, y0, x1, y1], fill=(8, 8, 10))                          # interior oscuro
    if ropa:   # ropa colgada apenas visible dentro
        d.line([(x0, y0 + 60), (x1, y0 + 60)], fill=(30, 30, 32), width=6)
        rr = random.Random(2)
        for k in range(9):
            x = x0 + 30 + k * (x1 - x0 - 60) / 8
            w = rr.uniform(50, 80)
            d.polygon([(x - 18, y0 + 70), (x + 18, y0 + 70), (x + w, y0 + 140), (x + w * 0.9, y0 + rr.uniform(420, 560)), (x - w * 0.9, y0 + rr.uniform(420, 560)), (x - w, y0 + 140)],
                      fill=(18 + k % 3 * 4, 18 + k % 3 * 4, 22))
    # hoja izquierda (fija) y derecha (se desliza a la derecha, se mete en el muro)
    def hoja(a, b):
        a, b = max(a, x0), min(b, x1)
        if b <= a: return
        d.rectangle([a, y0, b, y1], fill=MADERA)
        for k in range(int(a) + 14, int(b), 26):
            d.line([(k, y0), (k + 6, y1)], fill=MADERA_O, width=2)
        d.rectangle([a, y0, b, y1], outline=(110, 90, 64), width=6)
    hoja(x0, mid + 6)
    hoja(mid + ab, x1 + ab)
    d.rounded_rectangle([mid - 40, (y0 + y1) // 2 - 70, mid - 22, (y0 + y1) // 2 + 70], 8, fill=(90, 72, 50))   # jaladera


CL = (600, 230, 1150, 1010)   # clóset en el cuarto (coordenadas del lienzo)
GAP_MAX = 280


def ab_de(n):
    """Ancho de la rendija en la foto n (0 = cerrada; 20 = la última; 21+ = abierto del todo)."""
    if n >= 21: return GAP_MAX
    return int(4 + 9.5 * n)


def cuarto(n=1, ahora=False, dormida=True, figura=False, ojos=False):
    """El cuarto de Daniela visto desde la ventana de enfrente (antes del look de foto)."""
    k = ("cuarto", n, ahora, dormida, figura, ojos)
    if k in _C: return _C[k]
    img = vgrad(W2, H2, (40, 42, 50), (28, 29, 34))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = CL
    _closet(d, x0, y0, x1, y1, ab_de(n))
    if figura:   # silueta alta e inmóvil dentro del clóset abierto (más alta que el hueco: se encorva)
        fx = (x0 + x1) // 2 + ab_de(n) // 2 + 30
        mid = (x0 + x1) // 2
        d.rectangle([mid + 6, y0, mid + ab_de(n), y1], fill=(62, 62, 68))
        for k in range(4):
            d.polygon([(mid + 20 + k * 70, y0 + 70), (mid + 60 + k * 70, y0 + 70), (mid + 80 + k * 70, y0 + 480), (mid + k * 70, y0 + 480)], fill=(48, 48, 54))
        d.ellipse([fx - 60, y0 + 10, fx + 60, y0 + 150], fill=(4, 4, 5))
        d.polygon([(fx - 120, y0 + 140), (fx + 110, y0 + 130), (fx + 140, y1), (fx - 140, y1)], fill=(4, 4, 5))
        d.polygon([(fx - 120, y0 + 160), (fx - 160, y0 + 520), (fx - 130, y0 + 530), (fx - 100, y0 + 200)], fill=(4, 4, 5))
    if ojos:
        mid = (x0 + x1) // 2
        for sd in (-1, 1):
            d.ellipse([mid + 40 + sd * 16 - 6, y0 + 520 - 3, mid + 40 + sd * 16 + 6, y0 + 520 + 3], fill=(150, 150, 140))
    # buró y lámpara apagada, piso
    d.rectangle([0, 1010, W2, H2], fill=(30, 30, 34))
    d.rectangle([40, 620, 220, 1010], fill=(46, 42, 40))
    # escritorio con laptop (a la izquierda, contra la pared lateral)
    if ahora:
        d.rectangle([0, 800, 470, 840], fill=(60, 54, 48))
        d.rectangle([20, 840, 60, 1200], fill=(40, 36, 32)); d.rectangle([420, 840, 450, 1200], fill=(40, 36, 32))
    # cama
    d.rectangle([60, 860, 1130, 1160], fill=(56, 56, 62))
    d.rectangle([60, 1160, 1130, 1220], fill=(36, 34, 36))
    if dormida:
        d.polygon([(420, 960), (600, 860), (800, 840), (1000, 860), (1130, 900), (1130, 1160), (380, 1160)], fill=(84, 86, 96))   # cobija
        for k in range(5):
            d.arc([380 + k * 140, 840, 560 + k * 140, 1000], 200, 330, fill=(66, 68, 78), width=5)
        daniela_dormida(img, 330, 840, 1.6)
    else:
        d.polygon([(400, 930), (700, 880), (1000, 900), (1130, 940), (1130, 1160), (380, 1160)], fill=(84, 86, 96))   # cobija aventada
        d.ellipse([140, 830, 500, 960], fill=(150, 150, 160))
    if ahora:   # Daniela sentada de espaldas, mirando la laptop (contra la pared izquierda)
        parts = []
        b = capa(parts, PLAYERA)
        b.polygon([(160, 900), (420, 880), (470, 1150), (130, 1170)], fill=255)
        h = capa(parts, PELO_D)
        h.ellipse([200, 690, 390, 900], fill=255)
        h.polygon([(205, 800), (390, 800), (400, 930), (195, 930)], fill=255)
        img, u = rellenar(img, parts)
        d = ImageDraw.Draw(img)
        d.polygon([(40, 690), (150, 680), (170, 800), (60, 810)], fill=(20, 22, 26))   # tapa de la laptop
        lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).polygon([(40, 690), (150, 680), (170, 800), (60, 810)], fill=(170, 200, 230))
        img = glow(img, lay, 70, 0.7)
    img = iluminar(img, mapa_luz(0.5, [(560, 760, 700, 700, 0.75)]))
    _C[k] = img
    return img


def capa_vidrio(reflejo=True, fuerte=1.0):
    """Primer plano de la foto: parteluz/marco de la ventana (por donde tomaron la foto) y el reflejo diagonal."""
    k = ("vidrio", reflejo, fuerte)
    if k in _C: return _C[k]
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.rectangle([0, 0, 92, H2], fill=255)
    md.rectangle([0, 0, W2, 70], fill=255)
    cap = capa_silueta(m, (14, 16, 16), (1, 1), (90, 100, 96), 8, 0.9)
    if reflejo:
        rf = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); rd = ImageDraw.Draw(rf)
        rd.polygon([(600, 0), (760, 0), (130, H2), (-30, H2)], fill=(200, 215, 210, int(34 * fuerte)))
        rd.polygon([(820, 0), (860, 0), (260, H2), (220, H2)], fill=(200, 215, 210, int(22 * fuerte)))
        rf = rf.filter(ImageFilter.GaussianBlur(18))
        cap = Image.alpha_composite(rf, cap)
    _C[k] = cap
    return cap


# =====================================================================
#  Escenas
# =====================================================================
def foto_dormida(arg=""):
    n = int(arg or 1)
    img = foto_look(cuarto(n))
    return img, dict(capas=[(capa_vidrio(), 0.7)])


def _cel(x0, y0, x1, y1):
    lay = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(10, 10, 12, 255), outline=(52, 54, 62, 255), width=5)
    pant = vgrad(x1 - x0 - 40, y1 - y0 - 40, (24, 34, 58), (10, 12, 22))
    lay.paste(pant, (x0 + 20, y0 + 20))
    return lay


CEL_F = (250, 300, 940, 1640)


def _tarjeta(numero, linea, hora, miniatura=True, gris=False):
    w, h = 610, 170
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 34, fill=(70, 74, 86, 235) if gris else (225, 228, 236, 240))
    tc = (240, 240, 245) if gris else (20, 22, 28)
    d.text((26, 26), numero, font=font("DejaVuSans-Bold.ttf", 34), fill=tc)
    d.text((26, 90), linea, font=font("DejaVuSans.ttf", 32), fill=tc)
    d.text((w - 24, 30), hora, font=font("DejaVuSans.ttf", 28), fill=(120, 124, 134), anchor="ra")
    if miniatura:
        th = foto_look(cuarto(1)).crop((80, 300, 1150, 1180)).resize((120, 98))
        im.paste(th, (w - 146, 64))
    return im


def notif(arg=""):
    """Pantalla bloqueada del celular, en la mano (liga negra en la muñeca derecha)."""
    estado = arg or "250"
    bg = oscurecer(foto_look(cuarto(1)).filter(ImageFilter.GaussianBlur(24)), 0.35)
    img = bg.copy()
    x0, y0, x1, y1 = CEL_F
    ph = _cel(x0, y0, x1, y1); d = ImageDraw.Draw(ph)
    hora = {"250": "2:50", "mira": "2:50", "bloqueado": "2:50", "nueva": "2:50"}[estado]
    d.text(((x0 + x1) // 2, y0 + 110), "martes 14", font=font("DejaVuSans.ttf", 36), fill=(200, 210, 230), anchor="mm")
    d.text(((x0 + x1) // 2, y0 + 220), hora, font=font("DejaVuSans-Bold.ttf", 150), fill=(235, 30, 30) if estado == "250" else (230, 235, 245), anchor="mm")
    img.paste(ph, (0, 0), ph)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(24, 32, 52))
    img = glow(img, lay, 130, 1.0)
    # mano derecha con la liga negra
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.polygon([(560, 1560), (880, 1500), (960, 1760), (900, H2 + 40), (520, H2 + 40)], fill=255)
    md.rounded_rectangle([890, 1080, 1010, 1460], 50, fill=255)
    md.rounded_rectangle([190, 1250, 290, 1560], 45, fill=255)
    mano = iluminar(Image.new("RGB", (W2, H2), PIEL_D), mapa_luz(0.12, [(600, 1200, 500, 500, 0.3)]))
    mano = borde(mano, np.asarray(m, np.float32) / 255, (0, -1), (150, 170, 220), 7, 1.0, 3)
    ImageDraw.Draw(mano).line([(600, 1800), (860, 1750)], fill=(12, 12, 14), width=16)
    cards = []
    if estado in ("250", "mira"):
        cards.append((_tarjeta("+52 ••• •• •• 17", "Foto", "2:50"), 0.0))
    if estado == "mira":
        b = Image.new("RGBA", (420, 120), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
        bd.rounded_rectangle([0, 0, 419, 119], 36, fill=(225, 228, 236, 240))
        bd.text((40, 60), "Mira bien.", font=font("DejaVuSans-Bold.ttf", 50), fill=(20, 22, 28), anchor="lm")
        cards.append((b, -1.0))
    if estado == "bloqueado":
        cards.append((_tarjeta("Contacto bloqueado", "+52 ••• •• •• 17", "", miniatura=False, gris=True), 0.0))
        cards.append((_tarjeta("+52 ••• •• •• 08", "Foto", "2:50"), 1.6))
    if estado == "nueva":
        cards.append((_tarjeta("+52 ••• •• •• 31", "Foto nueva", "ahora"), 0.15))
    return img, dict(capas=[(a_rgba(mano, m), 0.35)], cards=cards, estado=estado)


def camara_entrada(arg=""):
    """Cámara de seguridad de la entrada: pasillo vacío, la chapa nueva brillando."""
    img = vgrad(W2, H2, (36, 36, 36), (20, 20, 20))
    d = ImageDraw.Draw(img)
    vx, vy = 594, 900
    d.polygon([(0, 0), (vx - 180, vy - 320), (vx - 180, vy + 330), (0, H2)], fill=(44, 44, 44))
    d.polygon([(W2, 0), (vx + 180, vy - 320), (vx + 180, vy + 330), (W2, H2)], fill=(30, 30, 30))
    d.polygon([(0, H2), (vx - 180, vy + 330), (vx + 180, vy + 330), (W2, H2)], fill=(52, 52, 52))
    for k in range(6):
        y = vy + 330 + (k + 1) ** 2 * 22
        d.line([(0, y), (W2, y)], fill=(44, 44, 44), width=3)
    # la puerta del depa, de frente, con la chapa nueva
    d.rectangle([vx - 150, vy - 300, vx + 150, vy + 330], fill=(70, 70, 70))
    d.rectangle([vx - 150, vy - 300, vx + 150, vy + 330], outline=(30, 30, 30), width=10)
    d.text((vx, vy - 220), "303", font=font("DejaVuSans-Bold.ttf", 44), fill=(150, 150, 150), anchor="mm")
    d.rounded_rectangle([vx + 80, vy - 10, vx + 125, vy + 80], 10, fill=(190, 190, 185))
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([vx + 88, vy, vx + 117, vy + 29], fill=(220, 220, 210))
    img = glow(img, lay, 18, 1.4)
    # luz de pasillo arriba (única luz)
    img = iluminar(img, mapa_luz(0.55, [(vx, vy - 300, 500, 500, 0.7)]))
    # ojo de pez: aplasta los bordes
    a = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    r = np.sqrt(((xx - W2 / 2) / (W2 / 2)) ** 2 + ((yy - H2 / 2) / (H2 / 2)) ** 2)
    a *= np.clip(1.15 - 0.55 * r ** 2, 0.2, 1)[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    return img, dict()


def daniela_perfil(img, hx, hy, s=1.0):
    """Daniela de perfil mirando a la derecha (pelo castaño a los hombros con fleco, playera gris con sol)."""
    S_ = lambda v: v * s
    parts = []
    b = capa(parts, PLAYERA)
    b.polygon([(hx - S_(190), hy + S_(170)), (hx + S_(70), hy + S_(160)), (hx + S_(150), hy + S_(300)), (hx + S_(180), H2), (hx - S_(260), H2)], fill=255)
    br = capa(parts, PLAYERA)
    br.polygon([(hx + S_(30), hy + S_(210)), (hx + S_(110), hy + S_(300)), (hx + S_(220), hy + S_(130)), (hx + S_(180), hy + S_(80)), (hx + S_(100), hy + S_(190))], fill=255)   # brazo que acerca la manga
    p = capa(parts, PELO_D)
    p.ellipse([hx - S_(120), hy - S_(130), hx + S_(90), hy + S_(110)], fill=255)
    p.polygon([(hx - S_(120), hy - S_(20)), (hx + S_(10), hy), (hx + S_(0), hy + S_(190)), (hx - S_(150), hy + S_(200))], fill=255)
    f = capa(parts, PIEL_D)
    f.polygon([(hx + S_(20), hy - S_(110)), (hx + S_(80), hy - S_(70)), (hx + S_(96), hy - S_(10)), (hx + S_(126), hy + S_(30)), (hx + S_(98), hy + S_(46)),
               (hx + S_(104), hy + S_(70)), (hx + S_(90), hy + S_(110)), (hx + S_(50), hy + S_(130)), (hx + S_(40), hy + S_(190)), (hx - S_(20), hy + S_(190)), (hx - S_(10), hy - S_(40))], fill=255)
    m = capa(parts, PIEL_D)
    m.ellipse([hx + S_(150), hy + S_(40), hx + S_(225), hy + S_(120)], fill=255)
    fl = capa(parts, PELO_D)
    fl.polygon([(hx - S_(40), hy - S_(130)), (hx + S_(70), hy - S_(100)), (hx + S_(92), hy - S_(30)), (hx + S_(30), hy - S_(40)), (hx - S_(30), hy - S_(60))], fill=255)   # fleco
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.line([(hx + S_(48), hy - S_(8)), (hx + S_(80), hy - S_(14))], fill=(40, 28, 24), width=max(3, int(S_(7))))   # ojo entrecerrado, extrañado
    d.line([(hx + S_(40), hy - S_(40)), (hx + S_(84), hy - S_(30))], fill=(60, 40, 28), width=max(3, int(S_(7))))   # ceja fruncida
    d.line([(hx + S_(80), hy + S_(86)), (hx + S_(96), hy + S_(84))], fill=(110, 70, 66), width=max(2, int(S_(5))))
    sol(d, hx - S_(30), hy + S_(420), S_(46))
    d.line([(hx + S_(170), hy + S_(118)), (hx + S_(200), hy + S_(140))], fill=(14, 14, 16), width=max(4, int(S_(12))))   # liga negra (muñeca derecha)
    return img, u


def closet_olor(arg=""):
    img = vgrad(W2, H2, (14, 14, 18), (8, 8, 10))
    d = ImageDraw.Draw(img)
    # interior del clóset a la derecha: barra y ropa colgada en sombra
    d.rectangle([560, 200, W2, 1700], fill=(10, 10, 12))
    d.line([(560, 360), (W2, 360)], fill=(60, 60, 64), width=10)
    rr = random.Random(7)
    for k in range(7):
        x = 640 + k * 85
        d.line([(x, 360), (x, 330)], fill=(90, 90, 96), width=4); d.arc([x - 16, 320, x + 16, 350], 180, 360, fill=(90, 90, 96), width=4)
        w = rr.uniform(60, 90)
        d.polygon([(x - 30, 370), (x + 30, 370), (x + w, 440), (x + w * 0.9, rr.uniform(1100, 1300)), (x - w * 0.9, rr.uniform(1100, 1300)), (x - w, 440)],
                  fill=(26 + k % 3 * 6, 26 + k % 3 * 6, 32))
    # la sudadera que huele (capucha y manga hacia ella)
    d.polygon([(600, 380), (700, 380), (760, 460), (760, 1150), (560, 1150), (560, 460)], fill=(58, 62, 74))
    d.ellipse([590, 330, 710, 430], fill=(58, 62, 74))
    d.line([(580, 520), (560, 700), (540, 820)], fill=(58, 62, 74), width=70, joint="curve")   # manga de la sudadera hasta su nariz
    img, u = daniela_perfil(img, 400, 760, 1.0)
    d = ImageDraw.Draw(img)
    d.line([(650, 520), (640, 680), (598, 805)], fill=(58, 62, 74), width=64, joint="curve")   # manga de la sudadera hasta su nariz
    d.ellipse([550, 800, 625, 880], fill=PIEL_D)                                                # su mano sosteniéndola
    # luz cálida de la lámpara de buró, a la izquierda (única luz)
    mp = mapa_luz(0.22, [(180, 560, 520, 620, 1.0)])
    img = iluminar(img, mp)
    img = borde(img, u, (-1, -1), (230, 190, 140), 8, 1.1, 3)
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).ellipse([140, 520, 220, 600], fill=(255, 200, 140))
    img = glow(ImageChops.add(img, lay), lay, 90, 1.0)
    # primer plano: la hoja corrediza de madera clara a medio abrir
    m = Image.new("L", (W2, H2), 0); ImageDraw.Draw(m).rectangle([930, 150, W2 + 80, H2], fill=255)
    hoja = Image.new("RGB", (W2, H2), MADERA); hd = ImageDraw.Draw(hoja)
    for k in range(940, W2 + 80, 26): hd.line([(k, 0), (k + 6, H2)], fill=MADERA_O, width=2)
    hd.rounded_rectangle([960, 980, 980, 1140], 8, fill=(100, 80, 56))
    hoja = iluminar(hoja, mapa_luz(0.12, [(400, 600, 700, 700, 0.35)]))
    hoja = borde(hoja, np.asarray(m, np.float32) / 255, (-1, 0), (230, 190, 140), 8, 0.9, 3)
    return img, dict(capas=[(a_rgba(hoja, m), 0.6)])


LAP = (90, 360, 1100, 1000)


def laptop_foto(arg=""):
    """Por encima del hombro: la foto abierta en grande en la laptop."""
    img = vgrad(W2, H2, (6, 6, 9), (3, 3, 5))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = LAP
    d.rounded_rectangle([x0 - 26, y0 - 26, x1 + 26, y1 + 40], 24, fill=(18, 18, 22))
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(60, 70, 80))
    img = glow(img, lay, 140, 1.0)
    d = ImageDraw.Draw(img)
    d.polygon([(x0 - 120, y1 + 40), (x1 + 120, y1 + 40), (x1 + 260, y1 + 400), (x0 - 260, y1 + 400)], fill=(26, 26, 30))   # base y teclado
    for k in range(5):
        d.line([(x0 - 100 - k * 30, y1 + 80 + k * 60), (x1 + 100 + k * 30, y1 + 80 + k * 60)], fill=(16, 16, 20), width=4)
    # Daniela por encima del hombro (capa): nuca con pelo castaño, armazón negro de los lentes
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.ellipse([-160, 1300, 420, 1900], fill=255)
    md.polygon([(-200, 1700), (620, 1640), (760, H2 + 50), (-200, H2 + 50)], fill=255)
    cap = Image.new("RGB", (W2, H2), PELO_D); cd = ImageDraw.Draw(cap)
    cd.polygon([(-200, 1720), (620, 1660), (760, H2 + 50), (-200, H2 + 50)], fill=PLAYERA)
    cd.line([(330, 1500), (470, 1450)], fill=(5, 5, 6), width=12)   # patita de los lentes
    cap = iluminar(cap, mapa_luz(0.18, [(600, 700, 700, 900, 0.5)]))
    cap = borde(cap, np.asarray(m, np.float32) / 255, (1, -1), (170, 190, 220), 9, 1.2, 3)
    return img, dict(capas=[(a_rgba(cap, m), 0.6)], modo=arg)


def _foto_en_pantalla(zoom=1.0, cx=None, cy=None, n=6, marcas=0.0):
    """La foto dentro del área de la pantalla; zoom hacia (cx, cy) del lienzo de la foto."""
    x0, y0, x1, y1 = LAP
    w, h = x1 - x0, y1 - y0
    k = ("fpan", n)
    if k not in _C:
        f = foto_look(cuarto(n))
        f = oscurecer(f, 0.72).convert("RGBA")
        ov = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.polygon([(560, 0), (700, 0), (90, H2), (-50, H2)], fill=(235, 245, 240, 120))     # reflejo diagonal del vidrio
        od.polygon([(760, 0), (800, 0), (200, H2), (160, H2)], fill=(235, 245, 240, 80))
        ov = ov.filter(ImageFilter.GaussianBlur(6))
        od = ImageDraw.Draw(ov)
        od.rectangle([0, 0, 150, H2], fill=(10, 12, 12, 255))                                 # el marco de la ventana
        od.rectangle([150, 0, 162, H2], fill=(150, 165, 160, 255))
        f = Image.alpha_composite(f, ov).convert("RGB")
        _C[k] = f
    f = _C[k]
    cx = 594 if cx is None else cx; cy = 760 if cy is None else cy
    cw = 1188 / zoom; ch = cw * h / w
    cx = min(max(cx, cw / 2), W2 - cw / 2); cy = min(max(cy, ch / 2), H2 - ch / 2)
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return f.resize((w, h), Image.BILINEAR, box=box)


def ventana_enfrente(arg=""):
    """Desde la ventana de Daniela: el edificio de enfrente y la única ventana encendida (lámpara naranja)."""
    img = vgrad(W2, H2, (8, 10, 18), (14, 15, 22))
    d = ImageDraw.Draw(img)
    d.rectangle([40, 120, 1150, H2], fill=(20, 21, 28))    # fachada
    for fy in range(180, 1800, 330):
        for fx in range(110, 1100, 350):
            d.rectangle([fx, fy, fx + 230, fy + 240], fill=(9, 10, 15))
            d.line([(fx + 115, fy), (fx + 115, fy + 240)], fill=(26, 27, 34), width=8)
    d.rectangle([40, 1500, 1150, 1530], fill=(30, 31, 38))
    # la ventana de la vecina (la única encendida)
    wx0, wy0, wx1, wy1 = 410, 510, 780, 1020
    d.rectangle([wx0 - 20, wy0 - 20, wx1 + 20, wy1 + 20], fill=(30, 28, 30))
    lay = Image.new("RGB", (W2, H2), 0); ld = ImageDraw.Draw(lay)
    ld.rectangle([wx0, wy0, wx1, wy1], fill=(150, 80, 26))
    ld.ellipse([660, 720, 740, 800], fill=(255, 190, 110))      # lámpara naranja detrás
    img = ImageChops.add(img, lay)
    img = glow(img, lay, 80, 1.2)
    d = ImageDraw.Draw(img)
    d.line([(700, 800), (700, 1000)], fill=(40, 22, 10), width=8)
    # silueta sin cara con el celular alzado
    sx = 540
    d.ellipse([sx - 55, 650, sx + 55, 780], fill=(12, 8, 6))
    d.polygon([(sx - 120, 800), (sx + 110, 790), (sx + 150, wy1), (sx - 150, wy1)], fill=(12, 8, 6))
    d.polygon([(sx + 60, 800), (sx + 100, 790), (sx + 120, 700), (sx + 90, 690)], fill=(12, 8, 6))   # brazo alzado
    d.rectangle([sx + 80, 640, sx + 130, 715], fill=(12, 8, 6))                                       # celular
    d.rectangle([sx + 88, 648, sx + 122, 707], fill=(200, 220, 255))                                  # pantalla del celular
    img = iluminar(img, mapa_luz(0.75, [(595, 760, 400, 400, 0.5)]))
    # cortina blanca (se anima): base sin cortina, la cortina va aparte
    cort = Image.new("RGBA", (wx1 - wx0, wy1 - wy0), (0, 0, 0, 0)); cd = ImageDraw.Draw(cort)
    cd.rectangle([0, 0, cort.width, cort.height], fill=(225, 200, 170, 215))
    for k in range(0, cort.width, 34):
        cd.line([(k, 0), (k + 8, cort.height)], fill=(190, 150, 110, 230), width=6)
    # primer plano: el marco de la ventana de Daniela y su cortina
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.rectangle([0, 0, 120, H2], fill=255); md.rectangle([0, 1560, W2, H2], fill=255); md.rectangle([1090, 0, W2, H2], fill=255)
    md.polygon([(120, 0), (300, 0), (240, 1560), (120, 1560)], fill=200)
    return img, dict(capas=[(capa_silueta(m, (6, 6, 10), (1, -1), (120, 140, 190), 8, 1.0), 0.8)], cortina=cort, win=(wx0, wy0, wx1, wy1))


GRID = (60, 500, 1128, 1060)


def laptop_grid(arg=""):
    """La pantalla con las 21 fotos, casi idénticas, una junto a otra."""
    img = vgrad(W2, H2, (6, 6, 9), (3, 3, 5))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = GRID
    d.rounded_rectangle([x0 - 30, y0 - 90, x1 + 30, y1 + 50], 24, fill=(18, 18, 22))
    d.rectangle([x0, y0 - 60, x1, y1 + 20], fill=(30, 32, 36))
    d.text((x0 + 20, y0 - 30), "Fotos (21)", font=font("DejaVuSans-Bold.ttf", 30), fill=(200, 205, 210), anchor="lm")
    tw, th = (x1 - x0 - 8 * 8) // 7, 160
    pos = []
    for i in range(21):
        c, r = i % 7, i // 7
        tx, ty = x0 + 8 + c * (tw + 8), y0 + 10 + r * (th + 12)
        t = foto_look(cuarto(i)).crop((80, 220, 1160, 1220)).resize((tw, th))
        img.paste(t, (tx, ty))
        pos.append((tx, ty, tw, th))
    lay = Image.new("RGB", (W2, H2), 0); ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(50, 58, 66))
    img = glow(img, lay, 150, 0.8)
    d = ImageDraw.Draw(img)
    d.polygon([(x0 - 150, y1 + 50), (x1 + 150, y1 + 50), (x1 + 280, y1 + 400), (x0 - 280, y1 + 400)], fill=(26, 26, 30))
    return img, dict(pos=pos)


def foto_closet(arg=""):
    """Macro de la esquina del clóset en las fotos (la rendija se abre foto a foto)."""
    return foto_look(cuarto(0)), dict(modo=arg or "0")


def _macro(n):
    k = ("macro", n)
    if k not in _C:
        f = foto_look(cuarto(n))
        f = Image.alpha_composite(f.convert("RGBA"), capa_vidrio()).convert("RGB")
        # zoom a la rendija: recorte alrededor de la unión de las hojas
        cx, cy = (CL[0] + CL[2]) // 2 + 60, 640
        w = 520; h = int(w * H2 / W2)
        _C[k] = f.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)).resize((W2, H2), Image.BICUBIC)
    return _C[k]


def ojos_ropa(arg=""):
    """Macro de la última foto: entre la ropa colgada, dos ojos a la altura de alguien agachado."""
    img = vgrad(W2, H2, (10, 10, 12), (6, 6, 8))
    d = ImageDraw.Draw(img)
    rr = random.Random(11)
    d.line([(0, 260), (W2, 260)], fill=(50, 50, 54), width=12)
    for k in range(9):
        x = -40 + k * 150
        w = rr.uniform(90, 130)
        d.polygon([(x - 40, 270), (x + 40, 270), (x + w, 380), (x + w * 0.85, rr.uniform(1500, 1800)), (x - w * 0.85, rr.uniform(1500, 1800)), (x - w, 380)],
                  fill=(22 + k % 3 * 6, 22 + k % 3 * 6, 26))
    # el hueco entre la ropa, más oscuro, con los ojos (se dibujan en la animación)
    hueco = Image.new("L", (W2, H2), 0); ImageDraw.Draw(hueco).polygon([(500, 560), (700, 560), (760, 1150), (440, 1150)], fill=255)
    img = Image.composite(Image.new("RGB", (W2, H2), (4, 4, 5)), img, hueco.filter(ImageFilter.GaussianBlur(30)))
    img = iluminar(img, mapa_luz(0.6, [(600, 800, 500, 600, 0.5)]))
    # primer plano: dos prendas desenfocadas, una a cada lado
    m = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(m)
    md.polygon([(0, 200), (330, 220), (430, 600), (390, H2), (0, H2)], fill=255)
    md.polygon([(W2, 240), (880, 250), (780, 700), (830, H2), (W2, H2)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(10))
    cap = capa_silueta(m, (16, 16, 20), (0, -1), (90, 100, 96), 10, 0.6, 6)
    return foto_look(img, 0.9), dict(capas=[(cap, 0.55)], modo=arg)


OJOS_R = ((570, 830), (632, 830))


def foto_ahora(arg=""):
    img = foto_look(cuarto(21, ahora=True, dormida=False, figura=True))
    return img, dict(capas=[(capa_vidrio(), 0.7)])


def cara_pantalla(arg=""):
    """Primer plano de Daniela congelada, iluminada por la pantalla. Detrás, algo se mueve (en el fondo desenfocado)."""
    # fondo: el cuarto oscuro con el clóset abierto, ya desenfocado
    bg = cuarto(21, ahora=False, dormida=False)
    bg = oscurecer(bg, 0.45).filter(ImageFilter.GaussianBlur(10))
    # cara (capa nítida)
    hx, hy = 520, 800
    parts = []
    b = capa(parts, PLAYERA)
    b.polygon([(hx - 330, hy + 300), (hx + 330, hy + 300), (hx + 430, H2), (hx - 430, H2)], fill=255)
    b.ellipse([hx - 340, hy + 230, hx + 340, hy + 460], fill=255)
    p = capa(parts, PELO_D)
    p.ellipse([hx - 230, hy - 270, hx + 230, hy + 170], fill=255)
    p.rectangle([hx - 240, hy - 60, hx + 240, hy + 290], fill=255)
    f = capa(parts, PIEL_D)
    f.rectangle([hx - 70, hy + 150, hx + 70, hy + 320], fill=255)
    f.ellipse([hx - 170, hy - 200, hx + 170, hy + 230], fill=255)
    fl = capa(parts, PELO_D)
    fl.chord([hx - 190, hy - 280, hx + 190, hy - 10], 180, 360, fill=255)
    fl.polygon([(hx - 180, hy - 150), (hx + 180, hy - 150), (hx + 170, hy - 70), (hx - 170, hy - 70)], fill=255)
    cap = Image.new("RGB", (W2, H2), (0, 0, 0))
    cap, u = rellenar(cap, parts)
    d = ImageDraw.Draw(cap)
    sol(d, hx, hy + 520, 70)
    for sd in (-1, 1):   # ojos muy abiertos, iris chico
        ex, ey = hx + sd * 70, hy - 10
        d.ellipse([ex - 50, ey - 34, ex + 50, ey + 34], fill=(225, 228, 236))
        d.ellipse([ex - 15, ey - 15, ex + 15, ey + 15], fill=(60, 40, 26))
        d.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=(5, 5, 6))
        d.arc([ex - 52, ey - 60, ex + 52, ey - 20], 200, 340, fill=(60, 40, 28), width=10)
        # lentes de armazón negro con el reflejo de la pantalla
        d.rounded_rectangle([ex - 72, ey - 52, ex + 72, ey + 50], 26, outline=(8, 8, 10), width=11)
        d.line([(ex - 50, ey + 30), (ex - 10, ey - 36)], fill=(200, 220, 245), width=5)
    d.line([(hx - 2, hy - 18), (hx + 2, hy - 18)], fill=(8, 8, 10), width=10)
    d.line([(hx, hy + 40), (hx - 14, hy + 100), (hx + 10, hy + 106)], fill=(130, 96, 84), width=5)
    d.ellipse([hx - 26, hy + 140, hx + 26, hy + 170], fill=(80, 40, 40))   # boca entreabierta
    cap = iluminar(cap, mapa_luz(0.12, [(hx, hy + 300, 460, 700, 1.0)]))   # la luz viene de abajo: la pantalla
    cap = borde(cap, u, (0, 1), (170, 200, 240), 7, 1.0, 3)
    m = Image.fromarray((u * 255).astype(np.uint8))
    return bg, dict(capas=[(a_rgba(cap, m), 0.3)])


ESCENAS = {"foto_dormida": foto_dormida, "notif": notif, "camara_entrada": camara_entrada, "closet_olor": closet_olor,
           "laptop_foto": laptop_foto, "ventana_enfrente": ventana_enfrente, "laptop_grid": laptop_grid, "foto_closet": foto_closet,
           "ojos_ropa": ojos_ropa, "foto_ahora": foto_ahora, "cara_pantalla": cara_pantalla}

FOCO = {"foto_dormida": (700, 700), "notif": (594, 820), "camara_entrada": (594, 900), "closet_olor": (500, 740),
        "laptop_foto": (520, 680), "ventana_enfrente": (594, 770), "laptop_grid": (594, 760), "foto_closet": (594, 760),
        "ojos_ropa": (601, 830), "foto_ahora": (880, 600), "cara_pantalla": (520, 790)}


# =====================================================================
#  Animación
# =====================================================================
def clics(dur):
    """Instantes de los 21 obturadores de foto_closet:anima (mismo cálculo en imagen y sonido)."""
    return [0.25 + k * (dur - 0.9) / 20 for k in range(21)]


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    dur = ts / p if p > 1e-6 else 3.0
    esc, _, arg = nombre.partition(":")
    if esc in ("foto_dormida", "foto_ahora"):
        return grano(base, 1.0, tt)
    if esc == "notif":
        im = base.copy()
        x0, y0, x1, y1 = CEL_F
        y = y0 + 330
        for card, t_in in extra["cards"]:
            if t_in < 0:   # burbuja "Mira bien." pegada a la tarjeta anterior
                if extra["estado"] == "mira":
                    im.paste(card, (x0 + 40, y), card); y += card.height + 20
                continue
            if ts < t_in: continue
            q = _ease((ts - t_in) / 0.25)
            yy = int(y0 + 40 + (y - y0 - 40) * q)
            im.paste(card, ((x0 + x1) // 2 - card.width // 2, yy), card)
            y += card.height + 20
        # vibración del celular al llegar la notificación
        vt = [t for _, t in extra["cards"] if t >= 0]
        if any(0 <= ts - t < 0.5 for t in vt):
            im = ImageChops.offset(im, int(6 * math.sin(tt * 90)), 0)
        return im
    if esc == "camara_entrada":
        im = base.copy(); d = ImageDraw.Draw(im)
        seg = int(tt * 1) % 60
        d.text((120, 1560), f"CAM 1 · ENTRADA   02:50:{seg:02d}", font=font("DejaVuSansMono-Bold.ttf", 38), fill=(230, 230, 230))
        if int(tt * 2) % 2 == 0:
            d.ellipse([880, 740, 912, 772], fill=(220, 220, 220))
        d.text((925, 736), "REC", font=font("DejaVuSansMono-Bold.ttf", 36), fill=(230, 230, 230))
        yb = int((tt * 400) % H2)   # barrido de línea de video
        a = np.asarray(im, np.int16).copy(); a[yb:yb + 30] += 18
        return grano(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.6, tt)
    if esc == "closet_olor":
        im = base.copy(); d = ImageDraw.Draw(im)
        for k in range(3):   # hilos de humo de cigarro que salen de la ropa (apenas)
            x, y = 640 + k * 150, 1000 - k * 60
            pts = [(x + 22 * math.sin(tt * 1.2 + u * 6 + k) * u, y - 420 * u) for u in np.linspace(0, 1, 16)]
            for a_, b_ in zip(pts, pts[1:]):
                d.line([a_, b_], fill=(56, 56, 62), width=3)
        return im
    if esc == "laptop_foto":
        im = base.copy()
        x0, y0, x1, y1 = LAP
        if extra["modo"] == "reflejo":   # zoom de la foto hacia el reflejo diagonal y el marco
            e = _ease(p / 0.8)
            ph = _foto_en_pantalla(1.0 + 0.9 * e, 594 - 250 * e, 760)
        else:
            ph = _foto_en_pantalla(1.0)
        im.paste(ph, (x0, y0))
        d = ImageDraw.Draw(im)
        # cursor del mouse
        if extra["modo"] == "reflejo":
            cx, cy = x0 + 300 + 80 * math.sin(tt), y0 + 330 + 40 * math.cos(tt * 1.3)

        else:
            q = _ease((ts - 0.2) / 0.5)
            cx, cy = x0 + 800 - 300 * q, y0 + 500 - 160 * q
        d.polygon([(cx, cy), (cx, cy + 44), (cx + 12, cy + 33), (cx + 22, cy + 52), (cx + 30, cy + 48), (cx + 20, cy + 30), (cx + 36, cy + 30)], fill=(250, 250, 250), outline=(0, 0, 0))
        return im
    if esc == "ventana_enfrente":
        im = base.copy()
        if arg == "cortina":   # la vecina cierra la cortina
            wx0, wy0, wx1, wy1 = extra["win"]
            q = _ease((p - 0.15) / 0.55)
            c = extra["cortina"]
            w = int(c.width * q)
            if w > 2:
                im.paste(c.crop((c.width - w, 0, c.width, c.height)), (wx0, wy0), c.crop((c.width - w, 0, c.width, c.height)))
        return im
    if esc == "laptop_grid":
        if "silence" not in flags: return base
        im = base.copy(); d = ImageDraw.Draw(im)
        q = _ease(p / 0.8)
        for i, (tx, ty, tw, th) in enumerate(extra["pos"][: int(round(21 * q))]):   # círculos rojos sobre el clóset
            d.ellipse([tx + tw * 0.48, ty + th * 0.02, tx + tw * 0.98, ty + th * 0.75], outline=(235, 40, 40), width=4)
        return im
    if esc == "foto_closet":
        if extra["modo"] == "anima":
            ts_c = clics(dur)
            n = sum(1 for t in ts_c if ts >= t)
            idx = max(0, n - 1)
        else:
            n, idx = 1, 0
        im = _macro(idx).copy(); d = ImageDraw.Draw(im)
        d.text((150, 1560), f"FOTO {max(1, n)}/21", font=font("DejaVuSansMono-Bold.ttf", 52), fill=(235, 235, 235), stroke_width=4, stroke_fill=(0, 0, 0))
        if extra["modo"] == "anima" and n and any(0 <= ts - t < 0.05 for t in clics(dur)):
            im = oscurecer(im, 1.4)   # destello del obturador
        return grano(im, 1.1, tt)
    if esc == "ojos_ropa":
        im = base.copy()
        if extra["modo"] != "0":   # dos ojos que reflejan la luz, fijos, sin parpadear
            d = ImageDraw.Draw(im)
            q = min(1.0, ts / 0.12)
            for (ex, ey) in OJOS_R:
                c = int(150 * q)
                d.ellipse([ex - 24, ey - 10, ex + 24, ey + 10], fill=(c, c, int(c * 0.95)))
                d.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill=(5, 5, 5))
                d.ellipse([ex - 4, ey - 6, ex, ey - 2], fill=(int(230 * q),) * 3)
        return grano(im, 1.2, tt)
    if esc == "cara_pantalla":
        im = base.copy()
        if arg == "mueve":   # una forma oscura cruza detrás de su hombro
            d = ImageDraw.Draw(im)
            x = 1250 - 420 * _ease((p - 0.1) / 0.7)
            d.ellipse([x - 120, 380, x + 120, 680], fill=(3, 3, 4))
            d.polygon([(x - 190, 640), (x + 190, 640), (x + 240, H2), (x - 240, H2)], fill=(3, 3, 4))
        k = 0.92 + 0.08 * math.sin(tt * 17) * math.sin(tt * 5)   # la luz de la pantalla tiembla
        a = np.asarray(im, np.float32) * k
        # temblor de la cara (capa): se mueve 2 px
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return base


# =====================================================================
#  Sonidos propios
# =====================================================================
def _bp(x, SR, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))


def _click(SR, rng, amp=0.5):
    """Obturador: dos clics mecánicos muy juntos."""
    L = int(0.09 * SR); y = np.zeros(L); t = np.arange(int(0.025 * SR)) / SR
    for i, a in ((0, 1.0), (int(0.045 * SR), 0.7)):
        n = len(t)
        y[i:i + n] += a * (_bp(rng.normal(0, 1, n), SR, 1500, 9000) * np.exp(-t * 260) + 0.6 * np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 400))
    return y * amp


def s_obturador(SR, rng, dur): return _click(SR, rng, 0.6)


def s_obturadores(SR, rng, dur):
    n = int(dur * SR) + SR; y = np.zeros(n)
    for t in clics(dur):
        c = _click(SR, rng, 0.45); i = int(t * SR); y[i:i + len(c)] += c
    return y


def s_vibra(SR, rng, dur):
    """Celular vibrando sobre la mesa: dos zumbidos."""
    out = []
    for _ in range(2):
        L = int(0.38 * SR); t = np.arange(L) / SR
        z = np.sign(np.sin(2 * np.pi * 165 * t)) * 0.5 + np.sin(2 * np.pi * 330 * t) * 0.3
        z = _bp(z, SR, 100, 2500) * np.sin(np.pi * t / 0.38) ** 0.5
        out += [z * 0.5, np.zeros(int(0.18 * SR))]
    return np.concatenate(out)


def s_zumbido(SR, rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 50 * t) * 0.6 + np.sin(2 * np.pi * 100 * t) * 0.3 + _bp(rng.normal(0, 1, n), SR, 60, 300) * 0.4
    return y * np.minimum(1, np.minimum(t, dur - t) / 0.4) * 0.25


def s_chapa(SR, rng, dur):
    """Chapa nueva: la llave entra, gira y el pestillo cierra."""
    a = int(0.3 * SR); t = np.arange(a) / SR
    entra = _bp(rng.normal(0, 1, a), SR, 2500, 8000) * 0.1 * np.sin(np.pi * t / 0.3)
    out = [entra]
    for f in (1100, 700):
        L = int(0.15 * SR); tk = np.arange(L) / SR
        c = (np.sin(2 * np.pi * f * tk) + 0.5 * np.sin(2 * np.pi * f * 2.7 * tk)) * np.exp(-tk * 50) * 0.5
        c += _bp(rng.normal(0, 1, L), SR, 600, 6000) * np.exp(-tk * 70) * 0.5
        out += [c, np.zeros(int(0.12 * SR))]
    return np.concatenate(out)


def s_ganchos(SR, rng, dur):
    """Ganchos metálicos que se arrastran por la barra del clóset."""
    n = int(1.4 * SR); y = np.zeros(n); t = 0.0
    while t < 1.2:
        i = int(t * SR); L = int(0.12 * SR); tk = np.arange(L) / SR
        f = rng.uniform(2500, 4800)
        y[i:i + L] += (np.sin(2 * np.pi * f * tk) * np.exp(-tk * 40) * 0.2 + _bp(rng.normal(0, 1, L), SR, 2000, 7000) * np.exp(-tk * 30) * 0.15)
        t += rng.uniform(0.06, 0.2)
    return y


def s_clic(SR, rng, dur):
    out = []
    for _ in range(2):
        L = int(0.03 * SR); t = np.arange(L) / SR
        out += [_bp(rng.normal(0, 1, L), SR, 1500, 7000) * np.exp(-t * 300) * 0.4, np.zeros(int(0.09 * SR))]
    return np.concatenate(out)


def s_ventilador(SR, rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    y = _bp(rng.normal(0, 1, n), SR, 300, 1800) * 0.25 + np.sin(2 * np.pi * 118 * t) * 0.05
    return y * np.minimum(1, np.minimum(t, dur - t) / 0.3) * 0.5


def s_trafico(SR, rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    y = _bp(rng.normal(0, 1, n), SR, 40, 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t))
    y += _bp(rng.normal(0, 1, n), SR, 300, 1500) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t + 1))
    return y * np.minimum(1, np.minimum(t, dur - t) / 0.4) * 0.35


def s_corrediza(SR, rng, dur):
    """Puerta corrediza de madera que se desliza muy lento."""
    n = int(max(2.0, dur * 0.8) * SR); t = np.arange(n) / SR
    y = _bp(rng.normal(0, 1, n), SR, 80, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t))
    y += 0.3 * np.sin(2 * np.pi * (70 + 8 * np.sin(2 * np.pi * 0.7 * t)) * t)
    T = n / SR
    return y * np.sin(np.pi * t / T) * 0.3


def s_respira_h(SR, rng, dur):
    """Respiración masculina grave y lenta, muy cerca (sin palabras)."""
    n = int(dur * SR); y = np.zeros(n)
    nz = _bp(rng.normal(0, 1, n), SR, 150, 1200) + 0.4 * _bp(rng.normal(0, 1, n), SR, 1200, 2500)
    env = np.zeros(n); b = 0.3
    while b < dur:
        for (a, L, amp) in ((0.0, 1.0, 0.6), (1.15, 1.3, 1.0)):
            i0 = int((b + a) * SR); m = min(int(L * SR), n - i0)
            if m > 0: env[i0:i0 + m] += amp * np.sin(np.pi * np.arange(m) / m) ** 2
        b += 2.8
    return nz * env * 0.45


SONIDOS = {"obturador": s_obturador, "obturadores": s_obturadores, "vibra": s_vibra, "zumbido": s_zumbido, "chapa": s_chapa,
           "ganchos": s_ganchos, "clic": s_clic, "ventilador": s_ventilador, "trafico": s_trafico, "corrediza": s_corrediza,
           "respira_h": s_respira_h}
