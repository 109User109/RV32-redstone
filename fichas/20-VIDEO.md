# 20 · Control de pantalla y framebuffer de 64 × 32

**Módulo VIDEO.** Dependencias: 03, 19.

Cuatro columnas por cuatro filas de TILE forman 64×32. Interfaz de 64 palabras de 32 bits (256 bytes). En una transacción se accede a dos paneles horizontales de 16 bits.

| Puerto | Sentido | Bits |
|---|---|---|
| AW | Entrada | 6 |
| WD | Entrada | 32 |
| BE | Entrada | 4 |
| WE | Entrada | 1 |
| CLK | Entrada | 1 |
| Q | Salida | 32 |

## Diseño de la pieza

Descomponé AW en y=AW[5:1] y mitad=AW[0]. La fila de paneles es y>>3 y ROW=y&7. Las columnas son 2*mitad y 2*mitad+1. WD y BE se dividen en dos mitades. Q concatena derecha e izquierda.

## Conexión y compactación

Reservá el frente visible y la profundidad del controlador desde el primer presupuesto del plot. Integrá primero dos paneles, después una fila y por último la pantalla entera.

## Prueba de aceptación

Píxeles (0,0), (15,0), (16,0), (31,0), (32,0), (63,31). El último es bit 31 de la palabra en 0x200FC. Probá punteado, tablero, borrado y lectura tras un SB.

## Pedido para Codex

> Diseñá el controlador de vídeo que combina los paneles aprobados y da una pantalla de 64×32 accesible por la CPU.
