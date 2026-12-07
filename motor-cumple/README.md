# Motor de videos de cumpleaños estilo videojuego 64

Un solo motor (`motor.py`) y **un archivo JSON por cliente**. Todo se dibuja por código:
pixel art, música chiptune y efectos. No hay plantillas de video ni fotos de stock.

```bash
python3 motor.py clientes/vale.json                  # -> videos/feliz-cumple-vale.mp4 (~30 s de render)
python3 motor.py clientes/vale.json --preview 10 40  # capturas para revisar antes
```

Requiere python3, numpy, pillow y ffmpeg.

## Estructura del video (≈ 1:30 – 2:00 min)

| # | Escena | Qué se personaliza |
|---|--------|--------------------|
| 1 | Arranque de consola "VALE 64" | `consola`, `sistema`, `carga` |
| 2 | Título "SÚPER VALE" con la edad en 3D | `nombre`, `edad`, `mision` |
| 3 | Elige a tu equipo | `equipo`: hasta 4 (personas, perros, gatos) con apariencia, clase, 4 stats y ataque especial |
| 4 | Nivel 1-1 | `nivel.tema` (hospital, planta, oficina, cocina, escuela, ciudad), `enemigos` y `items` |
| 5 | Nivel bonus: fiesta sorpresa | `sorpresa.mision`, `grito`, `banner` |
| 6 | Mensaje desde el cielo (opcional) | `angel`: un ser querido o una mascota que ya no está, con su mensaje |
| 7 | Nivel desbloqueado | pastel en paracaídas con velas de la edad y fuegos artificiales |
| 8 | Créditos | `creditos`, `chiste`, `dedicatoria`; cierra con "¿GAME OVER? ¡NO!" |

## Apariencia de personajes

- `tipo`: `persona`, `perro` o `gato`.
- Personas:
  - `piel`: de 0 (clara) a 4 (oscura).
  - `pelo`: `corto`, `largo`, `recogido`, `rizado`, `canoso` o `sin`.
  - `color_pelo` y `ropa`: color en hex.
  - `accesorio`: `cofia`, `casco`, `gorro_chef`, `lentes`, `lentes_sol`, `gorra`, `corona`, `birrete`, `moño` o `ninguno`.
- Mascotas: `color` en hex.

## Flujo de negocio

1. El cliente llena un cuestionario corto con: nombre, edad, trabajo o mundo, familia y mascotas con sus manías, la sorpresa y, si quiere, un ser querido que ya no está.
2. La IA convierte esas respuestas en el JSON, con los stats chistosos, enemigos, power-ups y el mensaje.
3. Se corre `motor.py`. El render tarda menos de un minuto y no cuesta nada por video, solo el servidor.
