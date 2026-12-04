# 10 · Generador de inmediatos

**Módulo IMM.** Dependencias: 09.

Entrega el inmediato extendido de los formatos I/S/B/U/J. Las ramas y JAL ya incluyen el cero implícito en el bit menos significativo.

| Puerto | Sentido | Bits |
|---|---|---|
| IR | Entrada | 32 |
| OP | Entrada | 4 |
| I | Salida | 32 |

## Diseño de la pieza

Agrupá cables comunes entre formatos. Llevá el bit de signo a los bits altos con restauración cuando haga falta. Las combinaciones exactas están en la tabla de ISA.

## Conexión y compactación

Conectá DEC→IMM en un banco de prueba; verificá formatos con bits altos y bajos diferentes. Para clases que no usan inmediato se permite entregar cero.

## Prueba de aceptación

Probá ADDI -1→0xFFFFFFFF, SW con offset -4, BEQ con offset -4, JAL con offset +8 y LUI 0xABCDE→0xABCDE000.

## Pedido para Codex

> Diseñá la expansión de inmediatos a 32 bits y probá offsets positivos y negativos.
