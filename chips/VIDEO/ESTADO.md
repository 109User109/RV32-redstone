# 20 · VIDEO de 64 × 32

**El frente continuo mide 128 × 64 lámparas. Cada uno de los 64 × 32 píxeles ocupa un cuadrado de 2 × 2 sin separación.**

Los 16 paneles de [VIDEO.schem](VIDEO.schem) guardan 2.048 píxeles en 64 palabras de 32 bits. El controlador lee una palabra y permite escribir cualquiera de sus cuatro bytes en la subida de CLK. Se probó el bus en los pines de VIDEO. La conexión a MAP y al resto de la CPU queda para el ensamblado.

![Lectura de las lámparas guardadas en la parcela 20](visor.svg)

## Probar el visor

En Minecraft Java 1.20.4, MCHPRS 0.5.2, entrá a `127.0.0.1:25565` y usá **`/tp 10373 89 8`**. Mirá al sur. El frente está a 82 bloques. Si falta parte de la imagen, aumentá la distancia de renderizado a 16 chunks.

1. Bajá la palanca izquierda, esperá un segundo y pulsá el botón central. Se apagan las cuatro píxeles del ojo izquierdo.
2. Probá la otra palanca. La imagen se conserva entre pulsos.
3. Dejá ambas arriba y pulsá otra vez para encender los dos ojos.

En la [parcela (20,0)](../ROM256/servidor/world/plots/p20,0) las palancas están en (10375,89,11) y (10371,89,11), el botón en (10373,89,11). Un conducto bajo el balcón lleva las tres líneas hacia atrás. El botón escribe los bytes centrales de la palabra 26, en 0x20068. Las palancas activan WD[12:9] y WD[22:19]. El [laboratorio](laboratorio.schem) arranca vacío. La parcela guarda el resultado de cargar las 64 palabras con las entradas físicas y el botón. La vista al inicio de este informe reproduce las lámparas leídas al reabrirla.

## Revisión 2 · Del banco al frente

La [matriz pequeña](../TILE/matriz.schem) validó los 512 patrones de nueve píxeles antes de ampliar el frente. Se conservaron las 64 palabras y el controlador de dos bloques de paso en Z. Los ocho [bancos de TILE](../TILE/banco.schem) exponen ahora sus datos almacenados directamente al adaptador. La [comparación en la pareja](../TILE/ESTADO.md) favoreció cruzar las columnas en dos niveles. El ajuste de altura se hace detrás de las lámparas. El marco del laboratorio cubre los laterales y deja libre toda el área de imagen.

| Versión | Frente físico | Caja con soportes | Huella | Bloques | CLK → luz ↑ / ↓ | CLK → Q ↑ / ↓ | AW → Q ↑ / ↓ |
|---|---|---|---:|---:|---:|---:|---:|
| 1 · puntos separados | 256 × 128 | 257 × 138 × 161 | 41.377 | 409.628 | 117 / 119 | 159 / 159 | 162 / 108 |
| **2 · píxeles de 2 × 2** | **128 × 64** | **257 × 138 × 251** | **64.507** | **931.292** | **154 / 156** | **159 / 159** | **162 / 108** |

Máximos observados en ticks de redstone en los extremos de cada hilera. El frente ocupa un cuarto de la superficie anterior. El conjunto necesita 90 bloques más de fondo y 521.664 bloques adicionales. El retardo visual máximo medido aumenta 37 ticks. Las mediciones de lectura de CPU coinciden. En los laboratorios se adelantó la pantalla hacia el balcón y se conservó la posición de los conectores traseros.

## Conexión física · revisión 2

El origen local es la esquina mínima (0,0,0). El frente mira al norte. Las lámparas de columna c y fila r están en (190−2c+i, 103−2r+j, 0) para i, j en {0,1}. El observador mira al sur, con el bit 0 a la izquierda. Los bancos se intercalan cada 128 en X y 32 en Y. Para repetir módulos VIDEO independientes con un bloque libre, reservar pasos de 258, 139 y 252 respectivamente.

Los [pines](pines.json) pasaron de Z=160 a Z=250 y conservan X e Y, ordenados desde el bit 0. AW[5:4] elige la hilera desde arriba, AW[3:1] la fila interna y AW[0] la mitad. Solo la pareja elegida recibe WE activo.

| Bus | X por bit | Y | Rumbo | Conexión prevista |
|---|---|---|---|---|
| WD | 189−4i | 5 | −Z | LANE.WD |
| Q | 189−4i | 129 | +Z | MAP.VID_Q |
| BE | 147, 143, 83, 79 | 15 | −Z | LANE.BE |
| AW | 70, 96, 99, 103, 74, 78 | 31, 23, 23, 23, 31, 31 | −Z | MAP.ADDR[7:2] |
| WE | 82 | 31 | −Z | CTRL.STORE AND MAP.VID_SEL en COMMIT válido |
| CLK | 119 | 23 | −Z | CLOCK.CLK |

El [ensayo](ensayo.schem) ocupa 257 × 138 × 252 y suma 152 bloques. El laboratorio mide 260 × 146 × 347, ocupa 981.588 bloques y empieza en (10244,8,4). VIDEO se ubica en (2,8,86) dentro del laboratorio. Para ensamblar, usar la pieza sin mandos y reservar espacio para adaptar la salida a MAP y equilibrar CLK con las demás ramas.

## Pruebas y reproducción

MCHPRS [normal](tiempos_normal.json) y [Redpiler](tiempos_redpiler.json) coincidieron en los 632 estados y 283 flancos de la pantalla completa. Cada estado compara Q, su carga y las 8.192 lámparas con un arreglo de bytes. Se cubren las esquinas, columnas 15, 16, 31 y 32, bit 31 de 0x200FC, punteado, damero, palabras distintas, borrado, lectura tras SB, BE nulo, WE bajo y cambios durante CLK alto.

En otra prueba de 96 flancos por motor se reprodujo el período de CLOCK en los pines, con 384 ticks en alto y 384 en bajo. Se cambiaron las entradas 24 ticks antes y después de la subida. Esa ventana funcionó en el ensayo. Hay que volver a medir con los cables de la placa. El laboratorio se verificó en ambos motores y se releyó la parcela guardada con el motor normal.

Estos comandos regeneran y verifican una copia temporal de la parcela desde la raíz del proyecto.

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/VIDEO
tmp=$(mktemp -d)
python3 chips/TILE/generar.py
python3 chips/TILE/laboratorio.py
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo"
  python3 "$dir/ventana.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" redpiler
python3 "$dir/probar_panel.py" "$motor" normal --guardar "$tmp/p20,0"
python3 "$dir/probar_panel.py" "$motor" normal --leer "$tmp/p20,0"
```

El [visor de PAD](../PAD/ESTADO.md) conecta el cursor al mismo frente en la parcela 19.
