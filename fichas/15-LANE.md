# 15 · Adaptador de bytes de carga y escritura

**Módulo LANE.** Dependencias: 03.

OFF=ADDR[1:0]. Para SB se replica SD[7:0] cuatro veces; para SH se replica SD[15:0] dos veces. SW usa SD completo. Las cargas LB/LH extienden signo; LBU/LHU rellenan ceros.

| Puerto | Sentido | Bits |
|---|---|---|
| OFF | Entrada | 2 |
| F3 | Entrada | 3 |
| SD | Entrada | 32 |
| RWORD | Entrada | 32 |
| WD | Salida | 32 |
| BE | Salida | 4 |
| LD | Salida | 32 |

## Diseño de la pieza

Agrupá por bytes y compartí el selector de mitad. Elegí el carril con OFF. Los accesos desalineados se bloquean en el controlador.

## Conexión y compactación

Acoplá WD y BE a RAM64 y compará el valor leído antes y después de escribir con máscaras. El camino RWORD→LD debe entrar en el tiempo de COMMIT.

## Prueba de aceptación

Probá LB/LBU desde los cuatro offsets y LH/LHU en 0 y 2. Con RWORD=0x80FEFE81 y OFF=3, LB=0xFFFFFF80 y LBU=0x80.

## Pedido para Codex

> Diseñá el adaptador little-endian y probá todos los carriles contra un banco real.
