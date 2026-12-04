# 14 · Secuenciador y control de fallos

**Módulo CTRL.** Dependencias: 02, 09, 12, 13.

FETCH=0, EXEC=1, COMMIT=2, HALT=3. La tabla del manual indica quién captura en cada fase y cuándo detenerse. STORE y RF_WE se califican con COMMIT válido.

| Puerto | Sentido | Bits |
|---|---|---|
| CLK | Entrada | 1 |
| RESET | Entrada | 1 |
| OP | Entrada | 4 |
| BAD | Entrada | 1 |
| SYS | Entrada | 2 |
| NPC | Entrada | 32 |
| FETCH_OK | Entrada | 1 |
| ALIGN_ERR | Entrada | 1 |
| MAP_ERR | Entrada | 1 |
| PH | Salida | 2 |
| FETCH_EN | Salida | 1 |
| EXEC_EN | Salida | 1 |
| RETIRE | Salida | 1 |
| RF_WE | Salida | 1 |
| STORE | Salida | 1 |
| CAUSE | Salida | 4 |
| HALT | Salida | 1 |

## Diseño de la pieza

Diseñá la máquina de estados compartiendo términos de decodificación. Guardá CAUSE hasta RESET. Evitá cualquier pulso de escritura al entrar en HALT.

## Conexión y compactación

Acoplá STATE con controles de acceso simulados. En una falta, PC debe conservar la dirección de la instrucción causante. FENCE avanza en el orden normal.

## Prueba de aceptación

Probá RESET durante STORE, salto tomado con destino desalineado, acceso fuera de rango, instrucción ilegal, ECALL y EBREAK. Contá una retirada por instrucción completada.

## Pedido para Codex

> Diseñá el controlador de tres fases y la parada de diagnóstico. Verificá que un error no deje escrituras parciales.
