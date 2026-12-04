# 21 · Controles de juego de ocho entradas

**Módulo PAD.** Dependencias: Independiente.

Devuelve ocho niveles en bits 0…7. Asignación estable: izquierda, derecha, arriba, abajo, A, B, Start, Select. Mapear la entrada a la dirección de teclas es tarea de MAP.

| Puerto | Sentido | Bits |
|---|---|---|
| BOTONES | Entrada | 8 |
| KEYS | Salida | 8 |

## Diseño de la pieza

Definí una posición accesible para el jugador. Elegí palancas o controles compatibles según duración necesaria y probá combinaciones simultáneas. Documentá cuánto debe durar un pulso para leerlo con polling.

## Conexión y compactación

Llevá un único bus de 8 bits a MAP. Diseñá banco de prueba con ocho entradas seleccionables. En uso manual el software puede detectar un flanco comparando dos lecturas.

## Prueba de aceptación

Probá 0x00, 0xFF, bit caminante y combinaciones. Izquierda+A debe dar 0x11; Start+Select, 0xC0. El cursor de demo avanza al activar bit 0 para facilitar la prueba.

## Pedido para Codex

> Diseñá el mando de ocho entradas y su conector, pensando en el acceso desde la posición de juego frente a la pantalla.
