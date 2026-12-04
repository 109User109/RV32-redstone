# 18 · Conjunto de bancos de datos

**Módulo RAM.** Dependencias: 03, 04.

Un banco de 256 B usa K=6; el objetivo de 8 KiB usa K=11. AW[5:0] llega a cada banco. Los bits superiores seleccionan lectura y habilitan escritura en uno solo.

| Puerto | Sentido | Bits |
|---|---|---|
| AW | Entrada | K |
| WD | Entrada | 32 |
| BE | Entrada | 4 |
| WE | Entrada | 1 |
| CLK | Entrada | 1 |
| Q | Salida | 32 |

W denota ancho parametrizable; K es el número de bits de dirección local.

## Diseño de la pieza

Compartí WD y BE y dividí por grupos la carga de selección y reloj. Medí dos copias contiguas, luego el cruce entre pisos.

## Conexión y compactación

Escalá usando límites de plot y tiempos del banco medido. Al modificar capacidad actualizá MAP, RAM del linker y pila. Mantené los mismos buses de datos y periféricos.

## Prueba de aceptación

Escribí patrones distintos en palabras 63 y 64, y una máscara parcial en el segundo banco. Releé ambos y comprobá que el primero conserve todos sus bytes.

## Pedido para Codex

> Diseñá el encadenamiento y la selección de bancos RAM. Calculá cuántos entran con el bus y con el reloj incluidos.
