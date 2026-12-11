---
name: serie-terror
description: Convierte una historia de terror en una serie de videos de TikTok con voz, ilustraciones, sonido y control de calidad, usando el equipo de agentes (director-creativo, supervisor-video, supervisor-voz, supervisor-ilustracion). Úsalo cuando la persona pase una historia y pida los videos.
---
# /serie-terror

La historia viene en los argumentos o en el mensaje. Coordina al equipo de `.claude/agents/` en este orden. Si un agente no está disponible, haz tú su parte siguiendo su archivo.

1. **Adaptación y vista previa.** Lanza `director-creativo` con:
   - La historia completa.
   - El nombre corto de la serie (p. ej. `la-llamada`).
   - La instrucción: escribir `estudio/historias/<nombre>.json`, dibujar las escenas que falten y generar vistas previas de cada parte con `--preview --voz auto` en `estudio/salida/<nombre>/prevN`.
2. **Revisión en paralelo.** Lanza a la vez `supervisor-video`, `supervisor-voz` y `supervisor-ilustracion`. A cada uno pásale la ruta del JSON, las PNG `prevN_fNN.png` y los `prevN.reporte.json`.
3. **Correcciones.** Si alguno dice CAMBIOS, devuelve sus listas juntas al `director-creativo`. Repite el paso 2 solo con los supervisores que pidieron cambios, como máximo 2 rondas. Si la voz sale BLOQUEADO, sigue sin voz y avísalo al final.
4. **Render final.** Pide al `director-creativo` los videos finales con `--voz auto` (o la carpeta de voz grabada que indique la persona) en `videos_terror/<nombre>_parteN.mp4`, y que corra `qc.py` sobre cada uno.
5. **Control final.** Lanza `supervisor-video` y `supervisor-voz` sobre los .mp4 finales. Corrige lo que salga como FALLA.
6. **Entrega.**
   - Junto a los videos, escribe `videos_terror/<nombre>_GUION.md` con el guion, las descripciones con hashtags por parte y los consejos para publicar.
   - Haz commit y push a la rama de trabajo.
   - Dale a la persona un link de descarga por video. Si el repositorio es público, el formato es `https://github.com/<owner>/<repo>/raw/<rama>/videos_terror/<archivo>.mp4`. Así puede bajarlos desde el celular.
   - Resume los veredictos de los supervisores en 3–5 líneas.

No subas nada a TikTok ni a ninguna otra red: los videos los publica la persona.
