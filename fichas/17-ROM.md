# 17 · Conjunto de bancos de programa

**Módulo ROM.** Dependencias: 01, 03.

K es log2 del total de palabras instaladas. Un banco de 1 KiB usa K=8; 16 KiB usan K=12. AW es una dirección de palabra. Se comparte el conector para código y constantes.

| Puerto | Sentido | Bits |
|---|---|---|
| AW | Entrada | K |
| Q | Salida | 32 |

W denota ancho parametrizable; K es el número de bits de dirección local.

## Diseño de la pieza

Conectá AW[7:0] a los bancos. Los bits superiores seleccionan un banco por multiplexor o habilitaciones con aislamiento. Documentá la orientación física que permite reemplazar el cartucho de programa.

## Conexión y compactación

Medí primero dos bancos con imágenes distintas. Replicá solo la capacidad que quepa en el presupuesto real. La selección de direcciones inexistentes se detecta en MAP antes de truncar a AW.

## Prueba de aceptación

Probá el cruce de byte 0x3FC→0x400 con palabras diferentes, y acceso de datos dentro de la ROM. Con un único banco, 0x400 debe fallar en FETCH.

## Pedido para Codex

> Construí el conjunto ROM usando el banco ya optimizado. Mostrá el cableado concreto de dos bancos y el procedimiento para cambiar el binario.
