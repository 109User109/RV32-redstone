# 08 · Desplazador de palabra completa

**Módulo SHIFT.** Dependencias: 03.

Desplaza de 0 a 31 posiciones. RIGHT=0 desplaza a izquierda con ceros. RIGHT=1 desplaza a derecha y ARITH elige relleno de signo.

| Puerto | Sentido | Bits |
|---|---|---|
| A | Entrada | 32 |
| N | Entrada | 5 |
| RIGHT | Entrada | 1 |
| ARITH | Entrada | 1 |
| Y | Salida | 32 |

## Diseño de la pieza

Compará ubicaciones para las etapas 1, 2, 4, 8 y 16. Plegá el bus en altura si reduce cruces. Debe devolver el resultado dentro de una fase EXEC.

## Conexión y compactación

Medí rutas 0 y 31, ambos sentidos y el costo de repartir el bit de signo. Podés usar cualquier red combinacional equivalente.

## Prueba de aceptación

Con A=0x80000001 y N=31, izquierda→0x80000000, derecha lógica→1, derecha aritmética→0xFFFFFFFF. Para N=0 la salida siempre coincide con A. Barré las 32 distancias.

## Pedido para Codex

> Diseñá un desplazador de 32 bits de un microciclo de ejecución y probá los tres modos.
