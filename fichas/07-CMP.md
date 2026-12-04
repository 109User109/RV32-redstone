# 07 · Comparador entero

**Módulo CMP.** Dependencias: Independiente.

EQ compara igualdad, LT interpreta ambos valores con signo en complemento a dos y LTU los interpreta sin signo.

| Puerto | Sentido | Bits |
|---|---|---|
| A | Entrada | 32 |
| B | Entrada | 32 |
| EQ | Salida | 1 |
| LT | Salida | 1 |
| LTU | Salida | 1 |

## Diseño de la pieza

Probá una comparación por grupos, con prioridad del grupo de mayor peso. Aprovechá términos compartidos entre LT y LTU.

## Conexión y compactación

Acoplá los buses a una fuente de registros y las tres salidas a la unidad de ejecución. Medí el recorrido cuando la primera diferencia está en el bit menos significativo.

## Prueba de aceptación

0xFFFFFFFF frente a 1 debe dar EQ=0, LT=1, LTU=0. A=B da 1,0,0. Probá 0x80000000 frente a 0x7FFFFFFF y luego los operandos invertidos.

## Pedido para Codex

> Diseñá el comparador de 32 bits y reutilizá lógica entre comparación signed y unsigned.
