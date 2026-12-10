# Estudio de videos de terror para TikTok

Convierte una historia en una serie de videos verticales (1080x1920) con escenas ilustradas, texto animado, sonido y voz (opcional).

## Equipo de agentes (`.claude/agents/`)
| Agente | Qué hace |
|---|---|
| `director-creativo` | Adapta la historia: ganchos, ritmo, partes, escenas y efectos. Escribe el JSON, dibuja escenas nuevas y renderiza. |
| `supervisor-video` | Revisa formato, ritmo, zonas seguras de TikTok, legibilidad del texto y el resultado del control de calidad. |
| `supervisor-voz` | Revisa el guion hablado, la pronunciación, los parámetros de la voz, la calidad (volumen, saturación, velocidad) y la mezcla con la música. |
| `supervisor-ilustracion` | Revisa las escenas: composición, siluetas legibles, continuidad y que cada imagen cuente lo que dice el texto. |

Todo el flujo se lanza con el comando **`/serie-terror`** más la historia pegada.

## Herramientas
```bash
cd estudio
python3 render.py historias/3-07.json 1 salida/prev1 --preview          # cuadros PNG de muestra (rápido)
python3 render.py historias/3-07.json 1 salida/parte1.mp4 --voz auto    # video final con voz neuronal
python3 qc.py salida/parte1.mp4                                         # control de calidad + hoja de cuadros
```
`--voz` acepta tres valores:
- `no` (sin voz).
- `auto` (edge-tts, necesita acceso de red a `speech.platform.bing.com`; si no lo hay, el video se genera sin voz y avisa).
- Una carpeta con tu voz grabada: `01.mp3`, `02.m4a`… un archivo por segmento, en orden.

Cada render deja `salida/X.mp4.reporte.json` con los tiempos y las métricas de voz por segmento.

## Formato de una historia (`historias/<nombre>.json`)
```json
{
 "titulo": "3:07",
 "voz": {"voz": "es-MX-DaliaNeural",
         "normal": {"rate": "-8%", "pitch": "-2Hz"},
         "susurro": {"rate": "-22%", "pitch": "-6Hz", "volume": "-10%"}},
 "pronunciacion": {"3:07": "tres y siete"},
 "etiquetas": {"3": "PARTE 3 · FINAL"},
 "partes": {"1": [["clock", "Todas las noches, a las *3:07*…", ["title", "static"]], ...]}
}
```
- Un segmento es `[escena, texto, efectos]`.
- `*palabra*` se pinta en rojo.
- Un texto que empieza con `«` es un susurro: letra cursiva, voz más lenta y con eco.

### Escenas disponibles (`escenas.py`)
| Escena | Qué muestra |
|---|---|
| `nursery` | Cuarto del bebé con luna, cuna y mecedora. |
| `woman` | El mismo cuarto con una mujer de espaldas. |
| `cam` / `camzoom` | El cuarto visto en una cámara nocturna verde con REC. `camzoom` acerca hacia la mecedora. |
| `chair` | El cuarto enfocado en la mecedora. |
| `crib` | Barrotes de la cuna y las manitas del bebé. |
| `monitor` | Monitor de bebé con barras de sonido. |
| `clock` | Reloj rojo con "3:07". |
| `hall` | Pasillo con luz bajo la puerta. |
| `door` | Puerta de cerca. |
| `candle` / `candleout` / `photo` | Repisa con vela y foto (vela encendida, apagada o foto de cerca). |
| `phone` | Llamadas sin respuesta en el celular. |
| `fridge` | Refri abierto. |
| `mirror` | Espejo empañado. |
| `dark` | Negro con humo, para susurros. |
| `end` | Pantalla final con "SÍGUEME". |

Para una historia nueva, añade funciones en `escenas.py` y regístralas en `scene_img()` de `render.py`.

### Efectos (flags)
| Efecto | Qué hace |
|---|---|
| `title` | Texto grande arriba, para el gancho. |
| `end` | Cierre. Añade también `next:TEXTO` con lo que viene. |
| `lullaby` | Cajita de música. |
| `creak` + `rock` | Crujido sincronizado con la mecedora que se balancea. |
| `heart` | Latidos. |
| `stinger` | Susto fuerte con glitch. |
| `boom` | Golpe grave con glitch corto. |
| `static` | Estática. |
| `shake` | Cámara temblando. |
| `silence` | Baja el ambiente. |

## Reglas de calidad (las que aplican los supervisores)
- **Gancho:** se lee en los primeros 2 segundos.
- **Duración:** 45–90 s por parte. Cada parte termina con una pregunta o un suspenso.
- **Zonas seguras de TikTok:** el texto debe quedar entre y=250 y y=1550 y a la izquierda de x=950.
- **Audio:** volumen de −14 LUFS ±3, pico real por debajo de −1 dBFS y sin silencios de más de 2.5 s.
- **Voz:** de 9 a 15 letras por segundo, sin saturación. Los números y las horas van escritos como se dicen.
- **Peso:** menos de 250 MB por video (normalmente quedan entre 30 y 50 MB).
