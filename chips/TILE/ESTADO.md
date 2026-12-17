# 19 · TILE con píxeles contiguos de 2 × 2

**Revisión 2 para Java 1.20.4 y MCHPRS 0.5.2.** Cada bit controla cuatro lámparas que se tocan. La [pareja](pareja.schem) presenta 32 × 8 píxeles en un rectángulo de 64 × 16 lámparas, incluidos los píxeles de la unión.

![Las 1.024 lámparas de la pareja al reabrir la parcela 21](visor.svg)

## Probar el modelo pequeño

El [prototipo de 3 × 3 píxeles](matriz.schem) ocupa 6 × 7 × 11, con nueve palancas individuales. Se comprobaron los 512 dibujos posibles y se leyeron las 36 lámparas en cada caso. Al cambiar del blanco al negro y de vuelta, todas cambiaron en el mismo tick, con seis ticks para encender y ocho para apagar.

La celda usa el principio del [panel de lámparas de 2 × 2](https://redstone.9minecraft.net/circuits/displays/scalable-pixel-control-lamp-screen/) y el comportamiento de las [antorchas de redstone](https://minecraft.wiki/w/Redstone_torch). En [nuestro circuito](frente.py) una antorcha detrás de cada lámpara inferior alimenta también el bloque situado encima. Así se encienden las dos lámparas superiores. Los repetidores aíslan la entrada de cada celda. Los dos tramos de polvo de píxeles adyacentes se alternan entre Z=4 y Z=5 y se compensa el retardo.

## Probar la unión en el mundo

Entrá a `127.0.0.1:25565`, usá **`/tp 10821 33 8`** y mirá al sur. Las palancas de X=10823 y X=10819 controlan los píxeles 15 y 16. Esperá un segundo y pulsá Guardar en X=10821. Las dos palancas bajas y otro pulso restauran la línea original. Los tres controles están en Y=33, Z=11.

El [laboratorio](laboratorio.schem) de la [parcela 21](../ROM256/servidor/world/plots/p21,0) empieza en (10756,8,4). La pareja se coloca en (2,12,54). El esquema suelto arranca vacío. La parcela incluye la imagen escrita por el bus.

## Elección del cableado

Se conserva la memoria de paso cuatro. El nuevo frente concentra las salidas en dos etapas. Primero se acercan las columnas y luego las filas. Las columnas alternas aprovechan dos niveles de la misma hilera para cruzarse. Esto evita sacar pistas por encima de la memoria.

| Capas | TILE X × Y × Z | Huella | Bloques | Pareja X × Y × Z | Huella | Bloques | CLK → luz TILE ↑ / ↓ | CLK → luz pareja ↑ / ↓ |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 1 | 65 × 32 × 99 | 6.435 | 33.319 | 129 × 32 × 132 | 17.028 | 82.218 | 53 / 55 | 67 / 69 |
| **2** | **65 × 32 × 91** | **5.915** | **31.271** | **129 × 32 × 116** | **14.964** | **74.026** | **52 / 54** | **66 / 68** |

En ambas variantes, CLK → Q tardó hasta 45 / 45 ticks de redstone en TILE y 60 / 60 en la pareja. ROW → Q tardó 47 / 46 y 61 / 60. Elegí dos niveles porque ahorran 16 bloques de fondo y 8.192 bloques ocupados por pareja. El [ensayo](ensayo.schem) agrega 78 bloques y la [integración](integracion.schem) de la pareja agrega 146.

## Integración

Las coordenadas son locales con origen en la esquina mínima (0,0,0). El jugador mira al sur. Cada punto de `frente` en [pines.json](pines.json) designa la lámpara de menor X e Y. Las otras tres suman (1,0,0), (0,1,0) y (1,1,0). El paso es dos hacia −X por columna y dos hacia −Y por fila. La fila 0 queda arriba. En TILE la primera sonda está en (46,23,0) y en la pareja en (94,23,0).

- En [TILE](TILE.schem) la cara de pines pasó de Z=48 a 90 y en la pareja de 65 a 115. WD, ROW, WE, BE y CLK entran hacia −Z. Q sale hacia +Z. El orden y las coordenadas X e Y se conservan. El paso de TILE es 64 × 32 × 92 pegando solo los bloques ocupados.
- Para una pantalla mayor se repite el [banco sin frente](banco.schem) de 32 × 8 bits, con paso 128 × 32 en X e Y y 67 en Z con aire. La caja mide 129 × 32 × 66 y ocupa 37.258 bloques. La última columna se intercala con la primera del vecino. [VIDEO](../VIDEO/ESTADO.md) agrupa ocho bancos antes de colocar un solo frente continuo. Pegar varias parejas terminadas dejaría márgenes entre sus pantallas.

## Verificación

Por variante y motor se comprobaron 539 estados de TILE y 931 de la pareja, incluidos un uno móvil por los 256 píxeles, extremos, tablero, máscaras de byte, bloqueo, lectura y retención. En las comparaciones de imagen se leen las cuatro lámparas de cada píxel. Las trazas de retardo siguen una lámpara por grupo. Se ensayó además una pila de dos parejas con mandos independientes, 32 flancos por pareja y 24 ticks estables a cada lado. [Tiempos normales](tiempos_normal.json) · [Redpiler](tiempos_redpiler.json) · [Pila normal](pila_normal.json) · [Pila Redpiler](pila_redpiler.json)

Desde la raíz se puede repetir la construcción y la prueba en una copia temporal de la parcela.

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/TILE
tmp=$(mktemp -d)
for modo in normal redpiler; do
  python3 "$dir/matriz.py" "$motor" "$modo"
done
python3 "$dir/generar.py" --capas 1 --destino "$tmp/una"
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/una"
  python3 "$dir/verificar.py" "$motor" "$modo"
  python3 "$dir/apilar.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" redpiler
python3 "$dir/probar_panel.py" "$motor" normal --guardar "$tmp/p21,0"
python3 "$dir/probar_panel.py" "$motor" normal --leer "$tmp/p21,0"
```
