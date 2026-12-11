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


def comprimir_pausas(x, max_pausa=0.3, umbral_db=-38):
    """Acorta los silencios internos de una frase a `max_pausa` segundos (con fundido corto)."""
    if len(x) == 0 or max_pausa is None:
        return x
    win = int(0.01 * SR); n = len(x) // win
    if n == 0:
        return x
    e = np.sqrt((x[:n * win].reshape(n, win) ** 2).mean(1))
    quieto = e < e.max() * 10 ** (umbral_db / 20)
    keep = np.ones(len(x), bool)
    maxw = int(max_pausa / 0.01)
    i = 0
    while i < n:
        if quieto[i]:
            j = i
            while j < n and quieto[j]: j += 1
            if j - i > maxw and i > 0 and j < n:  # solo pausas internas
                c0 = i + maxw // 2; c1 = j - (maxw - maxw // 2)
                keep[c0 * win:c1 * win] = False
            i = j
        else:
            i += 1
    y = x[keep]
    return y


def personaje(seg):
    """Nombre del personaje del segmento (flag `voz:<personaje>`) o None (narradora)."""
    return next((f[4:] for f in seg.get("flags", ()) if f.startswith("voz:")), None)


def perfil_voz(seg, cfg):
    """(voz, rate, pitch, volume) del segmento.

    Orden: `voz.personajes[<personaje>]` si el segmento tiene `voz:<personaje>`;
    si no, `voz.susurro` para textos que empiezan con «, y `voz.normal` para el resto.
    Cada perfil puede traer su propia "voz"; si no, usa `voz.voz`.
    """
    v = cfg.get("voz", {})
    pj = personaje(seg)
    if pj is not None:
        if pj not in v.get("personajes", {}):
            raise KeyError(f"personaje de voz '{pj}' no está en voz.personajes")
        p = v["personajes"][pj]
    else:
        p = v.get("susurro" if seg["text"].startswith("«") else "normal", {})
    return (p.get("voz", v.get("voz", "es-MX-DaliaNeural")), p.get("rate", "-8%"), p.get("pitch", "-2Hz"), p.get("volume", "+0%"))


def con_eco(seg, cfg):
    """Los susurros llevan eco; un personaje solo si su perfil dice "eco": true."""
    pj = personaje(seg)
    if pj is not None:
        return bool(cfg.get("voz", {}).get("personajes", {}).get(pj, {}).get("eco", False))
    return seg["text"].startswith("«")


def _pausas(clip, seg, cfg):
    """Si la historia define voz.pausa_max, acorta las pausas largas (salvo flags `pasos` o `pausas_largas`)."""
    pm = cfg.get("voz", {}).get("pausa_max")
    if pm is None or {"pasos", "pausas_largas"} & set(seg.get("flags", ())):
        return clip
    return comprimir_pausas(clip, float(pm))


def sintetizar(segmentos, cfg, modo, cache="voz_cache"):
    """Devuelve (lista de clips numpy o None por segmento, mensaje)."""
    n = len(segmentos)
    if modo in (None, "no"):
        return [None] * n, "sin voz"
    if modo != "auto":
        clips = []
        for i in range(n):
            fs = sorted(glob.glob(os.path.join(modo, f"{i + 1:02d}.*")))
            clips.append(_pausas(recortar_silencio(decodificar(fs[0])), segmentos[i], cfg) if fs else None)
        faltan = [i + 1 for i, c in enumerate(clips) if c is None]
        return clips, f"voz grabada de {modo}" + (f" (faltan segmentos {faltan})" if faltan else "")
    os.makedirs(cache, exist_ok=True)
    v = cfg.get("voz", {})
    for s in segmentos:  # un personaje mal escrito es un error del JSON, no falta de red
        pj = personaje(s)
        if pj is not None and pj not in v.get("personajes", {}):
            raise KeyError(f"personaje de voz '{pj}' no está en voz.personajes")
    clips = []
    try:
        for s in segmentos:
            voz, rate, pitch, vol = perfil_voz(s, cfg)
            texto = texto_hablado(s["text"], cfg.get("pronunciacion"))
            clave = hashlib.sha1(f"{voz}|{rate}|{pitch}|{vol}|{texto}".encode()).hexdigest()[:16]
            ruta = os.path.join(cache, clave + ".mp3")
            if not os.path.exists(ruta) or os.path.getsize(ruta) == 0:
                asyncio.run(_edge(texto, voz, rate, pitch, vol, ruta))
            clips.append(_pausas(recortar_silencio(decodificar(ruta)), s, cfg))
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
