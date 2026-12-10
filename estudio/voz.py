"""Narración para los videos.

Modos:
  - "no":      sin voz (solo texto en pantalla).
  - "auto":    voz neuronal en español con edge-tts (necesita acceso a speech.platform.bing.com).
  - <carpeta>: tu propia voz grabada, un archivo por segmento: 01.mp3, 02.m4a, 03.wav...
               (el número es la posición del segmento dentro de la parte, empezando en 1).

También mide la calidad de cada clip (picos, saturación, volumen, silencios y velocidad)
para que el supervisor de voz pueda revisarla.
"""
import asyncio, glob, hashlib, json, os, re, subprocess
import numpy as np

SR = 44100


def texto_hablado(texto, pronunciacion):
    t = texto.replace("*", "").replace("«", "").replace("»", "").replace("…", "... ")
    for k, v in (pronunciacion or {}).items():
        t = t.replace(k, v)
    return re.sub(r"\s+", " ", t).strip()


def decodificar(ruta):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", ruta, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def recortar_silencio(x, umbral_db=-45, margen=0.05):
    if len(x) == 0:
        return x
    env = np.abs(x)
    th = 10 ** (umbral_db / 20) * max(env.max(), 1e-9)
    idx = np.where(env > th)[0]
    if len(idx) == 0:
        return x[:0]
    m = int(margen * SR)
    return x[max(0, idx[0] - m): idx[-1] + m]


async def _edge(texto, voz, rate, pitch, volume, ruta):
    import edge_tts
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    c = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, volume=volume, proxy=proxy)
    await c.save(ruta)


def sintetizar(segmentos, cfg, modo, cache="voz_cache"):
    """Devuelve (lista de clips numpy o None por segmento, mensaje)."""
    n = len(segmentos)
    if modo in (None, "no"):
        return [None] * n, "sin voz"
    if modo != "auto":
        clips = []
        for i in range(n):
            fs = sorted(glob.glob(os.path.join(modo, f"{i + 1:02d}.*")))
            clips.append(recortar_silencio(decodificar(fs[0])) if fs else None)
        faltan = [i + 1 for i, c in enumerate(clips) if c is None]
        return clips, f"voz grabada de {modo}" + (f" (faltan segmentos {faltan})" if faltan else "")
    os.makedirs(cache, exist_ok=True)
    v = cfg.get("voz", {})
    clips = []
    try:
        for s in segmentos:
            susurro = s["text"].startswith("«")
            p = v.get("susurro" if susurro else "normal", {})
            voz = p.get("voz", v.get("voz", "es-MX-DaliaNeural"))
            rate, pitch, vol = p.get("rate", "-8%"), p.get("pitch", "-2Hz"), p.get("volume", "+0%")
            texto = texto_hablado(s["text"], cfg.get("pronunciacion"))
            clave = hashlib.sha1(f"{voz}|{rate}|{pitch}|{vol}|{texto}".encode()).hexdigest()[:16]
            ruta = os.path.join(cache, clave + ".mp3")
            if not os.path.exists(ruta) or os.path.getsize(ruta) == 0:
                asyncio.run(_edge(texto, voz, rate, pitch, vol, ruta))
            clips.append(recortar_silencio(decodificar(ruta)))
        return clips, "voz neuronal edge-tts"
    except Exception as e:  # sin red o servicio bloqueado: seguimos sin voz
        return [None] * n, f"VOZ NO DISPONIBLE ({type(e).__name__}: {str(e)[:120]}). Se generó sin voz."


def analizar(clip, texto):
    """Métricas de calidad de un clip de voz."""
    if clip is None or len(clip) == 0:
        return {"ok": False, "problema": "sin audio"}
    dur = len(clip) / SR
    pico = float(np.abs(clip).max())
    sat = float(np.mean(np.abs(clip) > 0.99))
    rms_db = float(20 * np.log10(np.sqrt(np.mean(clip ** 2)) + 1e-9))
    ventana = int(0.05 * SR)
    trozos = clip[: len(clip) // ventana * ventana].reshape(-1, ventana)
    e = 20 * np.log10(np.sqrt((trozos ** 2).mean(1)) + 1e-9)
    silencio = float(np.mean(e < rms_db - 25))
    letras = len(re.sub(r"[^\wáéíóúñü]", "", texto.lower()))
    vel = letras / dur
    problemas = []
    if sat > 0.001: problemas.append("saturación (clipping)")
    if rms_db < -32: problemas.append("volumen muy bajo")
    if silencio > 0.45: problemas.append("demasiados silencios")
    if vel > 17: problemas.append("habla muy rápido")
    if vel < 6: problemas.append("habla muy lento")
    return {"ok": not problemas, "duracion_s": round(dur, 2), "pico": round(pico, 3), "saturacion": round(sat, 5),
            "rms_db": round(rms_db, 1), "silencio": round(silencio, 2), "letras_por_s": round(vel, 1), "problemas": problemas}
