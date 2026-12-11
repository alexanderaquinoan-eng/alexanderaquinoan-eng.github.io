"""Montaje del video 3D: escala los cuadros de Blender a 1080x1920, agrega brillo (bloom), niebla/polvo (atmos.py),
subtítulos karaoke arriba (palabra por palabra) y el audio de render.py.

Uso: python3 montar.py historias/silba-lejos.json salida/silba-lejos/prev1 salida/silba-lejos-3d/cuadros 24 salida.mp4
     (el segundo argumento es el prefijo del .reporte.json y el .wav que dejó render.py)
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import atmos as A

hist, pref, cuadros, fps, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
CFG = json.load(open(hist))
SEG = CFG["partes"]["1"]
REP = json.load(open(pref + ".reporte.json"))["segmentos"]
LEAD = CFG.get("ritmo", {}).get("entrada", 0.25)
W, H = 1080, 1920
F_B = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 66)
F_END = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf", 120)
F_END2 = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 52)
ROJO = (235, 50, 45)


def fval(flags, pref, default=None):
    for f in flags:
        if f.startswith(pref): return f[len(pref):]
    return default


# ---------------- tiempos de cada palabra
PAL = []  # por segmento: lista de (t_ini, t_fin, palabra, resaltada)
for (esc, texto, flags), r in zip(SEG, REP):
    t0 = r["inicio_s"] + LEAD + (0.45 if "stinger" in flags else 0) + float(fval(flags, "pausa:", 0))
    habla = r["duracion_s"] * 0.93
    toks = texto.split()
    marc, dentro = [], False
    for tk in toks:
        ini = dentro or tk.lstrip("«\"¿¡…").startswith("*")
        if tk.count("*") % 2 == 1: dentro = not dentro
        marc.append(ini or dentro)
    peso = [len(re.sub(r"[^\wáéíóúñÁÉÍÓÚÑ]", "", tk)) + 2 for tk in toks]
    tot, acc, lst = sum(peso), 0, []
    for tk, p, m in zip(toks, peso, marc):
        a = t0 + habla * acc / tot; acc += p
        lst.append((a, t0 + habla * acc / tot, tk.replace("*", ""), m))
    PAL.append(lst)


def grupos(lst, maxc=20):
    """Corta la frase en bloques de 1-2 líneas cortas, como en los videos de cuentos."""
    out, cur, n = [], [], 0
    for w in lst:
        if cur and (n + len(w[2]) > maxc or cur[-1][2][-1:] in ".,:;?!…»\""):
            out.append(cur); cur, n = [], 0
        cur.append(w); n += len(w[2]) + 1
    if cur: out.append(cur)
    return out


GRUPOS = [grupos(l) for l in PAL]


def subtitulo(img, si, t):
    for g in GRUPOS[si]:
        if g[0][0] - 0.05 <= t < (g[-1][1] + 0.25):
            break
    else:
        return
    d = ImageDraw.Draw(img)
    # dos líneas como máximo
    lineas, cur = [], []
    for w in g:
        prueba = " ".join(x[2] for x in cur + [w])
        if cur and d.textlength(prueba, font=F_B) > 860:
            lineas.append(cur); cur = []
        cur.append(w)
    lineas.append(cur)
    y = 300
    for ln in lineas:
        ancho = d.textlength(" ".join(x[2] for x in ln), font=F_B)
        x = (W - ancho) / 2
        for (a, b, tx, m) in ln:
            dicha = t >= a
            col = (ROJO if m else (255, 255, 255)) if dicha else (200, 200, 205)
            alpha = 255 if dicha else 95
            sombra = Image.new("L", (1, 1))
            d.text((x + 3, y + 4), tx, font=F_B, fill=(0, 0, 0, int(alpha * 0.7)))
            d.text((x, y), tx, font=F_B, fill=(*col, alpha))
            x += d.textlength(tx + " ", font=F_B)
        y += 84


def bloom(im):
    a = np.asarray(im, np.float32) / 255
    br = np.clip((a.max(2, keepdims=True) - 0.72) / 0.28, 0, 1) * a
    g1 = np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    g2 = np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)), np.float32) / 255
    return np.clip(a + 0.55 * g1 + 0.45 * g2, 0, 1)


yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)).clip(0.3, 1)[..., None].astype(np.float32)
TOP = np.ones((H, 1, 1), np.float32); TOP[:640, 0, 0] = np.linspace(0.55, 1, 640)  # oscurece arriba para el texto
rng = np.random.default_rng(1)
total = REP[-1]["inicio_s"] + REP[-1]["dur_s"]
nfr = int(min(total, float(sys.argv[6]) if len(sys.argv) > 6 else 1e9) * fps)
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
       "-i", pref + ".wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
       "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
       "-shortest", "-movflags", "+faststart", out]
pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
ultimo = None
for f in range(nfr):
    t = f / fps
    si = max(k for k, r in enumerate(REP) if r["inicio_s"] <= t + 1e-6)
    r, (esc, texto, flags) = REP[si], SEG[si]
    ts = t - r["inicio_s"]
    p = os.path.join(cuadros, f"f_{f:05d}.png")
    if esc == "end":
        arr = np.zeros((H, W, 3), np.float32)
        A.niebla(arr, t, 0.35)
    elif os.path.exists(p):
        im = Image.open(p).convert("RGB")
        arr = bloom(im)
        arr = np.asarray(Image.fromarray((arr * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
                         .filter(ImageFilter.UnsharpMask(2, 60, 2)), np.float32)
        ultimo = arr
    else:
        arr = ultimo.copy() if ultimo is not None else np.zeros((H, W, 3), np.float32)
    if esc != "end":
        fl = [x for x in flags if not x.startswith("rayos:")]
        A.aplicar(arr, fl, t, ts, rng, lambda x, y: (x, y), fval)
        if "boom" in flags and ts < 0.25: arr *= 1 + 0.6 * (1 - ts / 0.25)
        if "stinger" in flags and 0.45 <= ts < 0.62: arr = arr * 0.3 + 180
        if "golpe_final" in flags:
            fin = r["inicio_s"] + LEAD + r["duracion_s"] - t
            if fin < 0: arr *= 0
        arr = arr * VIG * TOP
    arr += rng.normal(0, 4, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)  # grano
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if esc == "end":
        d = ImageDraw.Draw(capa)
        a = min(1, ts / 0.4)
        d.text((W / 2, 860), CFG.get("cierre", "SÍGUENOS"), font=F_END, fill=(255, 255, 255, int(255 * a)), anchor="mm")
        nx = fval(flags, "next:")
        if nx and ts > 1.6:
            d.text((W / 2, 1010), nx, font=F_END2, fill=(*ROJO, int(255 * min(1, (ts - 1.6) / 0.4))), anchor="mm")
    else:
        subtitulo(capa, si, t)
    img = Image.alpha_composite(img, capa).convert("RGB")
    pr.stdin.write(img.tobytes())
    if f % 240 == 0: print("montaje", f, "/", nfr, flush=True)
pr.stdin.close(); pr.wait()
print("LISTO", out)
