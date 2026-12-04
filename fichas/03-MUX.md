# 03 · Selector de buses

**Módulo MUX.** Dependencias: Independiente.

Y=A si S=0; Y=B si S=1. Versión principal W=32 y versión W=16 para vídeo. Permite árboles de 4, 8 o más entradas con un solo conductor por salida.

| Puerto | Sentido | Bits |
|---|---|---|
| A | Entrada | W |
| B | Entrada | W |
| S | Entrada | 1 |
| Y | Salida | W |

W denota ancho parametrizable; K es el número de bits de dirección local.

## Diseño de la pieza

Compará una fila por bit con una organización por grupos que comparta la selección. Medí el camino hasta el bit más alejado, incluyendo restauración de señal.

## Conexión y compactación

Armá un árbol de cuatro palabras con tres instancias, o una macro equivalente, y dos selectores. Verificá el orden 00, 01, 10, 11 en los puertos externos.

## Prueba de aceptación

Usá 0x00000000, 0xFFFFFFFF, 0xAAAAAAAA y 0x55555555. Cambiá las entradas no seleccionadas manteniendo fija S y verificá que la salida estable se conserve.

## Pedido para Codex

> Diseñá un selector de palabras de 32 bits; compará su uso aislado y en un árbol 4 a 1 con buses conectados.
