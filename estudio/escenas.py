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
    # figuras
    parts = []
    cx = 600
    m = capa(parts, (6, 6, 9))  # piernas
    m.polygon([(cx - 120, 1500), (cx - 20, 1500), (cx - 60, H2), (cx - 170, H2)], fill=255)
    m.polygon([(cx + 10, 1500), (cx + 120, 1500), (cx + 190, 2000), (cx + 90, 2030)], fill=255)
    s = capa(parts, SUETER)  # suéter grande
    s.polygon([(cx - 95, 960), (cx + 95, 960), (cx + 230, 1030), (cx + 250, 1560), (cx - 250, 1560), (cx - 230, 1030)], fill=255)
    s.polygon([(cx + 215, 1040), (cx + 300, 1300), (cx + 250, 1420), (cx + 170, 1300)], fill=255)
    h = capa(parts, PELO_M)  # cabeza + moño
    h.ellipse([cx - 72, 800, cx + 72, 975], fill=255)
    mono(h, cx + 10, 775, 52)
    r = capa(parts, RIZOS)  # cabeza de Valeria en el hombro
    rizos(r, cx - 150, 1010, 70, seed=3)
    p = capa(parts, AMARILLO)  # pijama amarilla
    p.polygon([(cx - 210, 1060), (cx - 80, 1050), (cx + 130, 1250), (cx + 200, 1420), (cx + 120, 1470), (cx - 40, 1330), (cx - 200, 1200)], fill=255)
    a = capa(parts, SUETER)  # brazo de la mujer sosteniéndola
    a.polygon([(cx - 240, 1240), (cx + 150, 1300), (cx + 160, 1380), (cx - 230, 1330)], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((cx - 120, 1130), (cx + 20, 1210), (cx + 140, 1350), (cx - 40, 1450 - 200)):
        estrella(e, x, y, 18, 255)
    img, u = rellenar(img, parts)
    img = iluminar(img, mapa_luz(0.55, [(vx, 700, 500, 700, 0.6)]))
    img = borde(img, u, None, (120, 150, 215), 6, 1.0, 3)
    return img.filter(ImageFilter.GaussianBlur(0.8))


# ---------------- 4. Dentro del clóset: le tapa la boca ----------------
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
    cx = 560
    s = capa(parts, SUETER)
    s.polygon([(cx - 120, 900), (cx + 120, 900), (cx + 330, 1000), (cx + 380, H2), (cx - 380, H2), (cx - 330, 1000)], fill=255)
    h = capa(parts, PELO_M)
    h.ellipse([cx - 95, 640, cx + 95, 880], fill=255)
    mono(h, cx - 10, 600, 62)
    p = capa(parts, AMARILLO)
    p.polygon([(cx - 210, 1240), (cx + 210, 1240), (cx + 260, H2), (cx - 260, H2)], fill=255)
    r = capa(parts, RIZOS)
    rizos(r, cx + 10, 1050, 150, seed=4)
    c = capa(parts, PIEL)  # cara de Valeria
    c.ellipse([cx - 105, 990, cx + 125, 1260], fill=255)
    m = capa(parts, (130, 104, 98))  # mano de la mamá sobre la boca: palma a la izquierda, dedos hacia la derecha
    m.ellipse([cx - 175, 1110, cx - 40, 1250], fill=255)
    for k, L in enumerate((150, 175, 165, 130)):
        m.rounded_rectangle([cx - 90, 1128 + k * 27, cx - 90 + L, 1152 + k * 27], 12, fill=255)
    a = capa(parts, SUETER)  # antebrazo
    a.polygon([(cx - 380, 1250), (cx - 140, 1150), (cx - 130, 1225), (cx - 360, 1360)], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((cx - 120, 1420), (cx + 90, 1520), (cx - 30, 1700), (cx + 170, 1800)):
        estrella(e, x, y, 24, 255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex in (cx - 30, cx + 70):  # ojos muy abiertos de Valeria
        d.ellipse([ex - 30, 1070, ex + 30, 1110], fill=(190, 192, 205))
        d.ellipse([ex - 4, 1074, ex + 26, 1106], fill=(30, 20, 15))
        d.ellipse([ex + 8, 1078, ex + 16, 1086], fill=(240, 240, 255))
    for k in range(1, 4):
        d.line([(cx - 60, 1128 + k * 27), (cx + 50, 1128 + k * 27)], fill=(85, 66, 62), width=3)
    d.ellipse([cx + 52, 752, cx + 74, 768], fill=(200, 205, 225))  # ojo de la mamá mirando a la puerta
    d.ellipse([cx + 62, 754, cx + 74, 766], fill=(20, 16, 16))
    img = iluminar(img, mapa_luz(0.16, [(cx + 120, 1000, 120, 900, 1.0)]))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([1060, 0, 1072, H2], fill=(120, 145, 200))
    img = glow(ImageChops.add(img, lay), lay, 30, 0.8)
    return borde(img, u, (1, 0), (120, 150, 210), 6, 0.9, 3)


# ---------------- 5. Cara iluminada por el celular (911 sin llamar) ----------------
def celular_cara():
    img = Image.new("RGB", (W2, H2), (2, 2, 4))
    parts = []
    cx, cy = 430, 740
    s = capa(parts, SUETER)
    s.polygon([(cx - 330, 1020), (cx + 60, 940), (cx + 200, 1060), (cx + 300, 1400), (cx + 280, H2), (cx - 400, H2)], fill=255)
    s.polygon([(cx + 140, 1100), (cx + 420, 1130), (cx + 470, 1210), (cx + 180, 1260)], fill=255)  # brazo hacia el celular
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
    # celular
    px0, py0, px1, py1 = 640, 1130, 980, 1780
    ph = Image.new("RGBA", (px1 - px0, py1 - py0), (0, 0, 0, 0))
    pd = ImageDraw.Draw(ph)
    pd.rounded_rectangle([0, 0, px1 - px0 - 1, py1 - py0 - 1], 40, fill=(10, 10, 12, 255))
    pd.rounded_rectangle([14, 14, px1 - px0 - 15, py1 - py0 - 15], 30, fill=(200, 215, 235, 255))
    pd.text(((px1 - px0) // 2, 110), "911", font=font("DejaVuSans-Bold.ttf", 96), fill=(20, 24, 32), anchor="mm")
    for i in range(9):
        x, y = 75 + (i % 3) * 95, 230 + (i // 3) * 95
        pd.ellipse([x - 36, y - 36, x + 36, y + 36], fill=(170, 182, 200))
    pd.ellipse([(px1 - px0) // 2 - 50, 520, (px1 - px0) // 2 + 50, 620], fill=(40, 190, 80))
    ph = ph.rotate(14, resample=Image.BICUBIC, expand=True)
    img.paste(ph, (px0 - 40, py0 - 40), ph)
    d = ImageDraw.Draw(img)
    d.ellipse([735, 1290, 845, 1420], fill=(120, 98, 94))  # pulgar quieto sobre "llamar"
    d.polygon([(700, 1380), (845, 1370), (880, 1620), (660, 1660)], fill=(110, 90, 86))
    img = iluminar(img, mapa_luz(0.1, [(800, 1300, 420, 520, 1.25)]))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).ellipse([620, 1080, 1000, 1700], fill=(40, 55, 80))
    img = glow(img, lay, 120, 1.0)
    return borde(img, u, (1, 1), (150, 175, 220), 7, 1.0, 3)


# ---------------- 6. Por la rendija: la escalera y la sombra del hombre ----------------
ESC_GAP = (380, 810)


def _sombra_hombre(escala):
    w, h = int(300 * escala), int(1000 * escala)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    s = escala
    d.ellipse([110 * s, 0, 200 * s, 120 * s], fill=255)
    d.polygon([(60 * s, 150 * s), (250 * s, 150 * s), (280 * s, 560 * s), (230 * s, 600 * s), (210 * s, 980 * s), (150 * s, 1000 * s),
               (130 * s, 640 * s), (90 * s, 1000 * s), (40 * s, 980 * s), (60 * s, 600 * s), (20 * s, 560 * s)], fill=255)
    return m.filter(ImageFilter.GaussianBlur(6 * s))


def rendija_escalera():
    gx0, gx1 = ESC_GAP
    img = vgrad(W2, H2, (14, 18, 30), (6, 7, 12))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).polygon([(420, 380), (820, 300), (840, 1180), (440, 1240)], fill=(55, 72, 115))
    img = ImageChops.add(img, lay.filter(ImageFilter.GaussianBlur(25)))
    d = ImageDraw.Draw(img)
    # escalones subiendo de abajo-izquierda a arriba-derecha
    for k in range(9):
        y = 1900 - k * 120; x = 300 + k * 70
        d.polygon([(0, y), (x, y), (x, y + 120), (0, y + 120)], fill=(8, 9, 14))
        d.line([(0, y), (x, y)], fill=(60, 75, 115), width=4)
    d.line([(300, 1900), (860, 940)], fill=(5, 5, 8), width=16)  # pasamanos
    sombras = []
    for i in range(17):
        k = i / 4
        sm = _sombra_hombre(0.45 + 0.1 * k)
        sombras.append((sm, int(610 - 35 * k - sm.width / 2), int(1250 - sm.height)))
    base = img.copy()
    d = ImageDraw.Draw(img)
    _paneles(d, 0, W2, gx0, gx1)
    img = _borde_rendija(img, gx0, gx1, 900, 700)
    marco = img
    return marco, dict(sombras=sombras, fondo=base, gap=(gx0, gx1))


# ---------------- 7. Primer plano de Valeria con lágrimas ----------------
LAGRIMAS = ((500, 920), (700, 920))


def nina_cerca():
    img = vgrad(W2, H2, (5, 5, 9), (3, 3, 6))
    parts = []
    cx, cy = 600, 900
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
    b = capa(parts, SUETER)  # brazo de la mamá apretándola
    b.rounded_rectangle([-80, 1610, cx + 330, 1800], 90, fill=255)
    h2 = capa(parts, (120, 96, 90))
    h2.ellipse([cx + 260, 1600, cx + 420, 1760], fill=255)
    for k in range(4):
        h2.rounded_rectangle([cx + 360, 1610 + k * 34, cx + 450, 1640 + k * 34], 14, fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex, ey in LAGRIMAS:  # ojos llorosos mirando a la puerta (derecha)
        pts = [(ex + 75 * math.cos(a), ey - 20 + 42 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
        d.polygon(pts, fill=(205, 208, 222))
        d.ellipse([ex + 5, ey - 58, ex + 75, ey + 18], fill=(70, 45, 28))
        d.ellipse([ex + 24, ey - 40, ex + 56, ey], fill=(8, 6, 6))
        d.ellipse([ex + 44, ey - 46, ex + 60, ey - 30], fill=(250, 250, 255))
        d.line(pts[20:40] + [pts[0]], fill=(30, 20, 18), width=8)
        d.line([(ex - 70, ey + 26), (ex + 70, ey + 26)], fill=(170, 190, 225), width=5)  # borde húmedo
        sg = 1 if ex < 600 else -1  # extremo interior más alto: cejas tristes
        d.line([(ex - 65 * sg, ey - 108), (ex, ey - 122), (ex + 60 * sg, ey - 145)], fill=(60, 40, 28), width=14)
    d.arc([cx - 70, cy + 140, cx + 70, cy + 210], 200, 340, fill=(90, 50, 50), width=8)
    img = iluminar(img, mapa_luz(0.2, [(cx + 260, 950, 260, 1100, 1.0)]))
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([1110, 0, 1122, H2], fill=(120, 145, 200))
    img = glow(ImageChops.add(img, lay), lay, 30, 0.8)
    return borde(img, u, (1, 0), (130, 160, 220), 7, 1.0, 3)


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
    b.ellipse([cx - 150, 640, cx + 150, 700], fill=255)                     # plato de la gorra
    b.rectangle([cx - 92, 668, cx + 92, 726], fill=255)                     # banda
    b.chord([cx - 110, 700, cx + 110, 760], 0, 180, fill=255)               # visera
    b.rounded_rectangle([cx - 270, 980, cx - 200, 1080], 12, fill=255)  # radio al hombro
    b.line([(cx - 235, 980), (cx - 235, 900)], fill=255, width=8)
    b.polygon([(cx + 250, 1000), (cx + 330, 1020), (cx + 210, 1180), (cx + 120, 1140)], fill=255)  # brazo con linterna
    img, u = rellenar(img, parts)
    img = borde(img, u, None, (170, 170, 200), 6, 1.0, 3)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 150, 1010), (cx - 120, 990), (cx - 95, 1010), (cx - 105, 1050), (cx - 135, 1050)], fill=(150, 140, 90))  # placa
    d.ellipse([cx - 14, 680, cx + 14, 708], fill=(150, 140, 90))  # escudo de la gorra
    return img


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
    h = capa(parts, (14, 12, 12))  # pelo corto, despeinado
    h.chord([cx - 96, 600, cx + 96, 760], 180, 360, fill=255)
    for k in range(7):
        h.polygon([(cx - 90 + k * 28, 640), (cx - 70 + k * 28, 588 + (k % 2) * 14), (cx - 52 + k * 28, 640)], fill=255)
    bb = capa(parts, (64, 50, 46))  # barba de días
    bb.chord([cx - 92, 680, cx + 92, 875], 15, 165, fill=255)
    po = capa(parts, (6, 6, 9))  # hombro del policía en primer plano
    po.ellipse([-260, 820, 330, 2300], fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    for ex in (cx - 40, cx + 40):
        d.ellipse([ex - 22, 728, ex + 22, 752], fill=(25, 18, 18))
        d.ellipse([ex - 4, 734, ex + 6, 744], fill=(220, 225, 240))
        d.arc([ex - 26, 748, ex + 26, 772], 10, 170, fill=(60, 45, 45), width=5)  # ojeras
    d.line([(cx - 64, 712), (cx - 16, 700)], fill=(30, 22, 20), width=7); d.line([(cx + 16, 700), (cx + 64, 712)], fill=(30, 22, 20), width=7)  # cejas de pena
    d.line([(cx - 36, 758), (cx - 40, 800)], fill=(170, 195, 230), width=3)  # lágrima
    d.arc([cx - 30, 818, cx + 30, 848], 200, 340, fill=(40, 26, 26), width=6)  # boca quebrada
    d.polygon([(cx - 60, 860), (cx, 930), (cx + 60, 860), (cx, 880)], fill=(4, 4, 6))  # cuello de la chaqueta
    # cartel arrugado
    pw, phh = 520, 660
    cart = Image.new("RGB", (pw, phh), (205, 200, 188))
    cd = ImageDraw.Draw(cart)
    cd.text((pw // 2, 70), "DESAPARECIDA", font=font("DejaVuSans-Bold.ttf", 56), fill=(185, 20, 20), anchor="mm")
    cart.paste(_foto_valeria(300, 330), (110, 130))
    cd.text((pw // 2, 500), "VALERIA · 6 AÑOS", font=font("DejaVuSans-Bold.ttf", 34), fill=(30, 30, 30), anchor="mm")
    for k in range(3):
        cd.rectangle([60, 545 + k * 28, pw - 60 - k * 60, 560 + k * 28], fill=(120, 118, 112))
    rr = random.Random(12)
    for _ in range(9):
        x0, y0 = rr.randint(0, pw), rr.randint(0, phh)
        x1, y1 = rr.randint(0, pw), rr.randint(0, phh)
        cd.line([(x0, y0), (x1, y1)], fill=(160, 155, 145), width=3)
        cd.line([(x0 + 3, y0 + 3), (x1 + 3, y1 + 3)], fill=(230, 226, 215), width=2)
    cart = cart.convert("RGBA").rotate(-5, resample=Image.BICUBIC, expand=True)
    img.paste(cart, (cx - 320, 920), cart)
    d = ImageDraw.Draw(img)
    for (x, y) in ((cx - 330, 1250), (cx + 200, 1230)):  # manos
        d.rounded_rectangle([x, y, x + 80, y + 120], 30, fill=(105, 84, 78))
    img = iluminar(img, mapa_luz(0.22, [(cx - 60, 1220, 420, 420, 0.95), (cx, 760, 220, 200, 0.5)]))
    return borde(img, u, (-1, -0.3), (140, 150, 190), 6, 0.9, 3)


# ---------------- 11. La mujer esposada; Valeria mira atrás desde los brazos del padre ----------------
def esposada():
    img = vgrad(W2, H2, (8, 8, 14), (4, 4, 7))
    d = ImageDraw.Draw(img)
    lay = Image.new("RGB", (W2, H2), 0)
    ImageDraw.Draw(lay).rectangle([660, 420, 1060, 1700], fill=(95, 100, 125))  # puerta con luz detrás
    img = glow(ImageChops.add(img, lay), lay, 90, 0.7)
    d = ImageDraw.Draw(img)
    d.rectangle([640, 400, 680, 1720], fill=(4, 4, 6)); d.rectangle([1040, 400, 1080, 1720], fill=(4, 4, 6))
    d.rectangle([0, 1700, W2, H2], fill=(6, 6, 9))
    parts = []
    fx = 870
    j = capa(parts, CHAQUETA)  # padre
    j.polygon([(fx - 100, 760), (fx + 100, 760), (fx + 230, 840), (fx + 250, 1720), (fx - 250, 1720), (fx - 230, 840)], fill=255)
    j.ellipse([fx - 85, 560, fx + 85, 770], fill=255)
    bb = capa(parts, (20, 16, 15))
    bb.chord([fx - 85, 600, fx + 85, 780], 10, 170, fill=255)
    pj = capa(parts, AMARILLO)  # Valeria en brazos (hombro izquierdo del padre)
    pj.polygon([(fx - 230, 880), (fx - 40, 860), (fx + 40, 1150), (fx - 10, 1300), (fx - 200, 1250)], fill=255)
    r = capa(parts, RIZOS)
    rizos(r, fx - 160, 780, 95, seed=13)
    c = capa(parts, PIEL)
    c.ellipse([fx - 250, 740, fx - 110, 890], fill=255)
    e = capa(parts, ESTRELLA_C)
    for (x, y) in ((fx - 160, 960), (fx - 60, 1080), (fx - 130, 1180)):
        estrella(e, x, y, 20, 255)
    mx, kz, yb = 360, 1.45, 2050  # mujer de rodillas en primer plano (más grande), de perfil, manos atrás
    def T(x, y): return (mx + (x - mx) * kz, yb + (y - yb) * kz)
    def P(pts): return [T(x, y) for x, y in pts]
    pl = capa(parts, (10, 10, 14))
    pl.polygon(P([(mx - 120, 1820), (mx + 60, 1800), (mx + 250, 1900), (mx + 250, 1990), (mx + 40, 1990), (mx - 150, 1990)]), fill=255)
    pl.polygon(P([(mx - 150, 1960), (mx + 250, 1950), (mx + 260, 2010), (mx - 230, 2010)]), fill=255)
    m = capa(parts, SUETER)
    m.polygon(P([(mx - 70, 1450), (mx + 70, 1440), (mx + 120, 1520), (mx + 110, 1700), (mx + 70, 1850), (mx - 150, 1860), (mx - 160, 1600), (mx - 120, 1500)]), fill=255)
    m.polygon(P([(mx - 120, 1520), (mx - 60, 1530), (mx - 150, 1760), (mx - 215, 1760)]), fill=255)  # brazo hacia atrás
    hm = capa(parts, PELO_M)
    x0, y0 = T(mx - 60, 1300); x1, y1 = T(mx + 90, 1460)
    hm.ellipse([x0, y0, x1, y1], fill=255)
    bx, by = T(mx - 55, 1300)
    mono(hm, bx, by, 48 * kz, seed=14)
    fm = capa(parts, (90, 74, 72))
    fm.polygon(P([(mx + 50, 1320), (mx + 95, 1370), (mx + 112, 1410), (mx + 96, 1420), (mx + 100, 1440), (mx + 80, 1462), (mx + 40, 1460)]), fill=255)
    img, u = rellenar(img, parts)
    d = ImageDraw.Draw(img)
    d.ellipse([fx - 225, 790, fx - 199, 812], fill=(200, 205, 220)); d.ellipse([fx - 222, 794, fx - 208, 808], fill=(25, 18, 14))
    d.ellipse([fx - 175, 790, fx - 149, 812], fill=(200, 205, 220)); d.ellipse([fx - 172, 794, fx - 158, 808], fill=(25, 18, 14))
    d.arc([fx - 205, 840, fx - 155, 868], 200, 340, fill=(90, 50, 50), width=4)
    img = iluminar(img, mapa_luz(0.55, [(fx - 180, 820, 170, 150, 0.8)]))
    img = borde(img, u, None, (150, 155, 185), 6, 1.0, 3)
    d = ImageDraw.Draw(img)
    for (x, y) in (T(mx - 190, 1745), T(mx - 175, 1795)):  # esposas
        d.ellipse([x - 36, y - 25, x + 36, y + 25], outline=(185, 195, 215), width=9)
    d.line([T(mx - 188, 1760), T(mx - 178, 1778)], fill=(185, 195, 215), width=7)
    return img


# =====================================================================
#  Animación dentro de la escena (se llama en cada cuadro, sobre el lienzo grande)
#  info: dict(ts, p, tt, flags, pasos=[tiempos de pasos dentro del segmento])
# =====================================================================
def animar(nombre, base, extra, info):
    ts, p, tt, flags = info["ts"], info["p"], info["tt"], info["flags"]
    if nombre == "rendija_ojos":
        im = base.copy(); d = ImageDraw.Draw(im)
        dx = 22 * math.tanh(4 * math.sin(tt * 2.3))  # la mirada salta de un lado a otro
        for ex, ey in OJOS:
            d.ellipse([ex + dx - 27, ey - 25, ex + dx + 27, ey + 29], fill=(28, 22, 20))
            d.ellipse([ex + dx - 12, ey - 10, ex + dx + 12, ey + 14], fill=(3, 3, 4))
            d.ellipse([ex + dx - 12, ey - 14, ex + dx - 2, ey - 4], fill=(235, 240, 255))
        return im
    if nombre == "cocina" and extra:
        im = base.copy(); d = ImageDraw.Draw(im)
        hx, hy = extra["hueco"]
        rr = random.Random(21)
        if "vidrio" in flags:  # vidrios cayendo del hueco
            for i in range(30):
                t0 = rr.uniform(0, 0.25); vx = rr.uniform(-260, 260); s = rr.uniform(6, 18)
                x0, y0 = hx + rr.uniform(-80, 80), hy + rr.uniform(-60, 60)
                t = ts - t0
                if t < 0: continue
                y = min(1070, y0 + 2600 * t * t); x = x0 + vx * min(t, math.sqrt(max(0, (1070 - y0) / 2600)))
                a = t * rr.uniform(8, 20)
                d.polygon([(x + s * math.cos(a + k * 2.1), y + s * math.sin(a + k * 2.1)) for k in range(3)], fill=(170, 190, 235))
        for i, (x, y) in enumerate(extra["vidrios"]):  # destellos
            b = math.sin(tt * (3 + i % 5) + i * 1.7)
            if b > 0.75:
                L = 6 + 22 * (b - 0.75) * 4
                d.line([(x - L, y), (x + L, y)], fill=(230, 240, 255), width=3); d.line([(x, y - L), (x, y + L)], fill=(230, 240, 255), width=3)
        return im
    if nombre == "rendija_escalera" and extra:
        im = extra["fondo"].copy()
        pasos = info.get("pasos", [])
        n = float(info.get("sombra", 0))       # escalón donde empieza la sombra (flag sombra:N)
        k = sum(1 for t in pasos if ts >= t)
        if k:                                   # cada paso la sube un escalón, con 0.25 s de avance suave
            n += k - 1 + min(1.0, (ts - pasos[k - 1]) / 0.25)
        idx = int(round(min(4, max(0, n)) * 4))
        sm, sx, sy = extra["sombras"][idx]
        gx0, gx1 = extra["gap"]
        im.paste((4, 5, 9), (sx, sy, sx + sm.width, sy + sm.height), sm)
        im.paste(base.crop((0, 0, gx0 + 1, H2)), (0, 0))         # los paneles del clóset quedan encima
        im.paste(base.crop((gx1, 0, W2, H2)), (gx1, 0))
        return im
    if nombre == "nina_cerca":
        im = base.copy(); d = ImageDraw.Draw(im)
        for i, (ex, ey) in enumerate(LAGRIMAS):  # lágrima que resbala
            t = ((tt + i * 1.1) % 2.6) / 2.6
            y = ey + 30 + t * 260
            d.ellipse([ex - 10 - i * 20, y - 14, ex + 4 - i * 20, y + 10], fill=(185, 205, 240))
        return im
    if nombre == "perilla" and extra:
        im = base.copy()
        e = p * p * (3 - 2 * p)
        k = extra["perilla"].rotate(-80 * e + 2 * math.sin(tt * 40) * e, resample=Image.BICUBIC)
        cx, cy = extra["centro"]
        im.paste(k, (cx - 280, cy - 280), k)
        d = ImageDraw.Draw(im)
        d.ellipse([cx - 190, cy - 180, cx - 90, cy - 110], fill=(200, 175, 120))  # brillo fijo
        w = 4 + 40 * e
        d.rectangle([170 - w / 2, 0, 170 + w / 2, H2], fill=(150, 170, 220))  # línea de luz que se abre
        d.rectangle([170 - w / 6, 0, 170 + w / 6, H2], fill=(235, 240, 255))
        return im
    return base


# foco de interés por escena (para el segundo encuadre de los segmentos largos)
FOCO = {"rendija_ojos": (598, 905), "cocina": (540, 700), "pasillo_huida": (520, 1050), "closet_abrazo": (580, 1100),
        "celular_cara": (650, 1000), "rendija_escalera": (595, 900), "nina_cerca": (600, 900), "perilla": (560, 950),
        "policia": (600, 900), "padre_cartel": (600, 1100), "esposada": (700, 830), "clock": (594, 1000),
        "nursery": (500, 1200), "woman": (700, 1100), "hall": (594, 1020), "door": (600, 1100), "monitor": (594, 840),
        "candle": (600, 1000), "photo": (594, 1056), "phone": (594, 1000), "fridge": (550, 1000), "mirror": (594, 950), "crib": (594, 1000)}

# de dónde sale la linterna en cada escena (coordenadas del lienzo) y cuánto barre
LINTERNA = {"policia": ((780, 1150), 110), "padre_cartel": ((620, 1180), 160)}
