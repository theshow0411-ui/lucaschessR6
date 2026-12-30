# Mi fork de Lucas Chess: notas para continuar en otro chat

## Mensaje para pegar en el chat nuevo

> Actúa como ingeniero de software Python (Qt/PySide6) y ajedrez. No sé programar:
> guíame paso a paso, con comandos exactos. Estoy modificando mi fork de Lucas Chess.
> Lee primero este archivo y clona mi repositorio antes de proponer nada.
> Mi repositorio: https://github.com/theshow0411-ui/lucaschessR6

## Mi equipo

- Windows 10, proyecto en `C:\dev\lucaschessR6` (no en OneDrive).
- Se ejecuta con `.\.venv\Scripts\python.exe bin\LucasR.py` (Python 3.12, creado con uv).
- `upstream` apunta a lukasmonk/lucaschessR6, solo lectura.

## Cómo trabajamos

- Los cambios llegan como scripts `.py` que copio de Descargas, ejecuto y luego borro.
- Mi código va en `bin/Code/Personal/`; en archivos originales solo enganches pequeños.
- No usar `git restore` desde los scripts (Windows bloqueaba el borrado de archivos).
- Probar en la app antes de entregarme algo y decirme qué falta probar en Windows.

## Hecho

- Aleatorio en Posiciones de entrenamiento y en Busca el mejor movimiento.
- Explorador de Lichess: pestaña en Líneas de apertura e Importar. Token en `UserData` (no se sube).
- Modos Claro, Oscuro y Clásico. Iconos en `MisIconos/` y `MisIconos/oscuro/`.
- Ventana única para ventanas grandes; barra de título oscura.
- Símbolos propios de valoración y resultado en el tablero (`MisIconos/simbolos/`), con animación.
- Lista de jugadas: libro, omisión con ✕, filas más holgadas. Cabecera con apertura y código ECO.

## Pendiente

- Aleatorio en Repetición y Leitner.
- Cambio 3, estrategia: elegir entre planes (mis PGN) y contrastar con el motor.
- Resto del cambio 4: flecha en L para el caballo y dibujos guardados solo en su posición exacta.
- Seguir con la renovación visual, ventana por ventana.
