# 06 · Sumador y restador de 32 bits

**Módulo ADD.** Dependencias: Independiente.

Y=(A+B) módulo 2^32 cuando SUB=0; con SUB=1, Y=(A-B) módulo 2^32. El acarreo entre grupos es interno.

| Puerto | Sentido | Bits |
|---|---|---|
| A | Entrada | 32 |
| B | Entrada | 32 |
| SUB | Entrada | 1 |
| Y | Salida | 32 |

## Diseño de la pieza

Prototipá un grupo aritmético y compará propagación simple con acarreo agrupado. Medí el resultado cuando el acarreo atraviesa toda la palabra.

## Conexión y compactación

Uní todos los grupos y registrá el costo de inversión de B y del control de resta. Para la placa se necesitan también PC+4 y PC+inmediato; una instancia especializada con constante puede ser más chica.

## Prueba de aceptación

Verificá 0xFFFFFFFF+1=0, 0-1=0xFFFFFFFF, 0x7FFFFFFF+1=0x80000000 y operandos pseudoaleatorios en ambos modos.

## Pedido para Codex

> Diseñá un sumador/restador completo de 32 bits. Compará área y retardo de acarreo antes de elegir la organización.
