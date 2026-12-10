import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W2, H2 = 1188, 2112  # lienzo un poco más grande que 1080x1920 para hacer zoom lento
F = "/usr/share/fonts/truetype/dejavu/"
def font(name, size): return ImageFont.truetype(F + name, size)

def vgrad(w, h, top, bot):
    a = np.linspace(0, 1, h)[:, None, None]
    t = np.array(top, float)[None, None]; b = np.array(bot, float)[None, None]
    arr = (t * (1 - a) + b * a) * np.ones((1, w, 1))
    return Image.fromarray(arr.astype(np.uint8), "RGB")

def glow(img, layer, radius, strength=1.0):
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        g = Image.fromarray(np.clip(np.asarray(g).astype(float) * strength, 0, 255).astype(np.uint8))
    return ImageChops.add(img, g)

def noise_layer(w, h, scale, blur, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.random((h // scale + 1, w // scale + 1))
    im = Image.fromarray((n * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
    return im.filter(ImageFilter.GaussianBlur(blur))

# ---------------- Mecedora (capa aparte, se anima) ----------------
def chair_layer(scale=1.0, color=(4, 5, 9, 255), rim=(110, 140, 200, 255)):
    s = scale
    w, h = int(360 * s), int(560 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def L(pts, wd):
        d.line([(x * s, y * s) for x, y in pts], fill=color, width=int(wd * s), joint="curve")
    # respaldo
    L([(110, 40), (95, 330)], 18); L([(250, 40), (245, 330)], 18)
    L([(105, 50), (250, 50)], 16); L([(100, 120), (248, 120)], 10)
    for x in (140, 175, 210):
        L([(x, 55), (x - 3, 320)], 8)
    # asiento
    L([(90, 330), (300, 330)], 22)
    # patas
    L([(100, 335), (95, 470)], 16); L([(290, 335), (300, 470)], 16)
    # brazos
    L([(105, 220), (300, 230), (300, 335)], 12)
    # balancín curvo
    pts = []
    for i in range(41):
        x = 20 + i * 8
        pts.append((x, 495 - 0.0022 * (x - 190) ** 2))
    L(pts, 16)
    # borde de luz
    edge = im.filter(ImageFilter.FIND_EDGES).split()[3]
    rim_im = Image.new("RGBA", (w, h), rim)
    rim_im.putalpha(edge.point(lambda v: int(v * 0.5)))
    out = Image.alpha_composite(im, rim_im)
    return out, (190 * s, 500 * s)  # pivote (punto de contacto del balancín)

def paste_chair(img, chair, pivot, pos, angle):
    rot = chair.rotate(angle, resample=Image.BICUBIC, center=pivot, expand=False)
    img.paste(rot, (int(pos[0] - pivot[0]), int(pos[1] - pivot[1])), rot)

# ---------------- Cuarto del bebé ----------------
def nursery(with_chair=False, woman=False, moon=True):
    img = vgrad(W2, H2, (6, 8, 16), (12, 15, 28))
    d = ImageDraw.Draw(img)
    # piso
    floor = vgrad(W2, H2 - 1560, (14, 17, 30), (5, 6, 11))
    img.paste(floor, (0, 1560))
    # ventana con luz de luna
    light = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(light)
    wx0, wy0, wx1, wy1 = 640, 420, 1020, 980
    ld.rectangle([wx0, wy0, wx1, wy1], fill=(70, 90, 140))
    if moon:
        ld.ellipse([840, 480, 960, 600], fill=(200, 215, 240))
    # haz de luz al piso
    beam = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(beam).polygon([(wx0, wy1), (wx1, wy1), (760, 1900), (120, 1900)], fill=60)
    beam = beam.filter(ImageFilter.GaussianBlur(40))
    light = Image.composite(Image.new("RGB", (W2, H2), (60, 80, 130)), light, beam)
    img = ImageChops.add(img, light)
    img = glow(img, light, 60, 0.6)
    d = ImageDraw.Draw(img)
    # marco de ventana
    d.rectangle([wx0, wy0, wx1, wy1], outline=(3, 3, 6), width=22)
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=(3, 3, 6), width=16)
    d.line([(wx0, (wy0 + wy1) // 2), (wx1, (wy0 + wy1) // 2)], fill=(3, 3, 6), width=16)
    # cortinas
    d.polygon([(600, 380), (690, 380), (670, 1050), (560, 1080)], fill=(8, 9, 15))
    d.polygon([(1000, 380), (1090, 380), (1130, 1080), (1010, 1050)], fill=(8, 9, 15))
    # cuna
    c = (3, 4, 8)
    cx0, cx1, cy0, cy1 = 150, 700, 1180, 1580
    d.rectangle([cx0, cy0, cx1, cy0 + 26], fill=c)
    d.rectangle([cx0, cy1 - 60, cx1, cy1 - 30], fill=c)
    for x in range(cx0, cx1 + 1, 42):
        d.rectangle([x, cy0, x + 10, cy1 - 30], fill=c)
    d.rectangle([cx0 - 10, cy0 - 40, cx0 + 22, cy1 + 60], fill=c)
    d.rectangle([cx1 - 12, cy0 - 40, cx1 + 20, cy1 + 60], fill=c)
    # bulto del bebé
    d.ellipse([330, cy1 - 140, 560, cy1 - 55], fill=(10, 12, 22))
    # móvil colgante
    d.line([(425, 600), (425, 830)], fill=c, width=6)
    d.line([(300, 830), (550, 830)], fill=c, width=6)
    for i, x in enumerate((300, 380, 470, 550)):
        y = 900 + (i % 2) * 60
        d.line([(x, 830), (x, y)], fill=c, width=3)
        star = [(x + 28 * math.cos(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else 0.45),
                 y + 28 + 28 * math.sin(a * math.pi / 5 - math.pi / 2) * (1 if a % 2 == 0 else 0.45)) for a in range(10)]
        d.polygon(star, fill=c)
    # repisa
    d.rectangle([60, 700, 380, 715], fill=(4, 5, 9))
    d.rectangle([110, 600, 190, 700], fill=(4, 5, 9))
    d.rectangle([240, 640, 290, 700], fill=(4, 5, 9))
    if woman:
        m = Image.new("L", (W2, H2), 0)
        draw_woman(ImageDraw.Draw(m), 700, 640, c=255)
        rim = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m).filter(ImageFilter.GaussianBlur(4))
        img = Image.composite(Image.new("RGB", (W2, H2), (120, 150, 210)), img, rim)
        img = Image.composite(Image.new("RGB", (W2, H2), (2, 2, 4)), img, m)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    return img

def draw_woman(d, cx, top, c=(2, 2, 4)):
    # pelo largo
    hair = [(cx - 70, top + 40), (cx - 85, top + 160), (cx - 105, top + 330), (cx - 90, top + 420),
            (cx + 90, top + 420), (cx + 110, top + 330), (cx + 85, top + 160), (cx + 70, top + 40)]
    d.polygon(hair, fill=c)
    d.ellipse([cx - 75, top - 30, cx + 75, top + 130], fill=c)
    # hombros y camisón
    d.polygon([(cx - 140, top + 210), (cx + 140, top + 200), (cx + 175, top + 700),
               (cx + 210, top + 820), (cx - 220, top + 820), (cx - 180, top + 700)], fill=c)
    # brazos curvados (meciendo)
    d.ellipse([cx - 210, top + 260, cx - 60, top + 420], fill=c)
    d.ellipse([cx + 40, top + 250, cx + 200, top + 410], fill=c)
    # mechones sueltos
    for i in range(14):
        x = cx - 95 + i * 14
        d.line([(x, top + 300), (x + random.Random(i).randint(-14, 14), top + 470)], fill=c, width=5)

# ---------------- Reloj ----------------
def clock(hora="3:07"):
    img = Image.new("RGB", (W2, H2), (2, 1, 2))
    lay = Image.new("RGB", (W2, H2), 0)
    d = ImageDraw.Draw(lay)
    f = font("DejaVuSansMono-Bold.ttf", 330)
    d.text((W2 // 2, 980), hora, font=f, fill=(255, 30, 25), anchor="mm")
    d.text((W2 // 2 + 330, 1150), "AM", font=font("DejaVuSansMono-Bold.ttf", 70), fill=(200, 20, 20), anchor="mm")
    img = ImageChops.add(img, lay)
    img = glow(img, lay, 35, 0.9)
    img = glow(img, lay, 120, 0.6)
    # reflejo en la mesa
    refl = lay.transpose(Image.FLIP_TOP_BOTTOM).crop((0, H2 - 1300, W2, H2 - 700))
    refl = Image.fromarray((np.asarray(refl.filter(ImageFilter.GaussianBlur(12))) * 0.18).astype(np.uint8))
    img.paste(ImageChops.add(img.crop((0, 1250, W2, 1850)), refl), (0, 1250))
    ImageDraw.Draw(img).rectangle([0, 1240, W2, 1250], fill=(25, 6, 6))
    return img

# ---------------- Monitor de bebé ----------------
def monitor():
    img = vgrad(W2, H2, (3, 4, 6), (8, 8, 12))
    # almohada
    pil = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(pil).rounded_rectangle([-100, 1350, 1300, 2300], 220, fill=40)
    pil = pil.filter(ImageFilter.GaussianBlur(30))
    img = Image.composite(Image.new("RGB", (W2, H2), (22, 24, 32)), img, pil)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([240, 520, 950, 1640], 70, fill=(14, 15, 18), outline=(40, 42, 48), width=6)
    d.line([(800, 520), (860, 300)], fill=(14, 15, 18), width=40)
    # pantalla
    sx0, sy0, sx1, sy1 = 300, 600, 890, 1080
    cam = nursery().resize((sx1 - sx0, int((sx1 - sx0) * H2 / W2)))
    cam = cam.crop((0, 280, sx1 - sx0, 280 + sy1 - sy0))
    g = np.asarray(cam.convert("L")).astype(float)
    g = np.clip(g * 3.2 + 10, 0, 255)
    cam = Image.fromarray(np.stack([g * 0.35, g, g * 0.45], -1).astype(np.uint8))
    img.paste(cam, (sx0, sy0))
    d.rectangle([sx0, sy0, sx1, sy1], outline=(60, 70, 60), width=4)
    # botones
    for i, x in enumerate((420, 595, 770)):
        d.ellipse([x - 45, 1420, x + 45, 1510], fill=(25, 26, 30), outline=(50, 52, 58), width=3)
    return img, (sx0, sy0, sx1, sy1)

# ---------------- Pasillo ----------------
def hall():
    img = Image.new("RGB", (W2, H2), (4, 4, 7))
    d = ImageDraw.Draw(img)
    vx, vy = W2 // 2, 1020
    dx0, dy0, dx1, dy1 = vx - 110, vy - 230, vx + 110, vy + 210
    d.polygon([(0, 0), (dx0, dy0), (dx0, dy1), (0, H2)], fill=(10, 10, 16))        # pared izq
    d.polygon([(W2, 0), (dx1, dy0), (dx1, dy1), (W2, H2)], fill=(8, 8, 13))        # pared der
    d.polygon([(0, H2), (dx0, dy1), (dx1, dy1), (W2, H2)], fill=(6, 6, 10))        # piso
    d.polygon([(0, 0), (dx0, dy0), (dx1, dy0), (W2, 0)], fill=(3, 3, 5))           # techo
    d.rectangle([dx0, dy0, dx1, dy1], fill=(12, 10, 10))                           # puerta
    d.ellipse([dx1 - 40, vy - 5, dx1 - 25, vy + 10], fill=(30, 26, 20))
    # cuadros en las paredes
    d.polygon([(120, 700), (300, 760), (300, 1050), (120, 1100)], fill=(14, 13, 18), outline=(20, 18, 24))
    d.polygon([(1068, 700), (888, 760), (888, 1050), (1068, 1100)], fill=(14, 13, 18), outline=(20, 18, 24))
    # luz bajo la puerta
    lay = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(lay)
    ld.rectangle([dx0 + 4, dy1 - 6, dx1 - 4, dy1], fill=(255, 190, 110))
    ld.polygon([(dx0, dy1), (dx1, dy1), (dx1 + 140, dy1 + 260), (dx0 - 140, dy1 + 260)], fill=(50, 35, 20))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(6)))
    img = glow(img, lay, 40, 0.8)
    return img.filter(ImageFilter.GaussianBlur(1))

def door():
    img = Image.new("RGB", (W2, H2), (3, 3, 5))
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 230, 960, 260, 1940
    d.rectangle([x0 - 40, y0 - 40, x1 + 40, y1], fill=(9, 8, 10))
    d.rectangle([x0, y0, x1, y1], fill=(16, 12, 11))
    for (a, b, c, e) in [(300, 340, 890, 900), (300, 1000, 890, 1860)]:
        d.rectangle([a, b, c, e], outline=(10, 7, 7), width=14)
    d.ellipse([850, 1080, 905, 1135], fill=(40, 34, 24))
    lay = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(lay)
    ld.rectangle([x0 + 10, y1 - 8, x1 - 10, y1 + 2], fill=(255, 200, 120))
    ld.rectangle([x1 - 4, y0 + 20, x1 + 4, y1], fill=(160, 120, 70))  # rendija
    ld.polygon([(x0, y1), (x1, y1), (x1 + 260, H2), (x0 - 260, H2)], fill=(60, 42, 22))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(5)))
    img = glow(img, lay, 45, 0.9)
    return img

# ---------------- Vela / foto ----------------
def candle(lit=True, close_photo=False):
    img = vgrad(W2, H2, (4, 3, 4), (8, 6, 6))
    d = ImageDraw.Draw(img)
    # repisa
    d.rectangle([0, 1360, W2, 1400], fill=(20, 14, 10))
    d.rectangle([0, 1400, W2, 1430], fill=(8, 6, 5))
    # marco de foto
    fx0, fy0, fx1, fy1 = 470, 700, 930, 1360
    d.rectangle([fx0, fy0, fx1, fy1], fill=(28, 20, 12))
    d.rectangle([fx0 + 40, fy0 + 40, fx1 - 40, fy1 - 150], fill=(48, 44, 40))
    # retrato (silueta de mujer)
    px = (fx0 + fx1) // 2
    d.ellipse([px - 70, fy0 + 140, px + 70, fy0 + 310], fill=(22, 20, 19))
    d.polygon([(px - 80, fy0 + 180), (px - 100, fy0 + 420), (px + 100, fy0 + 420), (px + 80, fy0 + 180)], fill=(22, 20, 19))
    d.ellipse([px - 170, fy0 + 330, px + 170, fy0 + 600], fill=(22, 20, 19))
    d.text((px, fy1 - 95), "12 · OCT · 2025", font=font("DejaVuSerif-Bold.ttf", 36), fill=(150, 130, 100), anchor="mm")
    # listón negro de luto
    d.polygon([(fx1 - 130, fy0), (fx1, fy0), (fx1, fy0 + 130)], fill=(1, 1, 1))
    # vela
    d.rectangle([300, 1150, 380, 1360], fill=(170, 150, 120) if lit else (70, 62, 52))
    d.line([(340, 1150), (340, 1125)], fill=(10, 8, 6), width=4)
    lay = Image.new("RGB", (W2, H2), 0)
    if lit:
        ld = ImageDraw.Draw(lay)
        ld.ellipse([322, 1040, 358, 1135], fill=(255, 210, 120))
        ld.ellipse([332, 1075, 348, 1128], fill=(255, 250, 220))
        img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(3)))
        img = glow(img, lay, 40, 1.0)
        img = glow(img, lay, 220, 1.6)
    else:
        sm = noise_layer(W2, H2, 30, 25, 7)
        mask = Image.new("L", (W2, H2), 0)
        ImageDraw.Draw(mask).polygon([(330, 1125), (360, 1125), (460, 500), (240, 500)], fill=90)
        mask = ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(40)), sm)
        img = Image.composite(Image.new("RGB", (W2, H2), (90, 90, 100)), img, mask)
    if close_photo:
        img = img.crop((fx0 - 120, fy0 - 160, fx1 + 120, fy0 - 160 + int((fx1 - fx0 + 240) * H2 / W2))).resize((W2, H2), Image.LANCZOS)
    return img

# ---------------- Celular ----------------
def phone():
    img = vgrad(W2, H2, (3, 3, 5), (6, 6, 9))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 240, 420, 950, 1820
    d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(10, 10, 12), outline=(40, 40, 46), width=5)
    scr = Image.new("RGB", (x1 - x0 - 40, y1 - y0 - 40), (16, 18, 24))
    sd = ImageDraw.Draw(scr)
    sd.text((40, 70), "Recientes", font=font("DejaVuSans-Bold.ttf", 52), fill=(235, 235, 240))
    rows = [("Lucía", "03:07"), ("Lucía", "03:02"), ("Mamá", "ayer"), ("Lucía", "ayer"), ("Trabajo", "lun"), ("Mamá", "lun"), ("Lucía", "dom")]
    for i, (n, t) in enumerate(rows):
        y = 190 + i * 140
        sd.text((40, y), n, font=font("DejaVuSans-Bold.ttf", 44), fill=(240, 70, 70))
        sd.text((40, y + 55), "Sin respuesta", font=font("DejaVuSans.ttf", 30), fill=(140, 140, 150))
        sd.text((scr.width - 40, y + 20), t, font=font("DejaVuSans.ttf", 32), fill=(140, 140, 150), anchor="ra")
        sd.line([(40, y + 115), (scr.width - 40, y + 115)], fill=(35, 37, 45), width=2)
    img.paste(scr, (x0 + 20, y0 + 20))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(25, 30, 45))
    return glow(img, lay, 120, 1.0)

def fridge():
    img = Image.new("RGB", (W2, H2), (3, 3, 5))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 200, 300, 900, 1900
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([x0, y0, x1, y1], fill=(120, 140, 150))
    img = ImageChops.add(img, lay)
    d = ImageDraw.Draw(img)
    for y in (700, 1100, 1500):
        d.rectangle([x0, y, x1, y + 14], fill=(170, 190, 200))
    # cosas ajenas: fórmula, cerveza... dibujadas como siluetas
    d.rectangle([260, 540, 360, 700], fill=(60, 70, 75)); d.rectangle([380, 600, 440, 700], fill=(50, 58, 62))
    d.rectangle([600, 960, 680, 1100], fill=(55, 62, 66)); d.rectangle([700, 990, 760, 1100], fill=(55, 62, 66))
    d.ellipse([300, 1400, 460, 1500], fill=(60, 66, 70))
    # puerta abierta
    d.polygon([(x1, y0 - 40), (1150, y0 - 140), (1150, y1 + 140), (x1, y1 + 40)], fill=(14, 15, 18))
    img = glow(img, lay, 80, 0.6)
    return img.filter(ImageFilter.GaussianBlur(1))

def mirror():
    img = vgrad(W2, H2, (8, 9, 12), (4, 4, 6))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 170, 360, 1020, 1500
    d.rectangle([x0 - 25, y0 - 25, x1 + 25, y1 + 25], fill=(30, 30, 34))
    refl = vgrad(x1 - x0, y1 - y0, (18, 22, 28), (10, 12, 16))
    rd = ImageDraw.Draw(refl)
    rd.rectangle([520, 250, 760, 1140], fill=(6, 7, 9))  # puerta del baño reflejada, nadie
    fog = noise_layer(x1 - x0, y1 - y0, 60, 30, 3).point(lambda v: int(v * 0.8 + 60))
    refl = Image.composite(Image.new("RGB", refl.size, (150, 158, 168)), refl, fog)
    # gotas
    rd = ImageDraw.Draw(refl)
    rng = random.Random(4)
    for _ in range(22):
        x = rng.randint(10, x1 - x0 - 10); y = rng.randint(0, 600); L = rng.randint(80, 400)
        rd.line([(x, y), (x + rng.randint(-6, 6), y + L)], fill=(30, 34, 40), width=rng.randint(3, 7))
    img.paste(refl, (x0, y0))
    d.rectangle([250, 1600, 940, 1700], fill=(40, 40, 46))
    d.rectangle([520, 1700, 670, 2112], fill=(25, 25, 30))
    return img.filter(ImageFilter.GaussianBlur(1.2))

def crib():
    img = vgrad(W2, H2, (8, 10, 20), (4, 5, 10))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([150, 500, 1050, 1500], fill=(40, 52, 85))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(img)
    # manitas levantadas
    for (x, y) in ((470, 930), (700, 880)):
        d.line([(x, y + 400), (x, y + 60)], fill=(120, 105, 100), width=70)
        d.ellipse([x - 55, y - 20, x + 55, y + 90], fill=(140, 122, 115))
        for k in range(4):
            d.ellipse([x - 55 + k * 28, y - 55, x - 33 + k * 28, y + 10], fill=(140, 122, 115))
    img = img.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(img)
    for x in range(-20, W2, 150):
        d.rectangle([x, 0, x + 50, H2], fill=(3, 3, 6))
    d.rectangle([0, 1650, W2, 1760], fill=(3, 3, 6))
    return img

def dark():
    img = Image.new("RGB", (W2, H2), (2, 2, 3))
    sm = noise_layer(W2, H2, 120, 60, 11).point(lambda v: int(max(0, v - 90) * 0.5))
    return Image.composite(Image.new("RGB", (W2, H2), (40, 40, 55)), img, sm)

def end():
    img = dark()
    return img


# =====================================================================
#  Historia "No hagas ruido": personajes, utilidades y escenas
#  Continuidad: Mujer = moño desordenado + suéter gris grande.
#               Valeria = rizos castaños + pijama AMARILLA con estrellas.
#               Padre = barba de días + chaqueta oscura.
# =====================================================================
SUETER = (40, 41, 48)
PELO_M = (8, 8, 11)
PIEL = (150, 124, 118)
AMARILLO = (150, 116, 24)
ESTRELLA_C = (225, 195, 95)
RIZOS = (52, 34, 22)
CHAQUETA = (12, 13, 18)
_GRID = None


def _grid():
    global _GRID
    if _GRID is None:
        _GRID = np.mgrid[0:H2, 0:W2].astype(np.float32)
    return _GRID


def mapa_luz(amb, focos):
    """Mapa de iluminación: ambiente + focos gaussianos (cx, cy, rx, ry, intensidad)."""
    yy, xx = _grid()
    m = np.full((H2, W2), amb, np.float32)
    for cx, cy, rx, ry, k in focos:
        m += k * np.exp(-((xx - cx) / rx) ** 2 - ((yy - cy) / ry) ** 2)
    return m


def iluminar(img, m):
    a = np.asarray(img, np.float32) * m[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _vecino(a, dx, dy):
    h, w = a.shape
    out = np.zeros_like(a)
    out[max(0, -dy):min(h, h - dy), max(0, -dx):min(w, w - dx)] = a[max(0, dy):min(h, h + dy), max(0, dx):min(w, w + dx)]
    return out


def capa(parts, color):
    """Nueva capa (máscara) de una figura con su color de relleno. Devuelve un ImageDraw."""
    m = Image.new("L", (W2, H2), 0)
    parts.append((m, color))
    return ImageDraw.Draw(m)


def rellenar(img, parts):
    u = np.zeros((H2, W2), np.float32)
    for m, c in parts:
        img = Image.composite(Image.new("RGB", (W2, H2), c), img, m)
        u = np.maximum(u, np.asarray(m, np.float32) / 255)
    return img, u


def borde(img, u, luz=(1, -1), rim=(130, 160, 220), k=7, fuerza=1.0, blur=3):
    """Borde de luz en el lado de la silueta que mira a la luz (luz=None: contraluz, todo el contorno)."""
    if luz is None:
        dirs = [(k, 0), (-k, 0), (0, k), (0, -k)]
    else:
        n = math.hypot(*luz)
        dirs = [(int(round(luz[0] / n * k)), int(round(luz[1] / n * k)))]
    r = np.zeros_like(u)
    for dx, dy in dirs:
        r = np.maximum(r, np.clip(u - _vecino(u, dx, dy), 0, 1))
    r = np.asarray(Image.fromarray((r * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255 * fuerza
    a = np.asarray(img, np.float32) + r[..., None] * np.array(rim, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def estrella(d, x, y, r, fill):
    d.polygon([(x + r * (1 if a % 2 == 0 else 0.45) * math.cos(a * math.pi / 5 - math.pi / 2),
                y + r * (1 if a % 2 == 0 else 0.45) * math.sin(a * math.pi / 5 - math.pi / 2)) for a in range(10)], fill=fill)


def rizos(d, cx, cy, r, seed=1, abajo=0.35):
    """Pelo rizado de Valeria: racimo de círculos alrededor de la cabeza."""
    rr = random.Random(seed)
    d.ellipse([cx - r * 1.05, cy - r * 1.1, cx + r * 1.05, cy + r * 0.6], fill=255)
    for _ in range(46):
        a = rr.uniform(-math.pi * (1 + abajo), math.pi * abajo)
        rad = r * rr.uniform(0.85, 1.2)
        q = r * rr.uniform(0.22, 0.36)
        x, y = cx + rad * math.cos(a), cy + rad * math.sin(a) * 1.05
        d.ellipse([x - q, y - q, x + q, y + q], fill=255)


def mono(d, cx, cy, r, seed=2):
    """Moño desordenado de la mujer (arriba/atrás de la cabeza) con mechones sueltos."""
    rr = random.Random(seed)
    d.ellipse([cx - r, cy - r * 0.85, cx + r, cy + r * 0.85], fill=255)
    for _ in range(4):
        a = rr.uniform(-math.pi, 0)
        x0, y0 = cx + r * 0.8 * math.cos(a), cy + r * 0.7 * math.sin(a)
        q = r * rr.uniform(0.3, 0.45)
        d.ellipse([x0 - q, y0 - q * 0.7, x0 + q, y0 + q * 0.7], fill=255)   # bultos del moño desordenado
    for _ in range(3):
        a = rr.uniform(0.2, math.pi - 0.2)
        x0, y0 = cx + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a)
        d.line([(x0, y0), (x0 + r * 0.25 * math.cos(a), y0 + r * 0.9)], fill=255, width=max(3, int(r * 0.08)))  # mechón que cae


def _paneles(d, x0, x1, gx0, gx1, y0=0, y1=H2):
    """Puertas de clóset con persianas a ambos lados de una rendija [gx0, gx1]."""
    for a, b in ((x0, gx0), (gx1, x1)):
        d.rectangle([a, y0, b, y1], fill=(9, 9, 13))
        for y in range(y0, y1, 54):
            d.polygon([(a, y), (b, y), (b, y + 30), (a, y + 38)], fill=(4, 4, 7))
            d.line([(a, y + 38), (b, y + 30)], fill=(19, 21, 29), width=3)


def _borde_rendija(img, gx0, gx1, cy, ry=520, col=(100, 125, 185)):
    lay = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(lay)
    ld.rectangle([gx0 - 4, 0, gx0, H2], fill=col)
    ld.rectangle([gx1, 0, gx1 + 4, H2], fill=col)
    lay = iluminar(lay, mapa_luz(0.05, [(W2 / 2, cy, 4000, ry, 1.0)]))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(2)))
    return glow(img, lay, 18, 0.8)


# ---------------- 1. Ojos por la rendija del clóset ----------------
OJOS = ((520, 905), (676, 905))


def rendija_ojos():
    img = Image.new("RGB", (W2, H2), (3, 3, 5))
    gx0, gx1 = 420, 770
    lay = Image.new("RGB", (W2, H2), 0)
    d = ImageDraw.Draw(lay)
    d.ellipse([270, 500, 920, 1520], fill=PIEL)
    d.polygon([(230, 420), (960, 420), (960, 730), (820, 680), (700, 640), (600, 615), (480, 665), (230, 820)], fill=PELO_M)
    for x0, x1 in ((470, 438), (505, 462), (725, 765), (748, 795)):
        d.line([(x0, 630), (x1, 1180)], fill=(14, 11, 13), width=7)
    d.line([(462, 818), (508, 796), (568, 800)], fill=(45, 32, 32), width=13)
    d.line([(628, 800), (688, 796), (734, 818)], fill=(45, 32, 32), width=13)
    for ex, ey in OJOS:
        pts = [(ex + 62 * math.cos(a), ey + (30 if math.sin(a) > 0 else 40) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
        d.polygon(pts, fill=(200, 202, 218))
        d.line(pts[20:40] + [pts[0]], fill=(20, 14, 16), width=7)
    d.line([(598, 930), (585, 1080), (610, 1095)], fill=(105, 84, 82), width=6)
    lay = iluminar(lay, mapa_luz(0.06, [(598, 905, 230, 200, 0.95)]))
    img = ImageChops.add(img, lay)
    d = ImageDraw.Draw(img)
    _paneles(d, 0, W2, gx0, gx1)
    return _borde_rendija(img, gx0, gx1, 905)


# ---------------- 2. Cocina con ventana rota ----------------
def cocina():
    img = vgrad(W2, H2, (6, 8, 16), (4, 5, 9))
    wx0, wy0, wx1, wy1 = 300, 380, 900, 980
    hx, hy = 540, 690
    light = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(light)
    ld.rectangle([wx0, wy0, wx1, wy1], fill=(52, 68, 110))
    ld.ellipse([700, 440, 820, 560], fill=(205, 218, 242))
    beam = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(beam).polygon([(wx0, wy1), (wx1, wy1), (1100, 2100), (300, 2100)], fill=40)
    light = Image.composite(Image.new("RGB", (W2, H2), (55, 72, 120)), light, beam.filter(ImageFilter.GaussianBlur(50)))
    img = ImageChops.add(img, light)
    img = glow(img, light, 70, 0.55)
    d = ImageDraw.Draw(img)
    rr = random.Random(5)
    hole = []
    for i in range(18):
        a = i / 18 * 2 * math.pi
        rad = rr.uniform(70, 150)
        hole.append((hx + rad * math.cos(a), hy + rad * math.sin(a) * 1.1))
    d.polygon(hole, fill=(10, 13, 26))
    for i, (x, y) in enumerate(hole):
        d.line([(x, y), hole[(i + 1) % len(hole)]], fill=(170, 190, 235), width=3)
        a = math.atan2(y - hy, x - hx)
        L = rr.uniform(90, 260)
        x2, y2 = x + L * math.cos(a + rr.uniform(-0.2, 0.2)), y + L * math.sin(a + rr.uniform(-0.2, 0.2))
        d.line([(x, y), (x2, y2)], fill=(125, 145, 195), width=2)
        if rr.random() < 0.5:
            d.line([(x2, y2), (x2 + 60 * math.cos(a + 0.8), y2 + 60 * math.sin(a + 0.8))], fill=(110, 130, 180), width=2)
    d.rectangle([wx0, wy0, wx1, wy1], outline=(3, 3, 6), width=24)
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=(3, 3, 6), width=16)
    # alacenas, barra y llave del fregadero
    d.rectangle([0, 300, 250, 900], fill=(7, 8, 12)); d.rectangle([950, 300, W2, 900], fill=(7, 8, 12))
    d.line([(125, 320), (125, 880)], fill=(4, 4, 7), width=6); d.line([(1070, 320), (1070, 880)], fill=(4, 4, 7), width=6)
    d.rectangle([0, 1080, W2, 1110], fill=(26, 30, 44))
    d.rectangle([0, 1110, W2, H2], fill=(6, 7, 11))
    for x in (300, 600, 900):
        d.line([(x, 1130), (x, H2)], fill=(3, 3, 6), width=8)
    d.line([(760, 1080), (760, 960), (700, 940), (690, 975)], fill=(5, 5, 8), width=18)
    # vidrios sobre la barra
    shards = []
    for _ in range(26):
        x, y = rr.uniform(330, 980), rr.uniform(1062, 1100)
        s = rr.uniform(6, 20)
        d.polygon([(x, y - s), (x + s * 0.8, y), (x - s * 0.5, y + s * 0.3)], fill=(120, 140, 190))
        shards.append((x, y))
    return img.filter(ImageFilter.GaussianBlur(0.8)), dict(hueco=(hx, hy), vidrios=shards)


# ---------------- 3. Pasillo: la mujer huye con Valeria en brazos ----------------
PAS_CX = 600


def pasillo_huida():
    img = Image.new("RGB", (W2, H2), (4, 4, 7))
    d = ImageDraw.Draw(img)
    vx, vy = W2 // 2, 860
    dx0, dy0, dx1, dy1 = vx - 120, vy - 260, vx + 120, vy + 200
    d.polygon([(0, 0), (dx0, dy0), (dx0, dy1), (0, H2)], fill=(10, 11, 17))
    d.polygon([(W2, 0), (dx1, dy0), (dx1, dy1), (W2, H2)], fill=(8, 9, 14))
    d.polygon([(0, H2), (dx0, dy1), (dx1, dy1), (W2, H2)], fill=(7, 8, 12))
    d.polygon([(0, 0), (dx0, dy0), (dx1, dy0), (W2, 0)], fill=(3, 3, 5))
    lay = Image.new("RGB", (W2, H2), 0)
    ld = ImageDraw.Draw(lay)
    ld.rectangle([dx0 + 40, dy0 + 40, dx1 - 40, dy1 - 120], fill=(110, 135, 190))
    ld.polygon([(dx0, dy1), (dx1, dy1), (dx1 + 260, H2), (dx0 - 260, H2)], fill=(22, 30, 50))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(4)))
    img = glow(img, lay, 60, 0.9)
    d = ImageDraw.Draw(img)
    d.line([(vx, dy0 + 40), (vx, dy1 - 120)], fill=(5, 5, 8), width=10)
    piso = img.copy()  # fondo sin figuras (las piernas se animan encima)
    parts = []
    cx = PAS_CX
    s = capa(parts, SUETER)  # suéter grande: cintura y ruedo ondulado, inclinada hacia delante (hombros caídos)
    hem = [(cx + 230 - k * 23, 1500 + 18 * math.sin(k * 0.9)) for k in range(21)]
    s.polygon([(cx - 90, 975), (cx + 90, 975), (cx + 240, 1050), (cx + 250, 1180), (cx + 185, 1320), (cx + 230, 1490)] + hem +
              [(cx - 230, 1490), (cx - 185, 1320), (cx - 250, 1180), (cx - 240, 1050)], fill=255)
    s.polygon([(cx + 225, 1060), (cx + 300, 1300), (cx + 250, 1420), (cx + 170, 1300)], fill=255)
    h = capa(parts, PELO_M)  # cabeza adelantada y un poco baja
    h.ellipse([cx - 70, 860, cx + 70, 1025], fill=255)
    mono(h, cx + 10, 845, 50)
    r = capa(parts, RIZOS)  # Valeria en el hombro, mirando a cámara
    rizos(r, cx - 175, 1000, 72, seed=3)
    f = capa(parts, PIEL)
    f.ellipse([cx - 228, 985, cx - 118, 1105], fill=255)
    p = capa(parts, AMARILLO)
    p.polygon([(cx - 235, 1090), (cx - 100, 1080), (cx + 110, 1230), (cx + 150, 1300), (cx + 60, 1340), (cx - 120, 1250), (cx - 225, 1175)], fill=255)
    p.polygon([(cx + 70, 1290), (cx + 130, 1290), (cx + 175, 1470), (cx + 125, 1480)], fill=255)    # piernas colgando
    p.polygon([(cx + 120, 1280), (cx + 175, 1280), (cx + 235, 1440), (cx + 185, 1455)], fill=255)
    pie = capa(parts, PIEL)
    pie.ellipse([cx + 118, 1465, cx + 182, 1505], fill=255); pie.ellipse([cx + 180, 1440, cx + 244, 1480], fill=255)
    a = capa(parts, SUETER)  # brazo que la sostiene
    a.polygon([(cx - 240, 1260), (cx + 150, 1310), (cx + 160, 1385), (cx - 230, 1335)], fill=255)
    m = capa(parts, (92, 74, 72))  # mano de la mamá tapándole la boca
    m.ellipse([cx - 240, 1048, cx - 150, 1102], fill=255)
    for k in range(4):
        m.rounded_rectangle([cx - 200, 1050 + k * 13, cx - 110, 1062 + k * 13], 6, fill=255)
    cu = capa(parts, SUETER)
    cu.polygon([(cx - 250, 1040), (cx - 215, 1035), (cx - 205, 1115), (cx - 245, 1120)], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((cx - 120, 1150), (cx + 20, 1230), (cx + 130, 1400)):
        estrella(e, x, y, 18, 255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 205, 1022, cx - 171, 1050], fill=(205, 208, 222))  # un ojo muy abierto
    d.ellipse([cx - 196, 1028, cx - 178, 1046], fill=(25, 16, 12))
    d.ellipse([cx - 193, 1030, cx - 187, 1036], fill=(240, 240, 255))
    for k in range(1, 4):
        d.line([(cx - 200, 1050 + k * 13), (cx - 120, 1050 + k * 13)], fill=(70, 55, 54), width=2)
    img = iluminar(img, mapa_luz(0.55, [(vx, 700, 500, 700, 0.6)]))
    img = borde(img, u, None, (120, 150, 215), 6, 1.0, 3)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    # sombra alargada del intruso (entra desde abajo a la izquierda, se anima)
    sm = Image.new("L", (700, 1500), 0)
    sd = ImageDraw.Draw(sm)
    sd.polygon([(0, 1500), (260, 1500), (620, 200), (560, 120), (500, 160), (430, 120), (380, 200)], fill=200)
    sd.ellipse([470, 0, 600, 170], fill=200)
    return img, dict(piso=piso, sombra=sm.filter(ImageFilter.GaussianBlur(14)))


# ---------------- 4. Dentro del clóset: le tapa la boca ----------------
CL_OJOS = ((550, 790), (650, 790))
CL_LINEA = 1066


def closet_abrazo():
    img = vgrad(W2, H2, (6, 6, 10), (3, 3, 5))
    d = ImageDraw.Draw(img)
    d.line([(0, 330), (W2, 330)], fill=(18, 18, 24), width=10)
    rr = random.Random(8)
    for x in range(40, W2, 95):
        d.line([(x, 330), (x, 380)], fill=(16, 16, 22), width=4)
        w = rr.randint(60, 110)
        d.polygon([(x - w, 380), (x + w, 380), (x + w + 20, 380 + rr.randint(380, 700)), (x - w - 20, 380 + rr.randint(380, 700))], fill=(10, 10, 15))
    parts = []
    cx = 580
    s = capa(parts, SUETER)  # la mamá agachada detrás, abrazándola
    s.polygon([(cx - 330, 720), (cx - 140, 690), (cx + 120, 760), (cx + 360, 900), (cx + 400, H2), (cx - 420, H2), (cx - 420, 900)], fill=255)
    h = capa(parts, PELO_M)
    h.ellipse([cx - 300, 470, cx - 110, 700], fill=255)
    mono(h, cx - 260, 455, 60)
    fm = capa(parts, (110, 90, 86))  # perfil de la mamá mirando a la puerta
    fm.polygon([(cx - 150, 500), (cx - 105, 540), (cx - 92, 590), (cx - 70, 620), (cx - 95, 640), (cx - 100, 690), (cx - 150, 700)], fill=255)
    p = capa(parts, AMARILLO)
    p.polygon([(cx - 200, 940), (cx + 210, 940), (cx + 270, H2), (cx - 270, H2)], fill=255)
    r = capa(parts, RIZOS)
    rizos(r, cx + 10, 750, 150, seed=4)
    c = capa(parts, PIEL)
    c.ellipse([cx - 105, 690, cx + 125, 960], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((cx - 120, 1120), (cx + 90, 1220), (cx - 30, 1400), (cx + 170, 1500)):
        estrella(e, x, y, 24, 255)
    img, u = rellenar(img, parts)
    # mano de la mamá (fría, oscura) sobre la boca con puño de suéter: capa aparte con su propio borde de luz
    mp = []
    cu = capa(mp, SUETER)
    cu.rounded_rectangle([cx - 300, 820, cx - 160, 935], 30, fill=255)
    m = capa(mp, (92, 74, 72))
    m.ellipse([cx - 190, 820, cx - 60, 935], fill=255)
    for k, L in enumerate((165, 190, 180, 140)):
        m.rounded_rectangle([cx - 110, 832 + k * 24, cx - 110 + L, 853 + k * 24], 10, fill=255)
    img, um = rellenar(img, mp)
    d = ImageDraw.Draw(img)
    for k in range(1, 4):
        d.line([(cx - 100, 832 + k * 24), (cx + 40, 832 + k * 24)], fill=(55, 42, 41), width=3)
    for ex, ey in CL_OJOS:  # ojos muy abiertos de Valeria
        d.ellipse([ex - 30, ey - 20, ex + 30, ey + 20], fill=(190, 192, 205))
        d.ellipse([ex - 4, ey - 16, ex + 26, ey + 16], fill=(30, 20, 15))
        d.ellipse([ex + 8, ey - 12, ex + 16, ey - 4], fill=(240, 240, 255))
    d.ellipse([cx - 100, 575, cx - 82, 589], fill=(200, 205, 225)); d.ellipse([cx - 92, 577, cx - 82, 587], fill=(20, 16, 16))
    img = iluminar(img, mapa_luz(0.16, [(cx + 100, 800, 150, 900, 1.0)]))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([CL_LINEA - 6, 0, CL_LINEA + 6, H2], fill=(120, 145, 200))
    img = glow(ImageChops.add(img, lay), lay, 30, 0.8)
    img = borde(img, u, (1, 0), (120, 150, 210), 6, 0.9, 3)
    img = borde(img, um, (1, -0.3), (140, 165, 220), 5, 1.2, 2)
    piel = img.getpixel((CL_OJOS[1][0], CL_OJOS[1][1] - 45))
    return img, dict(piel=piel)


# ---------------- 5. Cara iluminada por el celular (911 sin llamar) ----------------
CEL = (640, 700, 980, 1350)


def celular_cara():
    img = Image.new("RGB", (W2, H2), (2, 2, 4))
    parts = []
    cx, cy = 400, 520
    s = capa(parts, SUETER)
    s.polygon([(cx - 330, 800), (cx + 60, 720), (cx + 200, 840), (cx + 300, 1180), (cx + 280, H2), (cx - 400, H2)], fill=255)
    s.polygon([(cx + 160, 900), (cx + 330, 1180), (cx + 380, 1300), (cx + 280, 1330), (cx + 150, 1080)], fill=255)  # brazo hacia el celular
    h = capa(parts, PELO_M)
    h.ellipse([cx - 160, cy - 160, cx + 110, cy + 150], fill=255)
    mono(h, cx - 130, cy - 150, 68, seed=6)
    f = capa(parts, PIEL)
    f.polygon([(cx + 40, cy - 150), (cx + 95, cy - 90), (cx + 110, cy - 30), (cx + 118, cy - 8), (cx + 152, cy + 42), (cx + 122, cy + 60),
               (cx + 128, cy + 76), (cx + 116, cy + 88), (cx + 124, cy + 102), (cx + 110, cy + 140), (cx + 62, cy + 168),
               (cx + 52, cy + 240), (cx - 40, cy + 250), (cx - 20, cy + 40)], fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.polygon([(cx + 55, cy - 22), (cx + 90, cy - 30), (cx + 98, cy - 16), (cx + 70, cy - 8)], fill=(20, 18, 22))
    d.ellipse([cx + 84, cy - 24, cx + 92, cy - 16], fill=(240, 245, 255))
    d.line([(cx + 52, cy - 50), (cx + 100, cy - 58)], fill=(30, 24, 26), width=8)
    px0, py0, px1, py1 = CEL
    ph = Image.new("RGBA", (px1 - px0, py1 - py0), (0, 0, 0, 0))
    pd = ImageDraw.Draw(ph)
    pd.rounded_rectangle([0, 0, px1 - px0 - 1, py1 - py0 - 1], 40, fill=(10, 10, 12, 255))
    pd.rounded_rectangle([14, 14, px1 - px0 - 15, py1 - py0 - 15], 30, fill=(200, 215, 235, 255))
    pd.text(((px1 - px0) // 2, 110), "911", font=font("DejaVuSans-Bold.ttf", 96), fill=(20, 24, 32), anchor="mm")
    for i in range(9):
        x, y = 75 + (i % 3) * 95, 230 + (i // 3) * 95
        pd.ellipse([x - 36, y - 36, x + 36, y + 36], fill=(170, 182, 200))
    pd.ellipse([(px1 - px0) // 2 - 50, 520, (px1 - px0) // 2 + 50, 620], fill=(40, 190, 80))
    ph = ph.rotate(8, resample=Image.BICUBIC, expand=True)
    img.paste(ph, (px0 - 30, py0 - 25), ph)
    d = ImageDraw.Draw(img)
    d.polygon([(690, 1180), (900, 1150), (960, 1330), (700, 1380)], fill=(100, 82, 78))  # mano que sostiene
    img = iluminar(img, mapa_luz(0.1, [(810, 1000, 420, 520, 1.25)]))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([620, 650, 1000, 1400], fill=(40, 55, 80))
    img = glow(img, lay, 120, 1.0)
    img = borde(img, u, (1, 1), (150, 175, 220), 7, 1.0, 3)
    pulgar = Image.new("RGBA", (130, 200), (0, 0, 0, 0))   # el pulgar se dibuja aparte para que tiemble
    pg = ImageDraw.Draw(pulgar)
    pg.rounded_rectangle([20, 0, 110, 200], 45, fill=(150, 124, 118, 255), outline=(190, 205, 235, 255), width=3)
    return img, dict(pulgar=pulgar, pos=(735, 1150))


# ---------------- 6. Por la rendija: la escalera y la sombra del hombre ----------------
ESC_GAP = (380, 810)


def _sombra_hombre(escala):
    """Sombra proyectada en la pared: estirada hacia arriba e inclinada."""
    s = escala
    sh = 0.22
    w, h = int((300 + 1000 * sh) * s) + 20, int(1000 * 1.3 * s) + 20
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    def P(x, y): return (10 + (x + (1000 - y) * sh) * s, 10 + y * 1.3 * s)
    d.polygon([P(*q) for q in ((60, 150), (250, 150), (280, 560), (230, 600), (210, 980), (150, 1000), (130, 640), (90, 1000), (40, 980), (60, 600), (20, 560))], fill=255)
    d.polygon([P(*q) for q in ((105, 0), (205, 0), (210, 130), (100, 130))], fill=255)
    d.ellipse([P(100, 0)[0] - 10, P(100, 0)[1], P(215, 0)[0] + 10, P(215, 130)[1]], fill=255)
    return m.filter(ImageFilter.GaussianBlur(6 * s))


def rendija_escalera():
    gx0, gx1 = ESC_GAP
    img = vgrad(W2, H2, (14, 18, 30), (6, 7, 12))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).polygon([(420, 380), (820, 300), (840, 1180), (440, 1240)], fill=(55, 72, 115))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(25)))
    d = ImageDraw.Draw(img)
    for k in range(9):
        y = 1900 - k * 120; x = 300 + k * 70
        d.polygon([(0, y), (x, y), (x, y + 120), (0, y + 120)], fill=(8, 9, 14))
        d.line([(0, y), (x, y)], fill=(85, 105, 160), width=6)
        d.line([(x, y), (x, y + 120)], fill=(40, 50, 80), width=4)
    d.line([(300, 1900), (860, 940)], fill=(5, 5, 8), width=16)
    sombras = []
    for i in range(25):
        k = i / 4
        sm = _sombra_hombre(0.7 + 0.15 * k)
        sombras.append((sm, int(560 + 15 * k - sm.width / 2), int(1260 - sm.height)))
    base = img.copy()
    d = ImageDraw.Draw(img)
    _paneles(d, 0, W2, gx0, gx1)
    img = _borde_rendija(img, gx0, gx1, 900, 700)
    return img, dict(sombras=sombras, fondo=base, gap=(gx0, gx1))


# ---------------- 7. Primer plano de Valeria con lágrimas ----------------
LAGRIMAS = ((500, 920), (700, 920))
NC_C = (600, 900)


def nina_cerca():
    img = vgrad(W2, H2, (5, 5, 9), (3, 3, 6))
    parts = []
    cx, cy = NC_C
    r = capa(parts, RIZOS)
    rizos(r, cx, cy - 40, 300, seed=7, abajo=0.55)
    p = capa(parts, AMARILLO)
    p.polygon([(cx - 380, 1350), (cx + 380, 1350), (cx + 470, H2), (cx - 470, H2)], fill=255)
    p.ellipse([cx - 380, 1230, cx + 380, 1480], fill=255)
    f = capa(parts, PIEL)
    f.ellipse([cx - 220, cy - 220, cx + 220, cy + 280], fill=255)
    f.rectangle([cx - 80, cy + 200, cx + 80, cy + 380], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((cx - 240, 1500), (cx + 60, 1560), (cx + 280, 1470), (cx - 100, 1760), (cx + 220, 1800)):
        estrella(e, x, y, 30, 255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex, ey in LAGRIMAS:  # blancos de los ojos (el iris se anima)
        pts = [(ex + 75 * math.cos(a), ey - 20 + 42 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
        d.polygon(pts, fill=(205, 208, 222))
        d.line(pts[20:40] + [pts[0]], fill=(30, 20, 18), width=8)
        d.line([(ex - 70, ey + 26), (ex + 70, ey + 26)], fill=(170, 190, 225), width=5)
        sg = 1 if ex < 600 else -1
        d.line([(ex - 65 * sg, ey - 108), (ex, ey - 122), (ex + 60 * sg, ey - 145)], fill=(60, 40, 28), width=14)
    mapa = mapa_luz(0.2, [(cx + 260, 950, 260, 1100, 1.0)])
    img = iluminar(img, mapa)
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([1110, 0, 1122, H2], fill=(120, 145, 200))
    img = glow(ImageChops.add(img, lay), lay, 30, 0.8)
    img = borde(img, u, (1, 0), (130, 160, 220), 7, 1.0, 3)
    # manga de suéter gris de la mamá apretándola, con pliegues y borde de luz fuerte
    bp = []
    b = capa(bp, (58, 60, 68))
    b.rounded_rectangle([-80, 1610, cx + 330, 1800], 90, fill=255)
    hm = capa(bp, (112, 90, 84))
    hm.ellipse([cx + 260, 1600, cx + 420, 1760], fill=255)
    for k in range(4):
        hm.rounded_rectangle([cx + 360, 1610 + k * 34, cx + 450, 1640 + k * 34], 14, fill=255)
    img, ub = rellenar(img, bp)
    d = ImageDraw.Draw(img)
    for x in (120, 260, 420, 560):
        d.arc([x - 60, 1640, x + 60, 1780], 250, 300, fill=(32, 33, 40), width=6)
    d.rounded_rectangle([cx + 230, 1615, cx + 290, 1795], 20, fill=(48, 50, 58))   # puño
    img = borde(img, ub, (1, -1), (150, 175, 230), 8, 1.5, 3)
    fac = [float(mapa[ey - 20, ex]) for ex, ey in LAGRIMAS]
    return img, dict(fac=fac, fac_boca=float(mapa[cy + 175, cx]))


# ---------------- 9. Puerta abierta: policía en contraluz ----------------
def policia():
    img = vgrad(W2, H2, (14, 14, 22), (5, 5, 8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 190, H2], fill=(3, 3, 5)); d.rectangle([1000, 0, W2, H2], fill=(3, 3, 5))
    for x in (40, 120, 1050, 1130):
        d.polygon([(x - 50, 0), (x + 50, 0), (x + 70, 700), (x - 70, 700)], fill=(6, 6, 9))
    parts = []
    cx = 600
    b = capa(parts, (8, 9, 14))
    b.polygon([(cx - 110, 880), (cx + 110, 880), (cx + 300, 960), (cx + 330, H2), (cx - 330, H2), (cx - 300, 960)], fill=255)
    b.ellipse([cx - 85, 680, cx + 85, 880], fill=255)
    b.ellipse([cx - 150, 640, cx + 150, 700], fill=255)
    b.rectangle([cx - 92, 668, cx + 92, 726], fill=255)
    b.chord([cx - 110, 700, cx + 110, 760], 0, 180, fill=255)
    b.rounded_rectangle([cx - 270, 980, cx - 200, 1080], 12, fill=255)
    b.line([(cx - 235, 980), (cx - 235, 900)], fill=255, width=8)
    b.polygon([(cx + 230, 960), (cx + 300, 990), (810, 905), (790, 845)], fill=255)   # brazo a la altura del pecho
    b.rounded_rectangle([770, 835, 840, 895], 14, fill=255)                             # linterna
    img, u = rellenar(img, parts)
    img = borde(img, u, None, (170, 170, 200), 6, 1.0, 3)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 150, 1010), (cx - 120, 990), (cx - 95, 1010), (cx - 105, 1050), (cx - 135, 1050)], fill=(150, 140, 90))
    d.ellipse([cx - 14, 680, cx + 14, 708], fill=(150, 140, 90))
    # puertas del clóset en primer plano (se abren con el flag `abrir`)
    puerta = Image.new("RGB", (W2 // 2 + 20, H2), (9, 9, 13))
    pd = ImageDraw.Draw(puerta)
    for y in range(0, H2, 54):
        pd.polygon([(0, y), (puerta.width, y), (puerta.width, y + 30), (0, y + 38)], fill=(4, 4, 7))
        pd.line([(0, y + 38), (puerta.width, y + 30)], fill=(19, 21, 29), width=3)
    return img, dict(puerta=puerta)


# ---------------- 10. El padre con el cartel DESAPARECIDA ----------------
# ---------------- 10. El padre con el cartel DESAPARECIDA ----------------
def _foto_valeria(w, h):
    im = Image.new("RGB", (w, h), (70, 78, 92))
    parts = []
    r = capa(parts, RIZOS)
    rizos(r, w // 2, int(h * 0.42), int(w * 0.26), seed=11)
    p = capa(parts, (225, 180, 40))
    p.ellipse([w * 0.1, h * 0.72, w * 0.9, h * 1.3], fill=255)
    f = capa(parts, (200, 160, 140))
    f.ellipse([w * 0.31, h * 0.3, w * 0.69, h * 0.72], fill=255)
    big = Image.new("RGB", (W2, H2), (70, 78, 92)); big.paste(im, (0, 0))
    big, _ = rellenar(big, parts)
    im = big.crop((0, 0, w, h))
    d = ImageDraw.Draw(im)
    estrella(d, w * 0.38, h * 0.88, w * 0.05, (255, 240, 150))
    d.ellipse([w * 0.40, h * 0.46, w * 0.45, h * 0.51], fill=(30, 20, 15)); d.ellipse([w * 0.55, h * 0.46, w * 0.60, h * 0.51], fill=(30, 20, 15))
    d.arc([w * 0.42, h * 0.52, w * 0.58, h * 0.64], 20, 160, fill=(120, 50, 50), width=4)
    return im



def padre_cartel():
    img = vgrad(W2, H2, (12, 12, 20), (5, 5, 8))
    parts = []
    cx = 690
    j = capa(parts, CHAQUETA)
    j.polygon([(cx - 120, 860), (cx + 120, 860), (cx + 330, 950), (cx + 380, H2), (cx - 380, H2), (cx - 330, 950)], fill=255)
    c = capa(parts, (120, 96, 88))
    c.ellipse([cx - 92, 620, cx + 92, 870], fill=255)
    h = capa(parts, (14, 12, 12))
    h.chord([cx - 96, 600, cx + 96, 760], 180, 360, fill=255)
    for k in range(7):
        h.polygon([(cx - 90 + k * 28, 640), (cx - 70 + k * 28, 588 + (k % 2) * 14), (cx - 52 + k * 28, 640)], fill=255)
    bb = capa(parts, (70, 56, 50))  # barba de días, clara (no pasamontañas)
    bb.chord([cx - 92, 700, cx + 92, 875], 15, 165, fill=255)
    po = capa(parts, (6, 6, 9))
    po.ellipse([-260, 820, 330, 2300], fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    rr = random.Random(31)
    for _ in range(260):  # punteado de la barba
        a = rr.uniform(0.3, math.pi - 0.3); rad = rr.uniform(0.55, 1.0)
        x, y = cx + 88 * rad * math.cos(a), 787 + 85 * rad * math.sin(a)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(46, 36, 33))
    d.rectangle([cx - 34, 812, cx + 34, 832], fill=(105, 84, 78))  # piel alrededor de la boca
    for ex in (cx - 40, cx + 40):
        d.ellipse([ex - 22, 728, ex + 22, 752], fill=(25, 18, 18))
        d.ellipse([ex - 4, 734, ex + 6, 744], fill=(220, 225, 240))
        d.arc([ex - 28, 746, ex + 28, 780], 15, 165, fill=(70, 48, 56), width=8)  # ojeras marcadas
    d.line([(cx - 64, 712), (cx - 16, 700)], fill=(30, 22, 20), width=7); d.line([(cx + 16, 700), (cx + 64, 712)], fill=(30, 22, 20), width=7)
    d.line([(cx - 36, 758), (cx - 40, 800)], fill=(170, 195, 230), width=3)
    d.arc([cx - 30, 812, cx + 30, 842], 200, 340, fill=(40, 26, 26), width=6)
    d.polygon([(cx - 60, 860), (cx, 930), (cx + 60, 860), (cx, 880)], fill=(4, 4, 6))
    pw, phh = 520, 660
    cart = Image.new("RGB", (pw, phh), (205, 200, 188))
    cd = ImageDraw.Draw(cart)
    cd.text((pw // 2, 70), "DESAPARECIDA", font=font("DejaVuSans-Bold.ttf", 56), fill=(185, 20, 20), anchor="mm")
    cd.text((pw // 2, 135), "VALERIA · 6 AÑOS", font=font("DejaVuSans-Bold.ttf", 36), fill=(30, 30, 30), anchor="mm")
    cart.paste(_foto_valeria(240, 265), (140, 175))
    for k in range(4):
        cd.rectangle([60, 475 + k * 34, pw - 60 - k * 50, 492 + k * 34], fill=(120, 118, 112))
    rr = random.Random(12)
    for _ in range(9):
        x0, y0 = rr.randint(0, pw), rr.randint(0, phh)
        x1, y1 = rr.randint(0, pw), rr.randint(0, phh)
        cd.line([(x0, y0), (x1, y1)], fill=(160, 155, 145), width=3)
        cd.line([(x0 + 3, y0 + 3), (x1 + 3, y1 + 3)], fill=(230, 226, 215), width=2)
    cart = cart.convert("RGBA").rotate(-5, resample=Image.BICUBIC, expand=True)
    img.paste(cart, (cx - 320, 920), cart)
    d = ImageDraw.Draw(img)
    for (x, y) in ((cx - 330, 1250), (cx + 200, 1230)):
        d.rounded_rectangle([x, y, x + 80, y + 120], 30, fill=(105, 84, 78))
    img = iluminar(img, mapa_luz(0.22, [(cx - 60, 1220, 420, 420, 0.95), (cx, 760, 220, 200, 0.55)]))
    return borde(img, u, (-1, -0.3), (140, 150, 190), 6, 0.9, 3)


# ---------------- 11. La mujer esposada; Valeria mira atrás desde los brazos del padre ----------------
ESP_FX = 870
ESP_OJOS = ((ESP_FX - 212, 871), (ESP_FX - 162, 871))
ESP_M = (470, 1.35, 2050)


def _esp_T(x, y):
    mx, kz, yb = ESP_M
    return (mx + (x - mx) * kz, yb + (y - yb) * kz)


def esposada():
    img = vgrad(W2, H2, (8, 8, 14), (4, 4, 7))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([660, 420, 1060, 1700], fill=(95, 100, 125))
    img = glow(ImageChops.add(img, lay), lay, 90, 0.7)
    d = ImageDraw.Draw(img)
    d.rectangle([640, 400, 680, 1720], fill=(4, 4, 6)); d.rectangle([1040, 400, 1080, 1720], fill=(4, 4, 6))
    d.rectangle([0, 1700, W2, H2], fill=(6, 6, 9))
    parts = []
    fx = ESP_FX
    j = capa(parts, CHAQUETA)
    j.polygon([(fx - 100, 760), (fx + 100, 760), (fx + 230, 840), (fx + 250, 1720), (fx - 250, 1720), (fx - 230, 840)], fill=255)
    j.ellipse([fx - 85, 560, fx + 85, 770], fill=255)
    bb = capa(parts, (20, 16, 15))
    bb.chord([fx - 85, 600, fx + 85, 780], 10, 170, fill=255)
    pj = capa(parts, AMARILLO)  # Valeria: cuerpo, brazo al cuello del padre, piernas colgando
    pj.polygon([(fx - 240, 950), (fx - 60, 930), (fx + 10, 1180), (fx - 40, 1290), (fx - 210, 1260)], fill=255)
    pj.polygon([(fx - 120, 950), (fx - 90, 905), (fx - 10, 850), (fx + 15, 885), (fx - 60, 985)], fill=255)  # brazo que rodea el cuello
    pj.polygon([(fx - 200, 1250), (fx - 140, 1250), (fx - 150, 1430), (fx - 200, 1430)], fill=255)
    pj.polygon([(fx - 120, 1260), (fx - 60, 1260), (fx - 70, 1410), (fx - 120, 1410)], fill=255)
    pe = capa(parts, PIEL)
    pe.ellipse([fx - 215, 1420, fx - 140, 1460], fill=255); pe.ellipse([fx - 135, 1400, fx - 60, 1440], fill=255)
    ab = capa(parts, CHAQUETA)  # brazo del padre cruzado debajo de ella
    ab.rounded_rectangle([fx - 260, 1200, fx + 90, 1290], 40, fill=255)
    r = capa(parts, RIZOS)
    rizos(r, fx - 160, 850, 95, seed=13)
    c = capa(parts, PIEL)
    c.ellipse([fx - 250, 810, fx - 110, 960], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((fx - 160, 1030), (fx - 60, 1130), (fx - 140, 1210)):
        estrella(e, x, y, 20, 255)
    mx, kz, yb = ESP_M
    T = _esp_T
    def P(pts): return [T(x, y) for x, y in pts]
    pl = capa(parts, (10, 10, 14))
    pl.polygon(P([(mx - 120, 1820), (mx + 60, 1800), (mx + 250, 1900), (mx + 250, 1990), (mx + 40, 1990), (mx - 150, 1990)]), fill=255)
    pl.polygon(P([(mx - 150, 1960), (mx + 250, 1950), (mx + 260, 2010), (mx - 230, 2010)]), fill=255)
    m = capa(parts, SUETER)
    m.polygon(P([(mx - 70, 1450), (mx + 70, 1440), (mx + 120, 1520), (mx + 110, 1700), (mx + 70, 1850), (mx - 150, 1860), (mx - 160, 1600), (mx - 120, 1500)]), fill=255)
    m.polygon(P([(mx - 120, 1520), (mx - 60, 1530), (mx - 150, 1760), (mx - 215, 1760)]), fill=255)
    hm = capa(parts, PELO_M)
    x0, y0 = T(mx - 60, 1300); x1, y1 = T(mx + 90, 1460)
    hm.ellipse([x0, y0, x1, y1], fill=255)
    bx, by = T(mx - 55, 1300)
    mono(hm, bx, by, 48 * kz, seed=14)
    fm = capa(parts, (90, 74, 72))
    fm.polygon(P([(mx + 50, 1320), (mx + 95, 1370), (mx + 112, 1410), (mx + 96, 1420), (mx + 100, 1440), (mx + 80, 1462), (mx + 40, 1460)]), fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex, ey in ESP_OJOS:
        d.ellipse([ex - 14, ey - 12, ex + 14, ey + 12], fill=(200, 205, 220))
    d.arc([fx - 205, 910, fx - 155, 938], 200, 340, fill=(90, 50, 50), width=4)
    img = iluminar(img, mapa_luz(0.55, [(fx - 180, 890, 170, 150, 0.8)]))
    img = borde(img, u, None, (150, 155, 185), 6, 1.0, 3)
    d = ImageDraw.Draw(img)
    esposas = [T(mx - 190, 1745), T(mx - 175, 1795)]
    for (x, y) in esposas:
        d.ellipse([x - 44, y - 30, x + 44, y + 30], outline=(185, 195, 215), width=10)
    d.line([T(mx - 188, 1760), T(mx - 178, 1778)], fill=(185, 195, 215), width=8)
    return img, dict(esposas=esposas)


# ---------------- 12. Recuerdo: el parque y el helado (8 meses antes) ----------------
def recuerdo_parque():
    img = vgrad(W2, H2, (150, 158, 170), (105, 108, 112))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([820, 220, 1060, 460], fill=(70, 50, 25))  # sol tibio (único foco)
    img = glow(ImageChops.add(img, lay), lay, 160, 1.0)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1000, W2, H2], fill=(92, 98, 92))
    for x in range(-40, W2, 70):  # pasto
        d.line([(x, 1000), (x + 20, 980)], fill=(84, 90, 84), width=4)
    c = (52, 56, 64)  # columpio en silueta al fondo
    d.line([(120, 980), (230, 420)], fill=c, width=16); d.line([(340, 980), (230, 420)], fill=c, width=16)
    d.line([(230, 420), (560, 420)], fill=c, width=14)
    d.line([(460, 980), (560, 420)], fill=c, width=16)
    d.line([(330, 425), (330, 760)], fill=c, width=4); d.line([(420, 425), (420, 760)], fill=c, width=4)
    d.rectangle([315, 760, 435, 778], fill=c)
    parts = []
    cx = 600  # Valeria de espaldas
    v = capa(parts, (170, 145, 72))
    v.polygon([(cx - 95, 640), (cx + 95, 640), (cx + 150, 980), (cx - 150, 980)], fill=255)
    pi = capa(parts, (150, 125, 110))
    pi.rectangle([cx - 60, 975, cx - 25, 1060], fill=255); pi.rectangle([cx + 25, 975, cx + 60, 1060], fill=255)
    pi.polygon([(cx + 85, 660), (cx + 115, 650), (cx + 175, 580), (cx + 150, 565)], fill=255)  # brazo con el helado
    r = capa(parts, (82, 60, 44))
    rizos(r, cx, 580, 78, seed=21, abajo=0.9)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for x, y in ((cx - 60, 760), (cx + 40, 850), (cx - 20, 930)):
        estrella(d, x, y, 14, (210, 190, 120))
    d.polygon([(cx + 150, 560), (cx + 190, 560), (cx + 170, 610)], fill=(170, 130, 80))  # cono
    d.ellipse([cx + 140, 505, cx + 200, 565], fill=(225, 190, 195))  # bola de helado
    img = borde(img, u, (1, -1), (230, 205, 160), 5, 0.8, 3)
    mano = Image.new("RGBA", (520, 120), (0, 0, 0, 0))  # mano de mujer con manga de suéter gris (entra por la izquierda)
    md = ImageDraw.Draw(mano)
    md.rounded_rectangle([0, 20, 380, 110], 40, fill=(95, 97, 105, 255))
    md.ellipse([350, 10, 470, 110], fill=(165, 140, 128, 255))
    for k in range(4):
        md.rounded_rectangle([430, 14 + k * 22, 515, 32 + k * 22], 9, fill=(165, 140, 128, 255))
    return img, dict(mano=mano, hombro=(cx - 60, 700), gota=(cx + 170, 565))


# ---------------- 13. Valeria tranquila, sobre el hombro del padre ----------------
CALMA_OJOS = ((520, 860), (680, 860))


def nina_calma():
    img = vgrad(W2, H2, (10, 10, 16), (4, 4, 7))
    parts = []
    cx, cy = 600, 880
    j = capa(parts, CHAQUETA)  # hombro del padre en primer plano
    j.ellipse([-200, 1150, 1400, 2600], fill=255)
    r = capa(parts, RIZOS)
    rizos(r, cx, cy - 40, 250, seed=7, abajo=0.5)
    p = capa(parts, AMARILLO)
    p.ellipse([cx - 300, 1120, cx + 300, 1400], fill=255)
    f = capa(parts, PIEL)
    f.ellipse([cx - 185, cy - 190, cx + 185, cy + 210], fill=255)
    f.rectangle([cx - 70, cy + 150, cx + 70, cy + 280], fill=255)
    e = capa(parts, ESTRELLA_C)
    estrella(e, cx - 150, 1230, 24, 255); estrella(e, cx + 140, 1260, 24, 255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex, ey in CALMA_OJOS:  # mirada a cámara, serena (sin lágrimas)
        pts = [(ex + 58 * math.cos(a), ey + 26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
        d.polygon(pts, fill=(205, 208, 222))
        d.ellipse([ex - 24, ey - 24, ex + 24, ey + 24], fill=(70, 45, 28))
        d.ellipse([ex - 11, ey - 11, ex + 11, ey + 11], fill=(8, 6, 6))
        d.ellipse([ex - 18, ey - 18, ex - 8, ey - 8], fill=(250, 250, 255))
        d.line([(ex - 60, ey - 6), (ex - 30, ey - 24), (ex + 30, ey - 24), (ex + 60, ey - 6)], fill=(30, 20, 18), width=9)  # párpado relajado
        d.line([(ex - 50, ey - 75), (ex + 50, ey - 78)], fill=(60, 40, 28), width=12)  # cejas rectas, tranquilas
    d.line([(cx - 55, cy + 125), (cx + 20, cy + 128), (cx + 60, cy + 116)], fill=(110, 55, 55), width=7)  # media sonrisa apenas
    img = iluminar(img, mapa_luz(0.42, [(cx, cy, 300, 320, 0.7)]))
    img = borde(img, u, None, (150, 150, 190), 6, 1.0, 3)
    piel = img.getpixel((cx, cy - 120))
    return img, dict(piel=piel)


# ---------------- 8. Macro de la perilla con línea de luz ----------------
PERILLA_C = (650, 900)


def perilla():
    img = vgrad(W2, H2, (14, 11, 10), (7, 6, 6))
    d = ImageDraw.Draw(img)
    rr = random.Random(9)
    for _ in range(60):
        x = rr.randint(0, W2)
        d.line([(x, 0), (x + rr.randint(-30, 30), H2)], fill=(18, 14, 12), width=rr.randint(1, 4))
    d.rectangle([0, 0, 170, H2], fill=(4, 4, 6))
    cx, cy = PERILLA_C
    d.ellipse([cx - 330, cy - 330, cx + 330, cy + 330], fill=(30, 24, 17), outline=(60, 48, 32), width=8)
    img = iluminar(img, mapa_luz(0.35, [(200, cy, 500, 900, 0.9)]))
    k = Image.new("RGBA", (560, 560), (0, 0, 0, 0))
    kd = ImageDraw.Draw(k)
    for i in range(60):
        rad = 250 - i * 3.6
        c = 55 + i * 1.6
        kd.ellipse([280 - rad - i, 280 - rad - i * 0.7, 280 + rad - i, 280 + rad - i * 0.7], fill=(int(c), int(c * 0.8), int(c * 0.5), 255))
    kd.rounded_rectangle([110, 245, 450, 315], 30, fill=(40, 30, 18, 255), outline=(170, 140, 90, 255), width=6)  # barra para girar
    kd.ellipse([262, 262, 298, 298], fill=(15, 12, 8, 255))
    return img, dict(perilla=k, centro=(cx, cy))



# =====================================================================
#  Animación dentro de la escena (se llama en cada cuadro, sobre el lienzo grande)
#  info: dict(ts, p, tt, flags, pasos=[tiempos de pasos], sombra=N, habla=(inicio, duración de la voz))
# =====================================================================
_MANO_GUANTE = None


def _mano_guante():
    """Mano enguantada en silueta con borde azul (entra por el hueco del vidrio)."""
    global _MANO_GUANTE
    if _MANO_GUANTE is None:
        m = Image.new("L", (300, 300), 0)
        d = ImageDraw.Draw(m)
        d.polygon([(0, 0), (70, 0), (190, 150), (150, 190)], fill=255)  # antebrazo
        d.ellipse([140, 130, 240, 230], fill=255)                       # palma
        for k, (dx, dy) in enumerate(((60, 20), (70, 45), (62, 70), (45, 88))):
            d.line([(200, 160 + k * 14), (200 + dx, 160 + k * 14 + dy)], fill=255, width=24)
        rim = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m)
        out = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        out.paste((110, 140, 210, 255), (0, 0), rim)
        out.paste((5, 5, 9, 255), (0, 0), m)
        _MANO_GUANTE = out.resize((210, 210), Image.LANCZOS)
    return _MANO_GUANTE


def _ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    h0, hd = info.get("habla", (0.0, 1.0))
    if nombre == "rendija_ojos":
        im = base.copy(); d = ImageDraw.Draw(im)
        dx = 20 * math.tanh(4 * math.sin(tt * 2.3))   # la mirada salta de un lado a otro (pánico: blanco arriba y abajo)
        parpado = (tt % 3.0) < 0.14
        for ex, ey in OJOS:
            if parpado:
                pts = [(ex + 64 * math.cos(a), ey + (32 if math.sin(a) > 0 else 42) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
                d.polygon(pts, fill=(130, 108, 102)); d.line([(ex - 62, ey + 4), (ex + 62, ey + 4)], fill=(20, 14, 16), width=6)
                continue
            d.ellipse([ex + dx - 20, ey - 20, ex + dx + 20, ey + 20], fill=(28, 22, 20))
            d.ellipse([ex + dx - 9, ey - 9, ex + dx + 9, ey + 9], fill=(3, 3, 4))
            d.ellipse([ex + dx - 10, ey - 12, ex + dx - 2, ey - 4], fill=(235, 240, 255))
        k = 1 + 0.08 * math.sin(tt * 13.7) * math.sin(tt * 5.1)   # la luz de la rendija tiembla ±8 %
        a = np.asarray(im.crop((420, 0, 770, H2)), np.float32) * k
        im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (420, 0))
        return im
    if nombre == "cocina" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        hx, hy = extra["hueco"]
        rr = random.Random(21)
        if "vidrio" in flags:
            for i in range(30):
                t0 = rr.uniform(0, 0.25); vx = rr.uniform(-260, 260); s = rr.uniform(6, 18)
                x0, y0 = hx + rr.uniform(-80, 80), hy + rr.uniform(-60, 60)
                t = ts - t0
                if t < 0: continue
                y = min(1070, y0 + 2600 * t * t); x = x0 + vx * min(t, math.sqrt(max(0, (1070 - y0) / 2600)))
                a = t * rr.uniform(8, 20)
                d.polygon([(x + s * math.cos(a + k * 2.1), y + s * math.sin(a + k * 2.1)) for k in range(3)], fill=(170, 190, 235))
            # una mano enguantada entra despacio por el hueco hacia el pestillo
            q = _ease((p - 0.25) / 0.75)
            if q > 0:   # solo se ve dentro de la ventana
                mg = _mano_guante()
                sx, sy = hx - 300, hy - 260
                tx, ty = 600 - 205, 795 - 190
                win = im.crop((324, 404, 876, 956))
                win.paste(mg, (int(sx + (tx - sx) * q) - 324, int(sy + (ty - sy) * q) - 404), mg)
                im.paste(win, (324, 404))
        d.rectangle([580, 785, 622, 812], fill=(70, 80, 105))   # pestillo
        for i, (x, y) in enumerate(extra["vidrios"]):
            b = math.sin(tt * (3 + i % 5) + i * 1.7)
            if b > 0.75:
                L = 6 + 22 * (b - 0.75) * 4
                d.line([(x - L, y), (x + L, y)], fill=(230, 240, 255), width=3); d.line([(x, y - L), (x, y + L)], fill=(230, 240, 255), width=3)
        return im
    if nombre == "pasillo_huida" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        ph = 2 * math.pi * 1.8 * tt   # ciclo de paso: muslo y pantorrilla
        for side, off in ((-1, 0.0), (1, math.pi)):
            hipx, hipy = PAS_CX + side * 75, 1490
            kx, ky = hipx + 70 * math.sin(ph + off), hipy + 270
            fx, fy = kx + 55 * math.sin(ph + off - 1.2), ky + 300 - 30 * max(0, math.sin(ph + off))
            for w, c in ((112, (90, 115, 170)), (100, (6, 6, 9))):
                d.line([(hipx, hipy), (kx, ky), (fx, fy)], fill=c, width=w, joint="curve")
        sm = extra["sombra"]
        im.paste((2, 2, 4), (int(-420 + 620 * _ease(p)), H2 - sm.height + 300), sm)   # sombra del intruso, desde abajo a la izquierda
        return im
    if nombre == "closet_abrazo" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        if (tt % 2.2) < 0.13:   # Valeria parpadea
            for ex, ey in CL_OJOS:
                d.ellipse([ex - 32, ey - 22, ex + 32, ey + 22], fill=extra["piel"])
                d.line([(ex - 30, ey + 4), (ex + 30, ey + 4)], fill=(30, 20, 18), width=5)
        u = (tt % 3.4) / 0.9   # sombra de pies que pasa por la línea de luz de la puerta
        if u < 1:
            for k in range(2):
                yc = 1250 + 900 * (u - 0.25 * k)
                d.rectangle([CL_LINEA - 22, yc - 110, CL_LINEA + 22, yc + 110], fill=(4, 4, 7))
        return im
    if nombre == "celular_cara" and extra:
        im = base.copy()
        pg = extra["pulgar"]; x, y = extra["pos"]
        im.paste(pg, (int(x + 4 * math.sin(tt * 37)), int(y + 4 * math.sin(tt * 29 + 1))), pg)   # el pulgar tiembla
        return im
    if nombre == "rendija_escalera" and extra:
        im = extra["fondo"].copy()
        pasos = info.get("pasos", [])
        n = float(info.get("sombra", 0))
        k = sum(1 for t in pasos if ts >= t)
        if k:
            n += k - 1 + min(1.0, (ts - pasos[k - 1]) / 0.25)
        if "sombra_avanza" in flags:     # sigue creciendo hasta tapar la rendija
            n += 3 * _ease(p)
        idx = int(round(min(6, max(0, n)) * 4))
        sm, sx, sy = extra["sombras"][idx]
        gx0, gx1 = extra["gap"]
        im.paste((4, 5, 9), (sx, sy), sm)
        im.paste(base.crop((0, 0, gx0 + 1, H2)), (0, 0))
        im.paste(base.crop((gx1, 0, W2, H2)), (gx1, 0))
        return im
    if nombre == "nina_cerca" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        dx = 30
        if "mirar_frente" in flags:   # al decir "Mamá" mira al frente
            dx = 30 * (1 - _ease((ts - h0) / 0.25))
        for (ex, ey), f in zip(LAGRIMAS, extra["fac"]):
            c = lambda col: tuple(int(v * f) for v in col)
            d.ellipse([ex + dx - 35, ey - 58, ex + dx + 35, ey + 12], fill=c((70, 45, 28)))
            d.ellipse([ex + dx - 16, ey - 40, ex + dx + 16, ey - 8], fill=(8, 6, 6))
            d.ellipse([ex + dx + 2, ey - 46, ex + dx + 18, ey - 30], fill=(250, 250, 255))
        for i, (ex, ey) in enumerate(LAGRIMAS):
            t = ((tt + i * 1.1) % 2.6) / 2.6
            y = ey + 30 + t * 260
            d.ellipse([ex - 10 - i * 20, y - 14, ex + 4 - i * 20, y + 10], fill=(185, 205, 240))
        cx, cy = NC_C; fb = extra["fac_boca"]
        j = 3 * math.sin(tt * 55)   # el labio inferior tiembla
        d.arc([cx - 70, cy + 140, cx + 70, cy + 210], 200, 340, fill=tuple(int(v * fb) for v in (90, 50, 50)), width=8)
        d.arc([cx - 45, cy + 196 + j, cx + 45, cy + 226 + j], 200, 340, fill=tuple(int(v * fb) for v in (120, 70, 70)), width=6)
        return im
    if nombre == "perilla" and extra:
        im = base.copy()
        e = _ease(p)
        k = extra["perilla"].rotate(-80 * e + 2 * math.sin(tt * 40) * e, resample=Image.BICUBIC)
        cx, cy = extra["centro"]
        im.paste(k, (cx - 280, cy - 280), k)
        d = ImageDraw.Draw(im)
        d.ellipse([cx - 190, cy - 180, cx - 90, cy - 110], fill=(200, 175, 120))
        w = 4 + 40 * e
        d.rectangle([170 - w / 2, 0, 170 + w / 2, H2], fill=(150, 170, 220))
        d.rectangle([170 - w / 6, 0, 170 + w / 6, H2], fill=(235, 240, 255))
        return im
    if nombre == "policia" and extra:
        if "abrir" not in flags: return base
        im = base.copy()
        o = _ease(p / 0.3)   # las puertas del clóset se abren a los lados
        pu = extra["puerta"]
        im.paste(pu, (int(-pu.width * o) - 20, 0)); im.paste(pu, (int(W2 // 2 - 20 + pu.width * o) + 20, 0))
        return im
    if nombre == "esposada" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        q = _ease((p - 0.35) / 0.25) if "mirar" in flags else 0.0   # la mirada pasa del padre a la mamá
        dx, dy = 6 - 13 * q, -2 + 7 * q
        for ex, ey in ESP_OJOS:
            d.ellipse([ex + dx - 8, ey + dy - 8, ex + dx + 8, ey + dy + 8], fill=(20, 14, 10))
            d.ellipse([ex + dx - 5, ey + dy - 6, ex + dx - 1, ey + dy - 2], fill=(240, 240, 255))
        w = math.sin(2 * math.pi * 1.25 * tt)   # brillo rojo/azul en las esposas, al ritmo de la patrulla
        col = (255, 70, 70) if w > 0 else (90, 130, 255)
        for (x, y) in extra["esposas"]:
            d.arc([x - 44, y - 30, x + 44, y + 30], 200, 320, fill=col, width=5)
        return im
    if nombre == "recuerdo_parque" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        mn = extra["mano"]; hx, hy = extra["hombro"]
        q = _ease(p / 0.6)
        im.paste(mn, (int(-mn.width + (hx - 500 + mn.width) * q), hy - 60), mn)
        gx, gy = extra["gota"]
        t = (tt % 1.2)
        y = gy + 20 + 500 * t * t
        if y < 990: d.ellipse([gx - 7, y - 10, gx + 7, y + 10], fill=(225, 190, 195))   # gota que cae en bucle
        return im
    if nombre == "nina_calma" and extra:
        tb = h0 + hd - 0.55   # un solo parpadeo lento al decir "enseñaste"
        f = math.sin(math.pi * (ts - tb) / 0.5) if 0 <= ts - tb <= 0.5 else 0.0
        if f <= 0: return base
        im = base.copy(); d = ImageDraw.Draw(im)
        for ex, ey in CALMA_OJOS:
            d.rectangle([ex - 62, ey - 32, ex + 62, ey - 32 + 62 * f], fill=extra["piel"])
            d.line([(ex - 60, ey - 32 + 62 * f), (ex + 60, ey - 32 + 62 * f)], fill=(30, 20, 18), width=8)
        return im
    return base


# foco de interés por escena (segundo encuadre de los segmentos largos y cam:foco)
FOCO = {"rendija_ojos": (598, 905), "cocina": (560, 740), "pasillo_huida": (520, 1050), "closet_abrazo": (580, 820),
        "celular_cara": (640, 820), "rendija_escalera": (595, 900), "nina_cerca": (600, 900), "perilla": (560, 950),
        "policia": (600, 900), "padre_cartel": (650, 1010), "esposada": (690, 880), "recuerdo_parque": (600, 650),
        "nina_calma": (600, 820), "clock": (594, 1000),
        "nursery": (500, 1200), "woman": (700, 1100), "hall": (594, 1020), "door": (600, 1100), "monitor": (594, 840),
        "candle": (600, 1000), "photo": (594, 1056), "phone": (594, 1000), "fridge": (550, 1000), "mirror": (594, 950), "crib": (594, 1000)}

# de dónde sale la linterna en cada escena (coordenadas del lienzo) y cuánto barre
LINTERNA = {"policia": ((805, 865), 110), "padre_cartel": ((620, 1180), 160)}
