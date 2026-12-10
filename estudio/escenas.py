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
def clock():
    img = Image.new("RGB", (W2, H2), (2, 1, 2))
    lay = Image.new("RGB", (W2, H2), 0)
    d = ImageDraw.Draw(lay)
    f = font("DejaVuSansMono-Bold.ttf", 330)
    d.text((W2 // 2, 980), "3:07", font=f, fill=(255, 30, 25), anchor="mm")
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
