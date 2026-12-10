"""Render de videos verticales de terror para TikTok (1080x1920, 30 fps).

Uso:
  python3 render.py historias/3-07.json 1 salida/parte1.mp4                 # sin voz
  python3 render.py historias/3-07.json 1 salida/parte1.mp4 --voz auto      # voz neuronal (edge-tts)
  python3 render.py historias/3-07.json 1 salida/parte1.mp4 --voz mi_voz/   # tu voz grabada (01.mp3, 02.mp3...)
  python3 render.py historias/3-07.json 1 salida/prev --preview             # solo cuadros PNG + audio, rápido
"""
import argparse, json, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import escenas as S
import voz as V

ap = argparse.ArgumentParser()
ap.add_argument("historia"); ap.add_argument("parte", type=int); ap.add_argument("salida")
ap.add_argument("--preview", action="store_true", help="solo cuadros PNG de muestra y el audio")
ap.add_argument("--voz", default="no", help="no | auto | carpeta con 01.mp3, 02.mp3...")
args = ap.parse_args()
CFG = json.load(open(args.historia, encoding="utf-8"))
PART, OUT, FAST = args.parte, args.salida, args.preview
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)

W, H, FPS, SR = 1080, 1920, 30, 44100
rng = np.random.default_rng(PART)

# ---------------- tiempos (se adaptan a la voz si hay) ----------------
segs = [dict(scene=sc, text=tx, flags=set(fl)) for sc, tx, fl in CFG["partes"][str(PART)]]
clips, MSG_VOZ = V.sintetizar(segs, CFG, args.voz, cache=os.path.join(os.path.dirname(os.path.abspath(__file__)), "voz_cache"))
print("Voz:", MSG_VOZ)
VOZ_LEAD = 0.25
t = 0.0
for s, clip in zip(segs, clips):
    plain, flags = s["text"].replace("*", ""), s["flags"]
    if "end" in flags: dur = 5.5
    elif "title" in flags: dur = max(2.8, len(plain) * 0.06 + 1.2)
    else: dur = min(6.0, max(2.3, len(plain) * 0.062 + 1.0))
    s["voz_t"] = VOZ_LEAD + (0.45 if "stinger" in flags else 0)
    if clip is not None:
        dur = max(2.0 if "end" not in flags else 5.5, s["voz_t"] + len(clip) / SR + 0.45)
    if "stinger" in flags: dur += 0.8
    s.update(t0=t, dur=dur, clip=clip)
    t += dur
TOTAL = t
NF = int(TOTAL * FPS)
print(f"Parte {PART}: {TOTAL:.1f}s, {NF} cuadros")

# ---------------- texto ----------------
BOLD = ImageFont.truetype(S.F + "DejaVuSans-Bold.ttf", 68)
BIG = ImageFont.truetype(S.F + "DejaVuSans-Bold.ttf", 84)
WHISPER = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf", 80)
SMALL = ImageFont.truetype(S.F + "DejaVuSans-Bold.ttf", 40)
RED = (235, 30, 30)

def caption(text, flags):
    whisper = text.startswith("«")
    f = WHISPER if whisper else (BIG if ("title" in flags or "end" in flags) else BOLD)
    base = (200, 215, 235) if whisper else (255, 255, 255)
    words = []
    text = re.sub(r"\*([,.;:!?…]+)", r"\1*", text)
    for i, part in enumerate(re.split(r"\*", text)):
        for wd in part.split():
            words.append((wd, RED if i % 2 else base))
    maxw = 860
    lines, cur, cw = [], [], 0
    sp = f.getlength(" ")
    for wd, col in words:
        wl = f.getlength(wd)
        if cur and cw + sp + wl > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + wl
        cur.append((wd, col, wl))
    if cur: lines.append((cur, cw))
    lh = int(f.size * 1.25)
    img = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for li, (ln, lw) in enumerate(lines):
        x = 510 - lw / 2
        for wd, col, wl in ln:
            d.text((x, 20 + li * lh), wd, font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0))
            x += wl + sp
    return np.asarray(img).astype(np.float32)

for s in segs:
    s["cap"] = caption(s["text"], s["flags"])

def blit(frame, rgba, x, y, a):
    h, w = rgba.shape[:2]
    h = min(h, H - y)
    region = frame[y:y + h, x:x + w]
    al = rgba[:h, :, 3:4] / 255.0 * a
    region[:] = region * (1 - al) + rgba[:h, :, :3] * al

tag = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
label = CFG.get("etiquetas", {}).get(str(PART), f"PARTE {PART}")
tw = SMALL.getlength(label)
td.rounded_rectangle([510 - tw / 2 - 26, 10, 510 + tw / 2 + 26, 80], 14, fill=(170, 10, 10, 230))
td.text((510, 45), label, font=SMALL, fill=(255, 255, 255), anchor="mm")
TAG = np.asarray(tag).astype(np.float32)

# ---------------- escenas ----------------
cache = {}
CHAIR, PIV = S.chair_layer(1.15)
def scene_img(name):
    if name in cache: return cache[name]
    extra = None
    if name == "nursery": im = S.nursery()
    elif name in ("cam", "camzoom", "chair"): im = S.nursery()
    elif name == "woman": im = S.nursery(woman=True)
    elif name == "clock": im = S.clock()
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
    else: im = S.dark()
    cache[name] = (im, extra)
    return cache[name]

ROCK_P = 1.6
def chair_angle(ts): return 7.0 * math.sin(2 * math.pi * ts / ROCK_P)

yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.75 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2, 0, 1))[..., None].astype(np.float32)
GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
MONO = ImageFont.truetype(S.F + "DejaVuSansMono-Bold.ttf", 46)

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
    # zoom lento (más agresivo en camzoom)
    z = 1.0 + (0.35 if name == "camzoom" else 0.07) * p
    cw = min(S.W2, W * 1.1 / z); ch = cw * H / W
    cx, cy = S.W2 / 2, S.H2 / 2
    if name == "camzoom": cx, cy = 985 - (985 - S.W2 / 2) * (1 - p), 1450 - (1450 - S.H2 / 2) * (1 - p)
    if "shake" in flags:
        cx += rng.normal(0, 7); cy += rng.normal(0, 7)
    x0 = min(max(cx - cw / 2, 0), S.W2 - cw); y0 = min(max(cy - ch / 2, 0), S.H2 - ch)
    fr = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    # elementos dinámicos
    if name == "monitor" and extra is not None:
        d = ImageDraw.Draw(fr)
        sc = W / cw
        bx, by = (extra[0] - x0) * sc, (extra[3] - y0) * sc + 40 * sc
        lvl = 0.3 + 0.7 * abs(math.sin(tt * 7.3) * math.sin(tt * 3.1)) if "lullaby" in flags else 0.12 + 0.1 * abs(math.sin(tt * 13))
        for k in range(10):
            on = k < lvl * 10
            col = (60, 230, 90) if k < 6 else ((240, 200, 40) if k < 8 else (240, 50, 40))
            d.rectangle([bx + k * 56 * sc, by, bx + k * 56 * sc + 42 * sc, by + 50 * sc], fill=col if on else (30, 32, 30))
        d.text(((extra[0] - x0) * sc + 18, (extra[1] - y0) * sc + 12), "03:07", font=MONO, fill=(200, 255, 200))
    arr = np.asarray(fr).astype(np.float32)
    if name in ("cam", "camzoom"):
        g = arr.mean(2, keepdims=True) * 2.6 + 12
        arr = np.concatenate([g * 0.35, g, g * 0.42], 2)
    # parpadeo
    flick = 1.0 - (0.25 if rng.random() < 0.04 else 0.0) - 0.04 * rng.random()
    if name in ("candle", "photo"): flick *= 0.85 + 0.15 * math.sin(tt * 11) * math.sin(tt * 4.3)
    arr *= flick
    # grano
    gn = GRAIN[fi % 6]
    gn = np.repeat(np.repeat(gn, 2, 0), 2, 1)[..., None]
    arr += gn * (16 if name in ("cam", "camzoom", "monitor") else 8)
    arr *= VIG
    # glitch en sustos
    if ("stinger" in flags or "boom" in flags) and ts < 0.35:
        for _ in range(6):
            yb = rng.integers(0, H - 80); hb = rng.integers(10, 80)
            arr[yb:yb + hb] = np.roll(arr[yb:yb + hb], rng.integers(-60, 60), 1)
        arr[..., 0] = np.roll(arr[..., 0], 12, 1)
        if ts < 0.08: arr = arr * 0.3 + 160
    # entrada desde negro al cambiar de escena
    if si == 0 or segs[si - 1]["scene"] != name:
        arr *= min(1.0, ts / 0.25)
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
    # texto
    a = min(1.0, ts / 0.2)
    cap = s["cap"]
    ycap = 1080 if "end" not in flags else 780
    if "title" in flags: ycap = 820
    if name == "clock": ycap = 1300
    if name in ("photo", "phone"): ycap = 1430
    blit(out, cap, 0, ycap, a)
    if "end" in flags:
        nxt = [f for f in flags if f.startswith("next:")][0][5:]
        if ts > 1.2:
            if "e1" not in s:
                im2 = Image.new("RGBA", (W, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im2)
                d.text((510, 110), "SÍGUEME", font=ImageFont.truetype(S.F + "DejaVuSans-Bold.ttf", 120), fill=(235, 30, 30), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
                d.text((510, 250), nxt, font=ImageFont.truetype(S.F + "DejaVuSans-Bold.ttf", 60), fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
                s["e1"] = np.asarray(im2).astype(np.float32)
            blit(out, s["e1"], 0, 1220, min(1.0, (ts - 1.2) / 0.3) * (0.75 + 0.25 * math.sin(tt * 6)))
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
def gate(flag, fade=0.4):
    g = np.zeros(N)
    for s in segs:
        if flag in s["flags"]:
            g[int(s["t0"] * SR):int((s["t0"] + s["dur"]) * SR)] = 1
    k = int(fade * SR)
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

# dron grave
drone = 0.16 * np.sin(2 * np.pi * 55 * tA) + 0.12 * np.sin(2 * np.pi * 55.6 * tA) + 0.05 * np.sin(2 * np.pi * 82.7 * tA)
drone += 0.6 * lowpass(rng.normal(0, 1, N), 180)
drone *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * tA)
drone *= 1 - 0.75 * gate("silence", 0.3)

# cajita de música (melodía original en La menor, 3/4)
def midi(m): return 440 * 2 ** ((m - 69) / 12)
mel = [(69, 1), (72, 1), (76, 1), (74, 2), (72, 1), (71, 1), (68, 1), (71, 1), (69, 3),
       (76, 1), (77, 1), (76, 1), (74, 1), (72, 1), (71, 1), (72, 1), (71, 1), (68, 1), (69, 3)]
bass = [57, 50, 52, 57, 57, 50, 52, 57]
beat = 60 / 66
box = np.zeros(N)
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

fx = np.zeros(N)
def add(t0, sig):
    i0 = int(t0 * SR); L = min(len(sig), N - i0)
    if L > 0: fx[i0:i0 + L] += sig[:L]
def env_t(secs): return np.arange(int(secs * SR)) / SR

def thump(amp=1.0):
    t_ = env_t(0.3); return amp * 0.9 * np.sin(2 * np.pi * (60 - 30 * t_) * t_) * np.exp(-t_ * 16)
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
def creak():
    t_ = env_t(0.55)
    rate = 25 + 90 * t_ / 0.55
    ph = np.cumsum(rate) / SR
    imp = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    k = env_t(0.02)
    res = np.sin(2 * np.pi * 720 * k) * np.exp(-k * 220) + 0.6 * np.sin(2 * np.pi * 1480 * k) * np.exp(-k * 300)
    y = np.convolve(imp, res)[:len(t_)] * np.sin(np.pi * t_ / 0.55)
    return 0.55 * y

for s in segs:
    f, t0, dur = s["flags"], s["t0"], s["dur"]
    if "stinger" in f: add(t0, stinger())
    elif "boom" in f: add(t0, boom())
    if "heart" in f:
        b = t0 + 0.1
        while b < t0 + dur:
            add(b, thump()); add(b + 0.22, thump(0.7)); b += 0.78
    if "creak" in f:
        c = t0 + ROCK_P / 4 - 0.27
        while c < t0 + dur:
            add(max(c, t0), creak()); c += ROCK_P / 2
static = highpass(rng.normal(0, 1, N), 3000) * 0.05 * gate("static", 0.2)

music = drone * 0.55 + box * 1.0 + static
fxb = fx * 0.8
# ---------------- voz ----------------
voice = np.zeros(N)
reporte = []
for i, s in enumerate(segs):
    c = s["clip"]
    reporte.append(dict(segmento=i + 1, texto=s["text"], **V.analizar(c, V.texto_hablado(s["text"], CFG.get("pronunciacion")))))
    if c is None: continue
    c = c / (np.sqrt(np.mean(c ** 2)) + 1e-9) * 0.12          # mismo volumen en todas las frases
    if s["text"].startswith("«"):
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
    for k, fi in enumerate(sorted(set([int((s["t0"] + min(1.0, s["dur"] * 0.6)) * FPS) for s in segs]))):
        Image.fromarray(render_frame(fi)).save(f"{OUT}_f{k:02d}.png")
    print("vista previa lista:", OUT + "_fNN.png")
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
