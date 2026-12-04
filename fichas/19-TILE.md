# 19 · Módulo de pantalla de 16 × 8 píxeles

**Módulo TILE.** Dependencias: 02 o 04 como alternativa de almacenamiento.

Contiene 128 bits visibles y sus 128 lámparas. Q lee la fila seleccionada; el bit 0 corresponde al píxel izquierdo. Cada banco de ocho filas guarda su propio estado cerca de la pantalla.

| Puerto | Sentido | Bits |
|---|---|---|
| ROW | Entrada | 3 |
| WD | Entrada | 16 |
| BE | Entrada | 2 |
| WE | Entrada | 1 |
| CLK | Entrada | 1 |
| Q | Salida | 16 |

## Diseño de la pieza

Compará dos formas de llevar los datos al frente visible. Podés incorporar almacenamiento junto a las lámparas o usar otro circuito de lectura/refresco dentro del módulo. Conservá la imagen entre escrituras y la lectura por CPU.

## Conexión y compactación

Pegá dos paneles vecinos con su conexión real. Revisá separación, distancia de observación, contaminación entre píxeles y retardo visual al apagar. Medí el rectángulo visible y la profundidad trasera.

## Prueba de aceptación

Encendé las cuatro esquinas, alterná 0x5555/0xAAAA y modificá un solo byte. Un píxel debe poder cambiar sin alterar los vecinos. Verificá lectura del contenido mostrado.

## Pedido para Codex

> Diseñá un panel repetible de 16×8 con memoria local, entrada de 16 bits y dos máscaras. Medí dos paneles pegados y visibles.
