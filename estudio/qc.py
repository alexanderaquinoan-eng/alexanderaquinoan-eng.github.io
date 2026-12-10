"""Control de calidad de un video terminado.

Uso:  python3 qc.py salida/parte1.mp4
Revisa formato (TikTok vertical), duración, peso, volumen (LUFS), picos y silencios,
lee el reporte de voz que dejó render.py y arma una hoja de cuadros para revisión visual
(salida/parte1.mp4.hoja.png). Sale con código 1 si algo no pasa.
"""
import json, os, re, subprocess, sys

ruta = sys.argv[1]
fallas, avisos = [], []

info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", ruta],
                                 capture_output=True, text=True, check=True).stdout)
v = next(s for s in info["streams"] if s["codec_type"] == "video")
a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
dur = float(info["format"]["duration"]); mb = os.path.getsize(ruta) / 1e6
fps = eval(v["r_frame_rate"])

print(f"Video: {v['width']}x{v['height']} {fps:.0f} fps {v['codec_name']} {v.get('pix_fmt')} | {dur:.1f} s | {mb:.1f} MB")
if (v["width"], v["height"]) != (1080, 1920): fallas.append("resolución no es 1080x1920")
if v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p": fallas.append("códec debe ser h264 yuv420p")
if not 24 <= fps <= 60: fallas.append("fps fuera de rango")
if dur > 180: avisos.append("dura más de 3 min: en TikTok rinde mejor 45–90 s por parte")
if dur < 15: avisos.append("muy corto (<15 s)")
if mb > 250: fallas.append("pesa más de 250 MB")
if a is None: fallas.append("no tiene audio")
else:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ruta, "-af", "ebur128=peak=true,silencedetect=n=-50dB:d=2.5", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])
    silencios = re.findall(r"silence_start: ([\d.]+)", r)
    print(f"Audio: {lufs:.1f} LUFS integrado, pico real {tp:.1f} dBFS, silencios largos: {len(silencios)}")
    if not -17 <= lufs <= -11: avisos.append(f"volumen {lufs:.1f} LUFS (ideal -14 para TikTok)")
    if tp > -0.5: fallas.append(f"pico real {tp:.1f} dBFS: riesgo de distorsión")
    if silencios: avisos.append(f"silencios de más de 2.5 s en {', '.join(s[:5] for s in silencios)} s")

rep = ruta + ".reporte.json"
if os.path.exists(rep):
    R = json.load(open(rep, encoding="utf-8"))
    print("Voz:", R["voz"])
    if "NO DISPONIBLE" in R["voz"]: avisos.append("se pidió voz pero no estuvo disponible")
    for s in R["segmentos"]:
        if s.get("problemas"):
            avisos.append(f"voz seg {s['segmento']} ({s['texto'][:35]}…): {', '.join(s['problemas'])}")
    for s in R["segmentos"]:
        if s.get("duracion_s") and s["duracion_s"] + 0.2 > s["dur_s"]:
            fallas.append(f"seg {s['segmento']}: la voz no cabe en su escena")

# hoja de cuadros: uno cada ~dur/12 s
n = 12
hoja = ruta + ".hoja.png"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta, "-vf", f"fps={n / dur},scale=270:480,tile=6x2", "-frames:v", "1", hoja])
print("Hoja de cuadros:", hoja)

for x in avisos: print("  AVISO:", x)
for x in fallas: print("  FALLA:", x)
print("RESULTADO:", "NO PASA" if fallas else ("PASA con avisos" if avisos else "PASA"))
sys.exit(1 if fallas else 0)
