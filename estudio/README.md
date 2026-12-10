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
python3 render.py historias/3-07.json 1 salida/prev1 --preview          # cuadros PNG de muestra (rápido), uno por segmento
python3 render.py historias/3-07.json 1 salida/prev1 --preview --cuadros 3   # 3 cuadros por segmento (inicio/medio/final) para revisar el movimiento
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
Campos opcionales (si faltan, todo funciona como antes):
- `voz.personajes`: voces por personaje, se eligen con el flag `voz:<personaje>`. Cada perfil acepta `voz`, `rate`, `pitch`, `volume` y `eco` (true = con eco, como los susurros). Ejemplo en `historias/no-hagas-ruido.json`:
  ```json
  "personajes": {"nina": {"voz": "es-US-PalomaNeural", "rate": "-10%", "pitch": "+35Hz"},
                 "padre": {"voz": "es-MX-JorgeNeural", "rate": "-6%", "pitch": "-4Hz", "eco": true},
                 "policia": {"voz": "es-US-AlonsoNeural", "rate": "+6%"},
                 "fria": {"voz": "es-MX-DaliaNeural", "rate": "-8%", "pitch": "-6Hz"}}
  ```
  No hay voces infantiles en edge-tts: la niña es una voz femenina con el tono subido.
- `voz.pausa_max`: acorta los silencios internos de cada frase (edge-tts deja ~0.6 s en cada punto) a este máximo en segundos. No se aplica a segmentos con `pasos` o `pausas_largas`.
- `ritmo`: `{"entrada": 0.25, "cola": 0.45, "min": 2.0}`: silencio antes de cada frase, aire después y duración mínima de un segmento con voz. Bájalos para historias largas que deben caber en 90 s (mantén `entrada + cola` ≥ 0.25 para que `qc.py` no marque "la voz no cabe").
- `cierre`: palabra grande de la pantalla final (por defecto "SÍGUEME").
- `etiquetas`: texto de la etiqueta roja de arriba por parte (p. ej. `"1": "HISTORIA COMPLETA"`).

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
| `clock` / `clock:2:40` | Reloj rojo con "3:07" (o la hora que pongas después de `:`). |
| `hall` | Pasillo con luz bajo la puerta. |
| `door` | Puerta de cerca. |
| `candle` / `candleout` / `photo` | Repisa con vela y foto (vela encendida, apagada o foto de cerca). |
| `phone` | Llamadas sin respuesta en el celular. |
| `fridge` | Refri abierto. |
| `mirror` | Espejo empañado. |
| `dark` | Negro con humo, para susurros. |
| `end` | Pantalla final con "SÍGUEME" (o `cierre`). |

Escenas de "No hagas ruido" (personajes fijos: **mujer** = moño desordenado + suéter gris grande; **Valeria** = rizos castaños + pijama amarilla con estrellas; **padre** = barba de días + chaqueta oscura). Casi todas tienen animación propia (`animar()` en `escenas.py`):
| Escena | Qué muestra | Se mueve |
|---|---|---|
| `rendija_ojos` | Ojos de la mujer por la rendija del clóset. | La mirada salta de un lado a otro. |
| `cocina` | Ventana rota con luna, vidrios en la barra. | Con `vidrio` caen vidrios del hueco; destellos. |
| `pasillo_huida` | La mujer cargando a Valeria por el pasillo, contraluz de ventana. | (usa `shake` + `cam:pan`) |
| `closet_abrazo` | Dentro del clóset: le tapa la boca a Valeria; línea de luz de la puerta. | (usa `respira`) |
| `celular_cara` | Perfil iluminado por el celular con "911" marcado y el pulgar quieto. | Con `apagar` la pantalla se apaga. |
| `rendija_escalera` | Por la rendija: escalera y la sombra del hombre en la pared. | La sombra sube un escalón por cada paso (`pasos`); `sombra:N` fija el escalón inicial (0–4). |
| `nina_cerca` | Primer plano de Valeria llorando, el brazo de la mamá apretándola. | Lágrimas que resbalan. |
| `perilla` | Macro de la perilla del clóset y la línea de luz de la puerta. | La perilla gira y la línea de luz se abre. |
| `policia` | Puerta abierta, policía en contraluz con linterna. | (usa `patrulla` + `linterna`) |
| `padre_cartel` | El padre con el cartel arrugado "DESAPARECIDA" y la foto de Valeria. | (usa `patrulla` + `linterna:suave`) |
| `esposada` | La mujer de rodillas esposada; Valeria en brazos del padre la mira. | — |

Utilidades para dibujar personajes nuevos: `capa()` + `rellenar()` (siluetas por partes), `borde()` (borde de luz del lado de la luz o contraluz), `mapa_luz()` + `iluminar()` (un solo foco), `rizos()`, `mono()`, `estrella()`. Registra la escena en `NUEVAS` de `render.py` (o en `scene_img()`), su punto de interés en `S.FOCO` y, si lleva linterna, su origen en `S.LINTERNA`.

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
| `silence` | Baja el ambiente. Al cambiar de escena, entra con fundido desde negro. |
| `mudo` | Silencio total: sin dron, sin música y corta las colas de los sonidos anteriores (la voz sí suena). |
| `pausa:S` | S segundos de silencio antes de la voz (p. ej. `pausa:1.1` antes del "…Mamá"). |
| `voz:<personaje>` | Usa la voz de `voz.personajes`. |
| `rotulo:TEXTO` | Rótulo grande arriba (y≈345) que entra con impacto. `*palabra*` en rojo. Si el segmento siguiente repite el mismo rótulo, se queda sin volver a entrar. |
| `sin_texto` | Oculta el subtítulo; el rótulo baja al centro (y≈820). |
| `pasos` | Pasos de madera con crujido, uno por cada palabra del rótulo, sincronizados con el arranque de cada palabra hablada (p. ej. "Uno… Dos… Tres…" + `rotulo:1... 2... 3...`): cada número aparece con su paso. |
| `respira` | Respiración agitada + la luz "respira". |
| `vidrio` | Vidrio que se rompe (y, en `cocina`, vidrios cayendo). |
| `descalzos` | Pasos descalzos rápidos. |
| `latido` | Un solo latido grave (con pulso de brillo). |
| `chirrido` | Chirrido metálico que crece durante el segmento y se corta en seco al final. |
| `sirena` / `sirena:lejos` | Sirenas de golpe + radio de policía / sirenas que se alejan. |
| `piano` | Piano triste (melodía original en Re menor). |
| `patrulla` | Luces rojo/azul que se turnan sobre el cuadro (1.25 veces/s, sin estrobo). |
| `linterna` / `linterna:suave` | Destello de linterna que barre desde la mano que la sostiene (ciega al entrar). |
| `apagar` | La escena se apaga de golpe al 70 % del segmento (pantalla del celular). |

### Cámara (flag `cam:`)
Cada segmento elige su movimiento: `cam:push` (acercamiento lento, por defecto), `cam:punch` (empujón rápido al arrancar: golpes y ganchos), `cam:pan` / `cam:pan:izq` (paneo lateral), `cam:tilt` (plano holandés, tensión), `cam:pull` (se aleja: revela), `cam:foco` (se acerca al punto de interés de la escena, `S.FOCO`) y `cam:still` (casi quieta: silencios).
Además, de forma automática:
- Los segmentos de más de 3.4 s cambian a un segundo encuadre más cerrado a la mitad (corte), salvo `still`/`foco`.
- `stinger`/`boom` añaden empujón + sacudida corta y un flash de 3 cuadros (blanco en `stinger`, negro en `boom`) con glitch.
- `shake` es cámara en mano (temblor + balanceo de pasos).
- Solo hay fundido desde negro al cambiar de escena si el segmento tiene `silence` o `mudo`; si no, corte seco.

### Texto cinético
El subtítulo aparece palabra por palabra al ritmo de la voz (se reparte la duración del clip según las letras). Las palabras rojas entran con golpe (1.3→1 y un leve temblor de 0.35 s); el resto solo sube un poco al aparecer, sin temblor, para que siempre se lea. En `title`/`end` las palabras salen en ≤1 s para que el gancho se lea en 2 s.

## Reglas de calidad (las que aplican los supervisores)
- **Gancho:** se lee en los primeros 2 segundos.
- **Duración:** 45–90 s por parte. Cada parte termina con una pregunta o un suspenso.
- **Zonas seguras de TikTok:** el texto debe quedar entre y=250 y y=1550 y a la izquierda de x=950.
- **Audio:** volumen de −14 LUFS ±3, pico real por debajo de −1 dBFS y sin silencios de más de 2.5 s.
- **Voz:** de 9 a 15 letras por segundo, sin saturación. Los números y las horas van escritos como se dicen.
- **Peso:** menos de 250 MB por video (normalmente quedan entre 30 y 50 MB).
