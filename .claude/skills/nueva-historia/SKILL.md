---
name: nueva-historia
description: Crea historias nuevas de terror, paranormales o de suspenso con giro para TikTok usando el agente guionista-terror. Úsalo cuando la persona pida ideas, una historia nueva o que mejoren una historia. Acepta un tema o subgénero opcional (p. ej. "/nueva-historia leyenda de la Llorona", "/nueva-historia 10 ideas", "/nueva-historia serie de 3 partes en un hospital").
---
# /nueva-historia

1. Interpreta los argumentos:
   - **"ideas"** o un número: modo ideas.
   - **Un tema, lugar o subgénero:** una historia completa sobre eso.
   - **Una historia pegada:** modo reescritura.
   - **Sin argumentos:** propone 8 ideas variadas.
2. Lanza `guionista-terror` con el modo, el tema y cualquier preferencia de la persona: duración, número de partes, si se cuenta en primera persona, tono.
3. Muestra el resultado a la persona.
   - **Ideas:** la lista numerada (título, gancho, giro) para que elija una. Si elige, vuelve al paso 2 en modo historia completa.
   - **Historia:** el texto narrado completo y, en 2–3 líneas, el giro y las pistas. Indica la ruta del archivo.
4. Haz commit y push de `historias_borrador/` a la rama de trabajo.
5. Pregunta si quiere convertirla en video. Si dice que sí, ejecuta `/serie-terror` pasando el contenido del archivo de la historia (texto + plan de video).
