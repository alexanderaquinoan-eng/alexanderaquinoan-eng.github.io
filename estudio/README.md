# Estudio de videos de terror para TikTok

Convierte una historia en una serie de videos verticales (1080x1920) con escenas ilustradas, texto animado, sonido y voz (opcional).

## Equipo de agentes (`.claude/agents/`)
| Agente | Qué hace |
|---|---|
| `guionista-terror` | Crea historias originales de terror y paranormales (ideas, historias completas con plan de video, reescrituras). Comando: `/nueva-historia`. |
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
| `clock` / `clock:2:40` | Reloj rojo con "3:07" (o la hora que pongas después de `:`). Los dos puntos parpadean a 1 Hz; con `minuto` muestra el minuto anterior los primeros 0.3 s (2:39 → 2:40). |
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
| `rendija_ojos` | Ojos de la mujer por la rendija del clóset (iris chico: pánico). | La mirada salta, parpadea cada 3 s, la luz de la rendija tiembla ±8 %. |
| `cocina` | Ventana rota con luna, vidrios en la barra, pestillo. | Con `vidrio`: caen vidrios y una mano enguantada entra por el hueco hacia el pestillo; destellos. |
| `pasillo_huida` | La mujer (suéter con cintura) cargando a Valeria, que tiene la boca tapada; contraluz. | Piernas con ciclo de paso; la sombra del intruso entra desde abajo a la izquierda. |
| `closet_abrazo` | Dentro del clóset: la mamá le tapa la boca a Valeria (ojos en y≈790). | Valeria parpadea cada 2.2 s; sombra de pies pasa por la línea de luz. |
| `celular_cara` | Perfil iluminado por el celular con "911" marcado. | El pulgar tiembla; con `apagar`, media luz a la mitad y se apaga al 72 %. |
| `rendija_escalera` | Por la rendija: escalera y la sombra proyectada (estirada) del hombre. | Sube un escalón por paso (`pasos`); `sombra:N` = escalón inicial; `sombra_avanza` = crece hasta tapar la rendija. |
| `nina_cerca` | Primer plano de Valeria llorando, la manga gris de la mamá apretándola. | Lágrimas, labio que tiembla; con `mirar_frente` mira al frente al hablar. |
| `perilla` | Macro de la perilla del clóset y la línea de luz de la puerta. | La perilla gira y la línea de luz se abre. |
| `policia` | Policía en contraluz con la linterna a la altura del pecho. | Con `abrir`, las puertas del clóset se abren a los lados (primer 30 %). |
| `padre_cartel` | El padre (barba de días, ojeras) con el cartel "DESAPARECIDA · VALERIA · 6 AÑOS". | (usa `patrulla` + `linterna:suave`; `cam:foco` va al título del cartel) |
| `esposada` | La mujer de rodillas esposada; Valeria en brazos del padre, abrazada a su cuello. | Esposas con brillo rojo/azul; con `mirar`, Valeria pasa la mirada del padre a la mamá. |
| `recuerdo_parque` | Recuerdo: Valeria de espaldas con vestido amarillo y helado, columpio al fondo. | Una mano con manga gris llega a su hombro; gota de helado en bucle. Úsala con `recuerdo`. |
| `nina_calma` | Valeria serena sobre el hombro del padre, mirando a cámara. | Un solo parpadeo lento al final de la frase. |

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
| `apagar` | La escena baja a media luz a la mitad y se apaga de golpe al 72 % (pantalla del celular). |
| `pausas_largas` | No acorta las pausas internas de la voz (aunque haya `voz.pausa_max`). |
| `golpe_final` | Stinger justo al terminar la voz del segmento, destello de 2 cuadros y corte seco a negro. |
| `recuerdo` | Look de película vieja: desvaído, tibio, grano fuerte y parpadeo. |
| `minuto`, `abrir`, `sombra_avanza`, `mirar`, `mirar_frente` | Animaciones propias de escenas (ver la tabla de escenas). |

### Cámara (flag `cam:`)
Cada segmento elige su movimiento: `cam:push` (acercamiento lento +10 %, por defecto), `cam:punch` (empujón rápido al arrancar: golpes y ganchos), `cam:slam` (arranca en zoom 1.15 y cae a 1.0 en 0.3 s: primer cuadro del gancho), `cam:pan` / `cam:pan:izq` (paneo lateral), `cam:tilt` (plano holandés, tensión, +10 % de zoom), `cam:pull` (se aleja: revela), `cam:foco` (se acerca al punto de interés de la escena, `S.FOCO`) y `cam:still` (casi quieta: silencios).
Además, de forma automática:
- Los segmentos de más de 3.4 s cambian a un segundo encuadre más cerrado a la mitad (corte), salvo `still`/`foco`.
- `stinger`/`boom` añaden empujón + sacudida corta y un flash de 3 cuadros (blanco en `stinger`, negro en `boom`) con glitch.
- `shake` es cámara en mano (temblor + balanceo de pasos).
- Solo hay fundido desde negro al cambiar de escena si el segmento tiene `silence` o `mudo`; si no, corte seco.

### Texto cinético
El subtítulo aparece palabra por palabra al ritmo de la voz (se reparte la duración del clip según las letras). La frase completa se acomoda antes de animar: cada palabra aparece en su posición final y cada línea está centrada según la frase completa, así que nada se corre de lado. Las palabras rojas entran con golpe: destello blanco y crecen desde su propio centro sin invadir a la vecina (máx. 1.3), con un temblor de ±2 px. El resto solo sube un poco al aparecer. Los susurros llevan contorno más grueso y una banda oscura semitransparente detrás. Los rótulos bajan solos el tamaño de letra para no pasar de x≈900 (máx. 2 líneas) y crecen como bloque desde su centro. En `title`/`end` las palabras salen en ≤1 s para que el gancho se lea en 2 s.

## Reglas de calidad (las que aplican los supervisores)
- **Gancho:** se lee en los primeros 2 segundos.
- **Duración:** 45–90 s por parte. Cada parte termina con una pregunta o un suspenso.
- **Zonas seguras de TikTok:** el texto debe quedar entre y=250 y y=1550 y a la izquierda de x=950.
- **Audio:** volumen de −14 LUFS ±3, pico real por debajo de −1 dBFS y sin silencios de más de 2.5 s.
- **Voz:** de 9 a 15 letras por segundo, sin saturación. Los números y las horas van escritos como se dicen.
- **Peso:** menos de 250 MB por video (normalmente quedan entre 30 y 50 MB).

## Módulo propio por historia (para trabajar varias historias en paralelo)
Si una historia necesita escenas o sonidos nuevos, no toques `escenas.py` ni `render.py`. En su lugar:
1. Crea `estudio/escenas_<slug>.py` (puede importar `escenas as S` y usar sus utilidades: `S.dark()`, `capa`, `rellenar`, `borde`, `mapa_luz`, `iluminar`, `rizos`, `mono`, `estrella`, `S.W2`, `S.H2`, `S.F`).
2. Ese módulo define:
   - `ESCENAS = {"nombre": funcion}`. Cada `funcion(arg="")` devuelve la imagen 1188x2112 o `(imagen, extra)`. `arg` es lo que va después de `:` en `nombre:arg`.
   - `animar(nombre, base, extra, info)` (opcional): devuelve la imagen del cuadro. `info` tiene `ts`, `p`, `tt`, `flags`, `pasos`, `sombra` y `habla`.
   - `SONIDOS = {"nombre": funcion}` (opcional). Cada `funcion(SR, rng, dur)` devuelve un array numpy mono. Se usa con el flag `sfx:nombre` o `sfx:nombre@1.2` (segundos desde el inicio del segmento).
   - `FOCO = {...}` y `LINTERNA = {...}` (opcionales): se suman a los de `escenas.py`.
3. En el JSON de la historia añade `"escenas_modulo": "escenas_<slug>"`.

## Atmósfera y profundidad (`atmos.py`)
Flags gratuitos que dan vida a cualquier escena (detalles en `atmos.py`):
| Flag | Efecto |
|---|---|
| `niebla` / `niebla:0.7` | Niebla que se desliza. El número es la densidad. |
| `polvo` | Motas de polvo flotando. |
| `lluvia` / `lluvia:fuerte` | Lluvia. |
| `ceniza` | Partículas que caen. |
| `brasas` | Chispas que suben. |
| `rayos:x,y` | Rayos de luz volumétricos desde un punto del lienzo. |
| `dof` | Desenfoque del fondo cuando hay capas. |
| `aberracion` | Aberración de lente. |
| `luz_parpadea` | Foco que falla. |

**Paralaje 2.5D:** la función de escena devuelve `(imagen, {"capas": [(RGBA_1188x2112, profundidad 0–1), ...]})`. Las capas cercanas (marcos de puerta, ramas, siluetas en primer plano, barrotes) se mueven más que el fondo y dan profundidad real. Úsalo en casi todas las escenas.

## Motor 3D (prueba, estilo muñecos de juguete)
Blender como módulo de Python (`pip install bpy` en un venv con Python 3.13; render Cycles por CPU).
- `motor3d/kit.py`: materiales, primitivas y la clase `Toy` (muñeco con cabeza, ojos con párpados, boca que habla, brazos y cuello animables).
- `motor3d/silba_lejos.py`: escenario y planos de cámara de "Silba lejos". Usa los tiempos del `.reporte.json` y el `.wav` de una vista previa de `render.py`.
  `python silba_lejos.py --reporte ../salida/silba-lejos/prev1.reporte.json --wav ../salida/silba-lejos/prev1.wav --salida ../salida/silba-lejos-3d/cuadros --fps 24 --res 432 --muestras 6`
  (`--solo 1,9,21` renderiza un cuadro por segmento para revisar encuadres).
- `motor3d/montar.py`: escala a 1080x1920, brillo, niebla y polvo (`atmos.py`), subtítulos karaoke arriba y audio normalizado.
  `python3 motor3d/montar.py historias/silba-lejos.json salida/silba-lejos/prev1 salida/silba-lejos-3d/cuadros 24 ../videos_terror/silba-lejos-3d.mp4`
