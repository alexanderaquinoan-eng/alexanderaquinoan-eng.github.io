"""Render de videos verticales de terror para TikTok (1080x1920, 30 fps).

Uso:
  python3 render.py historias/3-07.json 1 salida/parte1.mp4                 # sin voz
  python3 render.py historias/3-07.json 1 salida/parte1.mp4 --voz auto      # voz neuronal (edge-tts)
  python3 render.py historias/3-07.json 1 salida/parte1.mp4 --voz mi_voz/   # tu voz grabada (01.mp3, 02.mp3...)
  python3 render.py historias/3-07.json 1 salida/prev --preview             # solo cuadros PNG + audio, rápido
  python3 render.py historias/3-07.json 1 salida/prev --preview --cuadros 3 # 3 cuadros por segmento (revisar movimiento)
"""
import argparse, json, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import escenas as S
import voz as V
import atmos as A

ap = argparse.ArgumentParser()
ap.add_argument("historia"); ap.add_argument("parte", type=int); ap.add_argument("salida")
ap.add_argument("--preview", action="store_true", help="solo cuadros PNG de muestra y el audio")
ap.add_argument("--cuadros", type=int, default=1, help="en --preview: cuadros por segmento (1 = uno a ~60%%; 3 = inicio, medio y final)")
ap.add_argument("--voz", default="no", help="no | auto | carpeta con 01.mp3, 02.mp3...")
args = ap.parse_args()
CFG = json.load(open(args.historia, encoding="utf-8"))
# módulo propio de la historia (escenas, animación y sonidos nuevos) sin tocar escenas.py: ver README
PLUG = None
if CFG.get("escenas_modulo"):
    import importlib
    PLUG = importlib.import_module(CFG["escenas_modulo"])
PLUG_ESC = getattr(PLUG, "ESCENAS", {}) if PLUG else {}
PLUG_SFX = getattr(PLUG, "SONIDOS", {}) if PLUG else {}
if PLUG:
    S.FOCO.update(getattr(PLUG, "FOCO", {})); S.LINTERNA.update(getattr(PLUG, "LINTERNA", {}))
PART, OUT, FAST = args.parte, args.salida, args.preview
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)

W, H, FPS, SR = 1080, 1920, 30, 44100
rng = np.random.default_rng(PART)


def fval(flags, pref, default=None):
    """Valor de un flag con parámetro, p. ej. fval(flags, "cam:") -> "punch"."""
    return next((f[len(pref):] for f in flags if f.startswith(pref)), default)


# ---------------- tiempos (se adaptan a la voz si hay) ----------------
segs = [dict(scene=sc, text=tx, flags=set(fl)) for sc, tx, fl in CFG["partes"][str(PART)]]
clips, MSG_VOZ = V.sintetizar(segs, CFG, args.voz, cache=os.path.join(os.path.dirname(os.path.abspath(__file__)), "voz_cache"))
print("Voz:", MSG_VOZ)
RITMO = CFG.get("ritmo", {})
VOZ_LEAD = RITMO.get("entrada", 0.25)   # silencio antes de cada frase
COLA = RITMO.get("cola", 0.45)           # aire después de cada frase


def arranques(clip, maxn):
    """Instantes (s) donde arranca cada palabra/sílaba separada por una pausa (para sincronizar pasos)."""
    win = int(0.02 * SR); n = len(clip) // win
    if n == 0: return []
    e = np.sqrt((clip[:n * win].reshape(n, win) ** 2).mean(1))
    on = e > e.max() * 10 ** (-24 / 20)
    out, last = [], -99
    for i, v in enumerate(on):
        if v:
            if i - last > 6: out.append(i * 0.02)
            last = i
    return out[:maxn]


t = 0.0
for s, clip in zip(segs, clips):
    plain, flags = s["text"].replace("*", ""), s["flags"]
    if "end" in flags: dur = 5.5
    elif "title" in flags: dur = max(2.8, len(plain) * 0.06 + 1.2)
    else: dur = min(6.0, max(2.3, len(plain) * 0.062 + 1.0))
    s["voz_t"] = VOZ_LEAD + (0.45 if "stinger" in flags else 0) + float(fval(flags, "pausa:", 0))
    if fval(flags, "pausa:") and clip is None: dur += float(fval(flags, "pausa:"))
    if clip is not None:
        dur = max(RITMO.get("min", 2.0) if "end" not in flags else 5.5, s["voz_t"] + len(clip) / SR + COLA)
    if "stinger" in flags: dur += 0.8
    s["golpe_t"] = None
    if "golpe_final" in flags:   # susto justo al terminar la última palabra + corte seco a negro
        s["golpe_t"] = s["voz_t"] + (len(clip) / SR if clip is not None else 0.06 * len(plain))
        dur = s["golpe_t"] + 0.9
    s.update(t0=t, dur=dur, clip=clip)
    # duración hablada (para repartir las palabras en pantalla al ritmo de la voz)
    s["habla"] = (s["voz_t"], len(clip) / SR) if clip is not None else (0.12 + float(fval(flags, "pausa:", 0)), min(dur * 0.6, len(plain) * 0.055))
    # pasos sincronizados: un paso por cada palabra del rótulo, en el arranque de cada palabra hablada
    if "pasos" in flags:
        n = max(1, len((fval(flags, "rotulo:") or "1 2 3").split()))
        ons = arranques(clip, 99) if clip is not None else []
        if len(ons) >= n: ons = ons[-n:]
        else: ons = [s["habla"][1] * (k + 0.3) / n for k in range(n)]
        s["pasos_t"] = [s["voz_t"] + o if clip is not None else s["habla"][0] + o for o in ons]
    else:
        s["pasos_t"] = []
    t += dur
TOTAL = t
NF = int(TOTAL * FPS)
print(f"Parte {PART}: {TOTAL:.1f}s, {NF} cuadros")

# ---------------- texto (tipografía cinética) ----------------
FB = S.F + "DejaVuSans-Bold.ttf"
BOLD = ImageFont.truetype(FB, 68)
BIG = ImageFont.truetype(FB, 84)
ROT = ImageFont.truetype(FB, 112)
WHISPER = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf", 80)
SMALL = ImageFont.truetype(FB, 40)
RED = (235, 30, 30)


def maquetar(text, f, base, maxw=860, stroke=7):
    """Acomoda la frase COMPLETA antes de animar: cada palabra (sprite) tiene su posición final fija,
    y cada línea se centra según la frase completa (no según lo que ya apareció)."""
    text = re.sub(r"\*([,.;:!?…]+)", r"\1*", text)
    words = []
    for i, part in enumerate(re.split(r"\*", text)):
        for wd in part.split():
            words.append((wd, i % 2 == 1))
    sp = f.getlength(" ")
    lines, cur, cw = [], [], 0
    for wd, red in words:
        wl = f.getlength(wd)
        if cur and cw + sp + wl > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + wl
        cur.append((wd, red, wl))
    if cur: lines.append((cur, cw))
    lh = int(f.size * 1.25)
    out = []
    pad = stroke + 6
    for li, (ln, lw) in enumerate(lines):
        x = 510 - lw / 2
        for wd, red, wl in ln:
            im = Image.new("RGBA", (int(wl) + 2 * pad, lh + 2 * pad), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((pad, pad), wd, font=f, fill=RED if red else base, stroke_width=stroke, stroke_fill=(0, 0, 0))
            w = dict(im=im, arr=np.asarray(im).astype(np.float32), x=int(x) - pad, y=20 + li * lh - pad, red=red, n=len(wd),
                     # cuánto puede crecer desde su centro sin invadir a la vecina (máx. 90 % del espacio a cada lado)
                     scmax=1 + 1.8 * 0.9 * sp / max(wl, 1), linea=li, x0=x, x1=x + wl)
            if red:  # versión blanca para el destello del golpe
                iw = Image.new("RGBA", im.size, (0, 0, 0, 0))
                ImageDraw.Draw(iw).text((pad, pad), wd, font=f, fill=(255, 255, 255), stroke_width=stroke, stroke_fill=(0, 0, 0))
                w["imw"] = iw
            out.append(w)
            x += wl + sp
    return out, lh * len(lines) + 40


def maquetar_rotulo(text, maxw=780, max_lineas=2):
    """Rótulo grande: baja el tamaño de letra hasta que quepa (x <= ~900) en `max_lineas` líneas."""
    for size in range(112, 55, -4):
        f = ImageFont.truetype(FB, size)
        words, h = maquetar(text, f, (255, 255, 255), maxw=maxw, stroke=9)
        if max(w["x1"] for w in words) <= 510 + maxw / 2 + 2 and len({w["linea"] for w in words}) <= max_lineas:
            return words
    return words


def banda(words, alpha=120):
    """Banda oscura semitransparente detrás de un bloque de texto (susurros)."""
    x0 = min(w["x0"] for w in words) - 28; x1 = max(w["x1"] for w in words) + 28
    y0 = min(w["y"] for w in words); y1 = max(w["y"] + w["im"].height for w in words)
    im = Image.new("RGBA", (int(x1 - x0), int(y1 - y0)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 28, fill=(0, 0, 0, alpha))
    return dict(arr=np.asarray(im).astype(np.float32), x=int(x0), y=int(y0))


def tiempos_palabras(words, inicio, largo, rapido=False):
    tot = sum(w["n"] + 1 for w in words) or 1
    if rapido: largo = min(largo, 1.0)
    acc = 0
    for w in words:
        w["t"] = inicio + largo * 0.92 * acc / tot
        acc += w["n"] + 1


for i, s in enumerate(segs):
    fl = s["flags"]
    whisper = s["text"].startswith("«")
    f = WHISPER if whisper else (BIG if ("title" in fl or "end" in fl) else BOLD)
    s["words"], _ = maquetar(s["text"], f, (200, 215, 235) if whisper else (255, 255, 255), stroke=10 if whisper else 7)
    tiempos_palabras(s["words"], s["habla"][0], s["habla"][1], rapido="title" in fl or "end" in fl)
    s["whisper"] = whisper
    s["banda"] = banda(s["words"]) if whisper else None
    rot = fval(fl, "rotulo:")
    s["rot"] = None
    if rot:
        rw = maquetar_rotulo(rot)
        prev = fval(segs[i - 1]["flags"], "rotulo:") if i else None
        if "pasos" in fl:                     # cada palabra entra con su paso
            for k, w in enumerate(rw): w["t"] = s["pasos_t"][min(k, len(s["pasos_t"]) - 1)]
        else:
            for w in rw: w["t"] = -9 if prev == rot else 0.0   # si sigue del segmento anterior, ya está puesto
        s["rot"] = rw


def blit(frame, rgba, x, y, a):
    h, w = rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    region = frame[y0:y1, x0:x1]
    al = src[..., 3:4] / 255.0 * a
    region[:] = region * (1 - al) + src[..., :3] * al


def dibujar_palabras(out, words, ybase, ts, impacto=False, banda_=None):
    """Cada palabra aparece en su posición final y su tiempo. Las rojas (y los rótulos) entran con golpe:
    destello blanco y crecen desde su propio centro (sin invadir a la vecina), con un temblor de ±2 px."""
    if banda_ is not None and words:
        dt0 = ts - words[0]["t"]
        if dt0 >= 0: blit(out, banda_["arr"], banda_["x"], ybase + banda_["y"], min(1.0, dt0 / 0.2))
    for w in words:
        dt = ts - w["t"]
        if dt < 0: continue
        a = min(1.0, dt / 0.1)
        x, y = w["x"], ybase + w["y"]
        arr = w["arr"]
        if (w["red"] or impacto) and dt < 0.3:
            src = w["imw"] if (w["red"] and dt < 0.12) else w["im"]
            k = max(0.0, 1 - dt / 0.2)
            top = 1.5 if impacto else min(1.3, w["scmax"])
            sc = 1 + (top - 1) * k * k
            if sc > 1.01 or src is not w["im"]:
                im = src.resize((int(src.width * sc), int(src.height * sc)), Image.BILINEAR) if sc > 1.01 else src
                arr = np.asarray(im).astype(np.float32)
                x -= (im.width - src.width) // 2; y -= (im.height - src.height) // 2
                if impacto:  # el rótulo crece como bloque desde su centro: las palabras se separan, no se pisan
                    bx = (w["x"] + src.width / 2 - 510) * (sc - 1)
                    yc = (min(v["y"] for v in words) + max(v["y"] + v["im"].height for v in words)) / 2
                    by = (w["y"] + src.height / 2 - yc) * (sc - 1)
                    x += int(bx); y += int(by)
            j = 2 * (1 - dt / 0.3)
            x += int(rng.normal(0, j)); y += int(rng.normal(0, j))
        elif not (w["red"] or impacto):
            y += int(10 * max(0.0, 1 - dt / 0.12))      # sube un poquito al entrar (sin moverse de lado)
        blit(out, arr, x, y, a)


tag = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
label = CFG.get("etiquetas", {}).get(str(PART), f"PARTE {PART}")
tw = SMALL.getlength(label)
td.rounded_rectangle([510 - tw / 2 - 26, 10, 510 + tw / 2 + 26, 80], 14, fill=(170, 10, 10, 230))
td.text((510, 45), label, font=SMALL, fill=(255, 255, 255), anchor="mm")
TAG = np.asarray(tag).astype(np.float32)
CIERRE = CFG.get("cierre", "SÍGUEME")

# ---------------- escenas ----------------
cache = {}
CHAIR, PIV = S.chair_layer(1.15)
NUEVAS = ("rendija_ojos", "cocina", "pasillo_huida", "closet_abrazo", "celular_cara", "rendija_escalera",
          "nina_cerca", "perilla", "policia", "padre_cartel", "esposada", "recuerdo_parque", "nina_calma")


def reloj(hora, flags, ts, tt):
    """Reloj vivo: los dos puntos parpadean a 1 Hz; con `minuto` muestra el minuto anterior los primeros 0.3 s."""
    h = hora or "3:07"
    if "minuto" in flags and ts < 0.3:
        hh, mm = h.split(":"); m = int(hh) * 60 + int(mm) - 1
        h = f"{m // 60}:{m % 60:02d}"
    if (tt % 1.0) >= 0.5: h = h.replace(":", " ")
    k = "clock|" + h
    if k not in cache: cache[k] = (S.clock(h), None)
    return cache[k][0]


def scene_img(name):
    """Imagen base (lienzo 1188x2112) y datos extra de la escena. `clock:2:40` = reloj con otra hora."""
    if name in cache: return cache[name]
    extra = None
    base, _, arg = name.partition(":")
    if name == "nursery": im = S.nursery()
    elif name in ("cam", "camzoom", "chair"): im = S.nursery()
    elif name == "woman": im = S.nursery(woman=True)
    elif base == "clock": im = S.clock(arg or "3:07")
    elif name == "monitor": im, extra = S.monitor()
    elif name == "hall": im = S.hall()
    elif name == "door": im = S.door()
    elif name == "candle": im = S.candle()
    elif name == "candleout": im = S.candle(lit=False)
    elif name == "photo": im = S.candle(close_photo=True)
    elif name == "phone": im = S.phone()
    elif name == "fridge": im = S.fridge()
    elif name == "mirror": im = S.mirror()
    elif name == "crib": im = S.crib()
    elif base in PLUG_ESC:
        r = PLUG_ESC[base](arg)
        im, extra = r if isinstance(r, tuple) else (r, None)
    elif name in NUEVAS:
        r = getattr(S, name)()
        im, extra = r if isinstance(r, tuple) else (r, None)
    else: im = S.dark()
    cache[name] = (im, extra)
    return cache[name]


ROCK_P = 1.6
def chair_angle(ts): return 7.0 * math.sin(2 * math.pi * ts / ROCK_P)


yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.75 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2, 0, 1))[..., None].astype(np.float32)
GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
MONO = ImageFont.truetype(S.F + "DejaVuSansMono-Bold.ttf", 46)
# luces de patrulla: rojo desde la izquierda, azul desde la derecha (alternan)
_gx = (xx / W).astype(np.float32)
PAT_R = (np.clip(1 - _gx / 0.75, 0, 1) ** 1.6)[..., None] * np.array([255, 25, 35], np.float32)
PAT_B = (np.clip((_gx - 0.25) / 0.75, 0, 1) ** 1.6)[..., None] * np.array([40, 80, 255], np.float32)
del _gx
# destello de linterna (sprite que se suma)
_r = np.hypot(*np.mgrid[-700:700, -700:700]).astype(np.float32)
_win = np.clip(1 - (_r / 700) ** 2, 0, 1)   # se apaga a cero en el borde del sprite (sin recuadro)
FLARE = ((np.exp(-(_r / 80) ** 2) * 1.6 + np.exp(-(_r / 260) ** 2) * 0.5 + np.exp(-(_r / 600) ** 2) * 0.2) * _win)[..., None] * np.array([255, 250, 235], np.float32)
FLARE[692:708] += ((np.exp(-np.abs(np.arange(-700, 700)) / 220) * 0.5) * np.clip(1 - (np.arange(-700, 700) / 700) ** 2, 0, 1))[:, None] * np.array([220, 230, 255], np.float32)  # raya horizontal
del _win
del _r
YCAP = {"clock": 1300, "photo": 1430, "phone": 1430, "padre_cartel": 1330, "celular_cara": 1330}
SUSTO = ("stinger", "boom")


def camara(si, s, ts, p):
    """Movimiento de cámara elegido por segmento (flag cam:...). Devuelve (zoom, centro x, centro y, ángulo)."""
    name, flags = s["scene"], s["flags"]
    mov = fval(flags, "cam:", "camzoom" if name == "camzoom" else "push")
    cx, cy = S.W2 / 2, S.H2 / 2
    ang = 0.0
    if mov == "camzoom":
        z = 1.0 + 0.35 * p
        cx, cy = 985 - (985 - S.W2 / 2) * (1 - p), 1450 - (1450 - S.H2 / 2) * (1 - p)
    elif mov == "push": z = 1.0 + 0.10 * p                                  # acercamiento lento (por defecto): +10 %
    elif mov == "slam": z = 1.0 + 0.15 * max(0.0, 1 - ts / 0.3) ** 2 + 0.08 * p   # arranca en 1.15 y cae a 1.0 en 0.3 s (golpe de entrada)
    elif mov == "pull": z = 1.18 - 0.16 * p                                 # se aleja: revela
    elif mov == "punch": z = 1.0 + 0.16 * (1 - math.exp(-ts * 9)) + 0.04 * p  # empujón rápido al arrancar
    elif mov in ("pan", "pan:izq"):                                         # paneo lateral
        z = 1.12; cx += (1 if mov == "pan" else -1) * (-60 + 120 * p)
    elif mov == "tilt":                                                     # plano holandés en la tensión
        z = 1.12 + 0.10 * p; ang = -2.6 + 0.5 * math.sin(ts * 1.1)
    elif mov == "foco":                                                     # se acerca al punto de interés de la escena
        fx, fy = S.FOCO.get(name.split(":")[0], (cx, cy)); e = p * p * (3 - 2 * p)
        z = 1.04 + 0.4 * e; cx, cy = cx + (fx - cx) * e, cy + (fy - cy) * e
    else: z = 1.02                                                           # still
    # segmentos largos: segundo encuadre (corte a un plano más cerrado sobre el foco de la escena)
    if s["dur"] > 3.4 and mov not in ("still", "camzoom", "foco") and name not in ("cam", "end") and "end" not in flags and ts > s["dur"] / 2:
        fx, fy = S.FOCO.get(name.split(":")[0], (cx, cy))
        z *= 1.17; cx, cy = cx + (fx - cx) * 0.8, cy + (fy - cy) * 0.8
    # golpes: empujón + sacudida corta
    if SUSTO[0] in flags or SUSTO[1] in flags:
        k = math.exp(-ts * 7)
        z *= 1 + 0.1 * k
        cx += rng.normal(0, 22 * math.exp(-ts * 10)); cy += rng.normal(0, 22 * math.exp(-ts * 10))
    if "shake" in flags:
        cx += rng.normal(0, 7); cy += rng.normal(0, 7) + 9 * math.sin(ts * 2 * math.pi * 1.8)
    return z, cx, cy, ang


def encuadre(im, z, cx, cy, ang):
    """Recorta/rota el lienzo grande al cuadro 1080x1920. Devuelve (cuadro, función lienzo->cuadro, escala)."""
    s = min(S.W2, W * 1.1 / z) / W
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    hw = s * (W / 2 * abs(ca) + H / 2 * abs(sa)); hh = s * (W / 2 * abs(sa) + H / 2 * abs(ca))
    if hw > S.W2 / 2 or hh > S.H2 / 2:
        f = min(S.W2 / 2 / hw, S.H2 / 2 / hh); s *= f; hw *= f; hh *= f
    cx = min(max(cx, hw), S.W2 - hw); cy = min(max(cy, hh), S.H2 - hh)
    if abs(ang) < 1e-3:
        x0, y0 = cx - s * W / 2, cy - s * H / 2
        fr = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + s * W, y0 + s * H))
    else:
        A, B, D, E = s * ca, -s * sa, s * sa, s * ca
        C, F = cx - A * W / 2 - B * H / 2, cy - D * W / 2 - E * H / 2
        fr = im.transform((W, H), Image.AFFINE, (A, B, C, D, E, F), resample=Image.BILINEAR)
    def to_frame(X, Y):
        dx, dy = X - cx, Y - cy
        return (ca * dx + sa * dy) / s + W / 2, (-sa * dx + ca * dy) / s + H / 2
    return fr, to_frame, 1 / s


def render_frame(fi):
    tt = fi / FPS
    si = max(i for i, s in enumerate(segs) if s["t0"] <= tt + 1e-6)
    s = segs[si]; ts = tt - s["t0"]; p = ts / s["dur"]
    name, flags = s["scene"], s["flags"]
    base, extra = scene_img(name)
    im = base
    rocking = "rock" in flags
    if name in ("cam", "camzoom", "chair", "nursery", "woman") or rocking:
        im = base.copy()
        ang = chair_angle(ts) if rocking else 0.0
        S.paste_chair(im, CHAIR, PIV, (985, 1640), ang)
    elif name.split(":")[0] == "clock":
        im = reloj(name.partition(":")[2], flags, ts, tt)
    elif name.split(":")[0] in PLUG_ESC and hasattr(PLUG, "animar"):
        im = PLUG.animar(name, base, extra, dict(ts=ts, p=p, tt=tt, flags=flags, pasos=s["pasos_t"], sombra=float(fval(flags, "sombra:", 0)), habla=s["habla"]))
    elif name.split(":")[0] in NUEVAS:  # elementos animados dentro de la escena
        im = S.animar(name, base, extra, dict(ts=ts, p=p, tt=tt, flags=flags, pasos=s["pasos_t"], sombra=float(fval(flags, "sombra:", 0)), habla=s["habla"]))
    z, cx, cy, ang = camara(si, s, ts, p)
    fr, to_frame, sc = encuadre(im, z, cx, cy, ang)
    # paralaje 2.5D: capas cercanas que se mueven más que el fondo (extra = {"capas": [(RGBA, profundidad), ...]})
    if isinstance(extra, dict) and extra.get("capas"):
        if "dof" in flags: fr = A.desenfocar(fr)
        fr = fr.convert("RGBA")
        for capa, prof in extra["capas"]:
            k = 1 + 1.6 * prof
            zl = 1 + (z - 1) * k + 0.02 * prof
            cxl = S.W2 / 2 + (cx - S.W2 / 2) * k + 34 * prof * math.sin(tt * 0.55)
            cyl = S.H2 / 2 + (cy - S.H2 / 2) * k + 12 * prof * math.sin(tt * 0.4)
            lf, _, _ = encuadre(capa, zl, cxl, cyl, ang)
            fr.alpha_composite(lf)
        fr = fr.convert("RGB")
    # elementos dinámicos
    if name == "monitor" and extra is not None:
        d = ImageDraw.Draw(fr)
        bx, by = to_frame(extra[0], extra[3] + 40)
        lvl = 0.3 + 0.7 * abs(math.sin(tt * 7.3) * math.sin(tt * 3.1)) if "lullaby" in flags else 0.12 + 0.1 * abs(math.sin(tt * 13))
        for k in range(10):
            on = k < lvl * 10
            col = (60, 230, 90) if k < 6 else ((240, 200, 40) if k < 8 else (240, 50, 40))
            d.rectangle([bx + k * 56 * sc, by, bx + k * 56 * sc + 42 * sc, by + 50 * sc], fill=col if on else (30, 32, 30))
        tx, ty = to_frame(extra[0], extra[1])
        d.text((tx + 18, ty + 12), "03:07", font=MONO, fill=(200, 255, 200))
    arr = np.asarray(fr).astype(np.float32)
    if name in ("cam", "camzoom"):
        g = arr.mean(2, keepdims=True) * 2.6 + 12
        arr = np.concatenate([g * 0.35, g, g * 0.42], 2)
    # parpadeo de la luz
    flick = 1.0 - (0.25 if rng.random() < 0.04 else 0.0) - 0.04 * rng.random()
    if name in ("candle", "photo"): flick *= 0.85 + 0.15 * math.sin(tt * 11) * math.sin(tt * 4.3)
    if "respira" in flags: flick *= 0.86 + 0.14 * (0.5 + 0.5 * math.sin(2 * math.pi * tt / 0.9))   # la luz "respira"
    if "heart" in flags:                                                                       # brillo al ritmo del latido
        ph = (ts - 0.1) % 0.78
        flick *= 1 + 0.12 * math.exp(-ph * 9) + 0.07 * math.exp(-max(0, ph - 0.22) * 9) * (ph > 0.22)
    if "latido" in flags: flick *= 1 + 0.25 * math.exp(-abs(ts - 0.35) * 8)
    if "apagar" in flags:                                                                      # la pantalla se apaga
        flick *= 1.0 if p < 0.45 else (0.5 if p < 0.72 else 0.08)   # baja a media luz a mitad y luego se apaga
    arr *= flick
    # luces de patrulla rojo/azul alternando
    if "patrulla" in flags:
        w = math.sin(2 * math.pi * 1.25 * tt)       # rojo y azul se turnan 1.25 veces por segundo, sin estrobo
        arr *= 0.82
        if w > 0: arr += PAT_R * (0.55 * w)
        else: arr += PAT_B * (-0.55 * w)
    # linterna que barre (ciega al entrar)
    lint = fval(flags, "linterna:", "si" if "linterna" in flags else None)
    if lint:
        k = (0.45 if lint == "suave" else 1.0) * (1 + 2.2 * math.exp(-ts * 5))
        (px, py), amp = S.LINTERNA.get(name.split(":")[0], ((S.W2 / 2, S.H2 / 2 - 150), 260))
        fx_, fy_ = to_frame(px, py)                                  # la linterna barre alrededor de la mano que la sostiene
        lx = int(fx_ + amp * math.sin(1.3 * tt + 0.6)); ly = int(fy_ + amp * 0.35 * math.sin(0.9 * tt))
        x0, y0 = lx - 700, ly - 700
        ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + 1400), min(H, y0 + 1400)
        arr[ay0:ay1, ax0:ax1] += FLARE[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] * k
    # atmósfera: niebla, polvo, lluvia, ceniza, brasas, rayos de luz, foco que falla, aberración
    A.aplicar(arr, flags, tt, ts, rng, to_frame, fval)
    # recuerdo: película vieja (desvaído, tibio, parpadeo)
    if "recuerdo" in flags:
        g = arr.mean(2, keepdims=True)
        arr = (arr * 0.35 + g * 0.65) * np.array([1.08, 1.0, 0.86], np.float32) * (0.9 + 0.12 * rng.random())
    # grano
    gn = GRAIN[fi % 6]
    gn = np.repeat(np.repeat(gn, 2, 0), 2, 1)[..., None]
    arr += gn * (16 if name in ("cam", "camzoom", "monitor") else (22 if "recuerdo" in flags else 8))
    arr *= VIG
    # transición de susto: flash (blanco en stinger, negro en boom) + glitch corto
    if ("stinger" in flags or "boom" in flags) and ts < 0.3:
        for _ in range(6):
            yb = rng.integers(0, H - 80); hb = rng.integers(10, 80)
            arr[yb:yb + hb] = np.roll(arr[yb:yb + hb], rng.integers(-60, 60), 1)
        arr[..., 0] = np.roll(arr[..., 0], 12, 1)
        if ts < 0.1: arr = arr * 0.3 + 170 if "stinger" in flags else arr * 0.12
    # golpe final: destello de 2 cuadros y corte seco a negro
    if s["golpe_t"] is not None and ts >= s["golpe_t"]:
        arr = arr * 0.2 + 200 if ts < s["golpe_t"] + 0.067 else arr * 0
    # fundido desde negro solo donde hay silencio; si no, corte seco
    if si > 0 and segs[si - 1]["scene"] != name and ({"silence", "mudo"} & flags):
        arr *= min(1.0, ts / 0.35)
    # overlay de cámara
    out = np.clip(arr, 0, 255)
    if name in ("cam", "camzoom"):
        o = Image.fromarray(out.astype(np.uint8)); d = ImageDraw.Draw(o)
        secs = int(ts + (0 if si == 0 else s["t0"]))
        if int(tt * 2) % 2 == 0: d.ellipse([70, 330, 110, 370], fill=(230, 20, 20))
        d.text((125, 325), "REC", font=MONO, fill=(240, 240, 240))
        d.text((70, 1460), f"CAM 01   03:07:{secs % 60:02d} AM", font=MONO, fill=(240, 240, 240))
        d.line([(50, 300), (130, 300)], fill="white", width=4); d.line([(50, 300), (50, 380)], fill="white", width=4)
        d.line([(950, 300), (1030, 300)], fill="white", width=4); d.line([(1030, 300), (1030, 380)], fill="white", width=4)
        out = np.asarray(o).astype(np.float32)
    # texto palabra por palabra
    negro = s["golpe_t"] is not None and ts >= s["golpe_t"] + 0.067
    if "sin_texto" not in flags and not negro:
        ycap = 1080 if "end" not in flags else 560
        if "title" in flags: ycap = 820
        ycap = YCAP.get(name.split(":")[0], ycap)
        dibujar_palabras(out, s["words"], ycap, ts, banda_=s["banda"])
    if s["rot"] and not negro:
        dibujar_palabras(out, s["rot"], 820 if "sin_texto" in flags else 345, ts, impacto=True)
    if "end" in flags:
        nxt = fval(flags, "next:", "")
        if ts > 1.2:
            if "e1" not in s:
                im2 = Image.new("RGBA", (W, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im2)
                d.text((510, 110), CIERRE, font=ImageFont.truetype(FB, 120 if len(CIERRE) <= 8 else 104), fill=(235, 30, 30), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
                d.text((510, 250), nxt, font=ImageFont.truetype(FB, 60 if len(nxt) <= 22 else 50), fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
                s["e1"] = np.asarray(im2).astype(np.float32)
            blit(out, s["e1"], 0, 1190, min(1.0, (ts - 1.2) / 0.3) * (0.75 + 0.25 * math.sin(tt * 6)))
    blit(out, TAG, 0, 230, 1.0)
    return out.astype(np.uint8)


# ---------------- audio ----------------
N = int(TOTAL * SR) + SR
tA = np.arange(N) / SR

def lowpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[f > fc] = 0; return np.fft.irfft(X, len(x))
def highpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[f < fc] = 0; return np.fft.irfft(X, len(x))
def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
def gate(flag, fade=0.4):
    g = np.zeros(N)
    for s in segs:
        if flag in s["flags"]:
            g[int(s["t0"] * SR):int((s["t0"] + s["dur"]) * SR)] = 1
    k = max(2, int(fade * SR))
    c = np.concatenate([[0], np.cumsum(g)])
    i = np.arange(N); lo = np.clip(i - k // 2, 0, N); hi = np.clip(i + k // 2, 0, N)
    return (c[hi] - c[lo]) / k
def reverb(x, secs=1.8, mix=0.35):
    L = int(secs * SR)
    ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR * 3.5)
    ir = lowpass(np.concatenate([ir, np.zeros(L)]), 5000)[:L]
    n = len(x) + L
    nf = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)]
    y /= np.abs(y).max() + 1e-9; y *= np.abs(x).max()
    return x * (1 - mix) + y * mix
def usa(flag): return any(flag in s["flags"] for s in segs)

MUDO = gate("mudo", 0.05)
# dron grave
drone = 0.16 * np.sin(2 * np.pi * 55 * tA) + 0.12 * np.sin(2 * np.pi * 55.6 * tA) + 0.05 * np.sin(2 * np.pi * 82.7 * tA)
drone += 0.6 * lowpass(rng.normal(0, 1, N), 180)
drone *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * tA)
drone *= 1 - 0.75 * gate("silence", 0.3)

# cajita de música (melodía original en La menor, 3/4)
def midi(m): return 440 * 2 ** ((m - 69) / 12)
box = np.zeros(N)
if usa("lullaby"):
    mel = [(69, 1), (72, 1), (76, 1), (74, 2), (72, 1), (71, 1), (68, 1), (71, 1), (69, 3),
           (76, 1), (77, 1), (76, 1), (74, 1), (72, 1), (71, 1), (72, 1), (71, 1), (68, 1), (69, 3)]
    bass = [57, 50, 52, 57, 57, 50, 52, 57]
    beat = 60 / 66
    warble = 1 + 0.007 * np.sin(2 * np.pi * 0.45 * tA)
    def note(t0, f, amp, dec=2.6, length=2.5):
        i0 = int(t0 * SR); L = min(int(length * SR), N - i0)
        if L <= 0: return
        tt_ = np.arange(L) / SR
        ph = 2 * np.pi * np.cumsum(f * warble[i0:i0 + L]) / SR
        env = np.exp(-tt_ * dec) * np.minimum(1, tt_ * 400)
        box[i0:i0 + L] += amp * env * (np.sin(ph) + 0.35 * np.sin(2 * ph + 0.3) + 0.12 * np.sin(3.01 * ph))
    tm = 0.0
    while tm < TOTAL + 2:
        bt = tm
        for k, (m, b) in enumerate(mel):
            note(bt, midi(m + 12), 0.22)
            bt += b * beat
        for k, bm in enumerate(bass):
            note(tm + k * 3 * beat, midi(bm + 12), 0.10, dec=1.2, length=3)
        tm = bt
    box = reverb(box, 2.2, 0.45) * gate("lullaby", 0.8)

# piano triste (melodía original en Re menor, lenta)
piano = np.zeros(N)
if usa("piano"):
    def pnota(t0, m, amp, length=3.5):
        i0 = int(t0 * SR); L = min(int(length * SR), N - i0)
        if L <= 0: return
        t_ = np.arange(L) / SR; f = midi(m); y = np.zeros(L)
        for k in range(1, 7):
            fk = f * k * math.sqrt(1 + 0.0004 * k * k)
            y += np.sin(2 * np.pi * fk * t_) / k ** 1.4 * np.exp(-t_ * (0.9 + 0.6 * k))
        y *= np.minimum(1, t_ * 300)
        piano[i0:i0 + L] += amp * y
    pm = [(74, 2), (77, 1), (76, 1), (74, 2), (69, 2), (70, 2), (69, 1), (67, 1), (69, 4),
          (65, 2), (67, 1), (69, 1), (70, 2), (69, 1), (67, 1), (65, 2), (64, 2), (62, 4)]
    acordes = [(50, 57, 62), (46, 53, 58), (53, 57, 60), (45, 52, 57)]
    beat = 60 / 62
    t0p = min(s["t0"] for s in segs if "piano" in s["flags"]) - 0.3
    tm = t0p
    while tm < TOTAL + 2:
        bt = tm
        for m, b in pm:
            pnota(bt, m, 0.2); bt += b * beat
        for k in range(int((bt - tm) / (4 * beat)) + 1):
            for m in acordes[k % 4]: pnota(tm + k * 4 * beat, m, 0.08, 4.5)
        tm = bt
    piano = reverb(piano, 2.6, 0.45) * gate("piano", 1.2)

# sirenas + radio de policía (de golpe con `sirena`, de lejos con `sirena:lejos`)
sirena = np.zeros(N)
if usa("sirena") or usa("sirena:lejos"):
    f1 = 950 + 380 * np.sin(2 * np.pi * tA / 3.6)                                # wail
    f2 = 1100 + 330 * np.sign(np.sin(2 * np.pi * tA / 0.36)) * 0.5 + 150 * np.sin(2 * np.pi * tA / 0.36)  # yelp de otra patrulla
    s1 = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f1) / SR)); s2 = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f2) / SR))
    sir = lowpass(s1 * 0.6 + s2 * 0.35, 4000)
    radio = np.zeros(N)
    nz = bandpass(rng.normal(0, 1, N), 500, 2800)
    sil = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * tA * 5.3) + 0.3 * np.sin(2 * np.pi * tA * 2.1))
    for s in segs:
        if "sirena" in s["flags"]:
            b = s["t0"] + 0.6
            while b < s["t0"] + s["dur"] - 0.5:
                i0, i1 = int(b * SR), int(min(b + 1.2, s["t0"] + s["dur"]) * SR)
                radio[i0:i1] += nz[i0:i1] * sil[i0:i1] * 0.5
                bl = min(int(0.06 * SR), N - i0); radio[i0:i0 + bl] += 0.4 * np.sin(2 * np.pi * 1200 * np.arange(bl) / SR)
                b += 2.7
    g_full, g_far = gate("sirena", 0.05), gate("sirena:lejos", 1.0)
    sirena = sir * g_full * 0.55 + lowpass(sir, 1200) * g_far * 0.25 + radio * g_full

fx = np.zeros(N)
def add(t0, sig):
    i0 = int(t0 * SR); L = min(len(sig), N - i0)
    if L > 0: fx[i0:i0 + L] += sig[:L]
def env_t(secs): return np.arange(int(secs * SR)) / SR

def thump(amp=1.0):
    t_ = env_t(0.3); return amp * 0.9 * np.sin(2 * np.pi * (60 - 30 * t_) * t_) * np.exp(-t_ * 16)
def latido():
    t_ = env_t(0.6); return 1.5 * np.sin(2 * np.pi * (48 - 22 * t_) * t_) * np.exp(-t_ * 9)
def boom():
    t_ = env_t(3.0)
    s1 = np.sin(2 * np.pi * (70 * np.exp(-t_ * 0.8)) * t_) * np.exp(-t_ * 1.6)
    s2 = lowpass(np.concatenate([rng.normal(0, 1, len(t_))]), 300) * np.exp(-t_ * 2.5) * 3
    return 0.9 * (s1 + s2)
def stinger():
    t_ = env_t(3.0)
    cl = sum(np.sin(2 * np.pi * f * t_) for f in (987, 1046, 1108, 1244, 1318)) / 5
    cl *= np.exp(-t_ * 0.9) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t_))
    nz = highpass(rng.normal(0, 1, len(t_)), 2000) * np.exp(-t_ * 6) * 0.5
    return boom()[:len(t_)] * 0.9 + 0.35 * cl + nz
def creak(f1=720, f2=1480, secs=0.55):
    t_ = env_t(secs)
    rate = 25 + 90 * t_ / secs
    ph = np.cumsum(rate) / SR
    imp = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    k = env_t(0.02)
    res = np.sin(2 * np.pi * f1 * k) * np.exp(-k * 220) + 0.6 * np.sin(2 * np.pi * f2 * k) * np.exp(-k * 300)
    y = np.convolve(imp, res)[:len(t_)] * np.sin(np.pi * t_ / secs)
    return 0.55 * y
def vidrio():
    t_ = env_t(2.2)
    nz = rng.normal(0, 1, len(t_))
    y = highpass(nz, 1800) * np.exp(-t_ * 8) * 1.1 + lowpass(nz, 500) * np.exp(-t_ * 14) * 2.0
    for _ in range(90):  # trozos que caen y tintinean
        t0 = min(1.7, rng.exponential(0.28)); i0 = int(t0 * SR); L = int(0.3 * SR)
        if i0 + L > len(t_): continue
        tk = np.arange(L) / SR
        y[i0:i0 + L] += rng.uniform(0.15, 0.45) * math.exp(-t0 * 1.2) * np.sin(2 * np.pi * rng.uniform(2600, 8500) * tk) * np.exp(-tk * rng.uniform(18, 45))
    return 0.9 * y
def paso_descalzo():
    t_ = env_t(0.18)
    return 0.55 * (np.sin(2 * np.pi * 85 * t_) * np.exp(-t_ * 35) + lowpass(rng.normal(0, 1, len(t_)), 900) * np.exp(-t_ * 60) * 2.5)
def paso_madera():
    t_ = env_t(0.9)
    y = np.sin(2 * np.pi * (95 - 45 * t_) * t_) * np.exp(-t_ * 14) * 1.3 + lowpass(rng.normal(0, 1, len(t_)), 1500) * np.exp(-t_ * 40) * 3
    c = creak(520, 1100, 0.5); y[int(0.05 * SR):int(0.05 * SR) + len(c)] += 1.2 * c
    return y
def chirrido(secs):
    """Chirrido metálico de la perilla: crece y se corta en seco al final."""
    t_ = env_t(secs); u = t_ / secs
    f = 1300 + 1000 * u ** 1.5 + 40 * np.sin(2 * np.pi * 7 * t_)
    ph = 2 * np.pi * np.cumsum(f) / SR
    am = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * (18 + 40 * u) * t_))
    y = (np.sin(ph) + 0.45 * np.sin(2.03 * ph) + 0.2 * np.sin(3.1 * ph)) * am + 0.15 * highpass(rng.normal(0, 1, len(t_)), 3000)
    y *= 0.04 + 0.7 * u ** 2
    y[-int(0.003 * SR):] *= np.linspace(1, 0, int(0.003 * SR))
    return y

for s in segs:
    f, t0, dur = s["flags"], s["t0"], s["dur"]
    if "mudo" in f:  # silencio total: corta las colas de los sonidos anteriores
        i0, i1 = int(t0 * SR), min(N, int((t0 + dur) * SR)); r = min(int(0.03 * SR), i1 - i0)
        fx[i0:i0 + r] *= np.linspace(1, 0, r); fx[i0 + r:i1] = 0
    if "stinger" in f: add(t0, stinger())
    elif "boom" in f: add(t0, boom())
    if "heart" in f:
        b = t0 + 0.1
        while b < t0 + dur:
            add(b, thump()); add(b + 0.22, thump(0.7)); b += 0.78
    if "latido" in f: add(t0 + 0.35, latido())
    if "creak" in f:
        c = t0 + ROCK_P / 4 - 0.27
        while c < t0 + dur:
            add(max(c, t0), creak()); c += ROCK_P / 2
    if "vidrio" in f: add(t0, vidrio())
    if "descalzos" in f:
        b = t0 + 0.05
        while b < t0 + dur - 0.1:
            add(b, paso_descalzo() * (0.8 + 0.4 * rng.random())); b += 0.27 + 0.04 * rng.random()
    if "pasos" in f:
        for pt in s["pasos_t"]: add(t0 + pt - 0.03, paso_madera())
    if "chirrido" in f: add(t0 + 0.2, chirrido(dur - 0.2))
    if s["golpe_t"] is not None: add(t0 + s["golpe_t"], stinger())
    for fl in f:  # sonidos propios de la historia: sfx:nombre o sfx:nombre@segundos
        if fl.startswith("sfx:"):
            nm, _, at = fl[4:].partition("@")
            add(t0 + float(at or 0), np.asarray(PLUG_SFX[nm](SR, rng, dur), float))
static = highpass(rng.normal(0, 1, N), 3000) * 0.05 * gate("static", 0.2)
# respiración agitada (inhalar / exhalar rápido)
respira = np.zeros(N)
if usa("respira"):
    nz = bandpass(rng.normal(0, 1, N), 350, 2600) + 0.6 * bandpass(rng.normal(0, 1, N), 900, 1500)
    env = np.zeros(N); b = 0.0
    while b < TOTAL:
        per = 0.85 + 0.15 * rng.random()
        for (a, L, amp) in ((0.0, 0.36, 0.6), (0.4, 0.42, 1.0)):
            i0 = int((b + a) * SR); n = min(int(L * SR), N - i0)
            if n > 0: env[i0:i0 + n] += amp * np.sin(np.pi * np.arange(n) / n) ** 2
        b += per
    respira = nz * env * 0.35 * gate("respira", 0.3)

music = (drone * 0.55 + box * 1.0 + static + piano * 1.4 + sirena * 0.9) * (1 - MUDO)
fx += respira
fxb = fx * 0.8
# ---------------- voz ----------------
voice = np.zeros(N)
reporte = []
for i, s in enumerate(segs):
    c = s["clip"]
    reporte.append(dict(segmento=i + 1, texto=s["text"], personaje=V.personaje(s) or "narradora",
                        **V.analizar(c, V.texto_hablado(s["text"], CFG.get("pronunciacion")))))
    if c is None: continue
    c = c / (np.sqrt(np.mean(c ** 2)) + 1e-9) * 0.12          # mismo volumen en todas las frases
    if V.con_eco(s, CFG):
        c = reverb(np.concatenate([c, np.zeros(int(0.8 * SR))]), 1.2, 0.3)  # susurro con eco
    i0 = int((s["t0"] + s["voz_t"]) * SR); L = min(len(c), N - i0)
    voice[i0:i0 + L] += c[:L]
if np.any(voice):
    env = np.abs(voice); k = int(0.25 * SR)
    cs = np.concatenate([[0], np.cumsum(env)]); ii = np.arange(N)
    env = (cs[np.clip(ii + k, 0, N)] - cs[np.clip(ii - k, 0, N)]) / (2 * k)
    duck = 1 - 0.6 * np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
    music = music / (np.abs(music).max() + 1e-9) * 0.35 * duck
    fxb = fxb / (np.abs(fxb).max() + 1e-9) * 0.45 * (1 - 0.3 * (1 - duck))
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.8
    mix = music + fxb + voice
else:
    mix = music + fxb
fade = np.ones(N); fl = int(1.5 * SR)
fade[int(TOTAL * SR) - fl:int(TOTAL * SR)] = np.linspace(1, 0, fl); fade[int(TOTAL * SR):] = 0
mix *= fade
mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.6) * 0.9
pcm = (np.stack([mix, np.roll(mix, 11)], 1) * 32767).astype(np.int16)
wav = OUT + ".wav"
with wave.open(wav, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
json.dump(dict(voz=MSG_VOZ, duracion_s=round(TOTAL, 1), segmentos=[dict(r, inicio_s=round(s["t0"], 2), dur_s=round(s["dur"], 2)) for r, s in zip(reporte, segs)]),
          open(OUT + ".reporte.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------- video ----------------
if FAST:
    if args.cuadros <= 1:
        for k, fi in enumerate(sorted(set([int((s["t0"] + min(1.0, s["dur"] * 0.6)) * FPS) for s in segs]))):
            Image.fromarray(render_frame(fi)).save(f"{OUT}_f{k:02d}.png")
        print("vista previa lista:", OUT + "_fNN.png")
    else:
        n = args.cuadros
        for i, s in enumerate(segs):
            for k in range(n):
                fi = min(NF - 1, int((s["t0"] + s["dur"] * (0.12 + 0.76 * k / (n - 1))) * FPS))
                Image.fromarray(render_frame(fi)).save(f"{OUT}_s{i + 1:02d}_{k + 1}.png")
        print("vista previa lista:", OUT + "_sNN_K.png")
    sys.exit()
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p",
                       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100",
                       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for fi in range(NF):
    ff.stdin.write(render_frame(fi).tobytes())
ff.stdin.close(); ff.wait()
os.remove(wav)
print("listo", OUT)
