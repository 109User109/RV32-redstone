# 12 · Estado del camino de datos

**Módulo STATE.** Dependencias: 02.

En FETCH_EN captura IR_IN en IR. En EXEC_EN captura Y→TMP, NPC→NEXT y B→SD. En RETIRE, PC toma NEXT. RESET tiene prioridad y pone PC a cero.

| Puerto | Sentido | Bits |
|---|---|---|
| CLK | Entrada | 1 |
| RESET | Entrada | 1 |
| IR_IN | Entrada | 32 |
| Y | Entrada | 32 |
| NPC | Entrada | 32 |
| B | Entrada | 32 |
| FETCH_EN | Entrada | 1 |
| EXEC_EN | Entrada | 1 |
| RETIRE | Entrada | 1 |
| PC | Salida | 32 |
| IR | Salida | 32 |
| TMP | Salida | 32 |
| NEXT | Salida | 32 |
| SD | Salida | 32 |

## Diseño de la pieza

Distribuí los registros cerca de sus consumidores; el plano admite que STATE ocupe varias posiciones. Usá enables locales y una distribución de reloj medible.

## Conexión y compactación

Probá cada habilitación por separado. NEXT, TMP y SD mantienen sus valores durante COMMIT, incluso si las salidas combinacionales de EX cambian.

## Prueba de aceptación

Capturá dos patrones consecutivos y verificá el flanco exacto de cada cambio. Con RESET simultáneo a RETIRE, PC=0. Mantené RESET un ciclo al arrancar.

## Pedido para Codex

> Diseñá y verificá los registros de estado; podés distribuirlos en la placa conservando estos puertos.
