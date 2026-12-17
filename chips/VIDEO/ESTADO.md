# 20 · VIDEO de 64 × 32

Los 16 paneles de [VIDEO.schem](VIDEO.schem) guardan 2.048 píxeles en 64 palabras de 32 bits. El controlador lee una palabra y permite escribir cualquiera de sus cuatro bytes en la subida de CLK. Se probó el bus en los pines de VIDEO. La conexión a MAP y al resto de la CPU queda para el ensamblado.

![Lectura de las lámparas guardadas en la parcela 17](visor.svg)

## Probar el visor

En Minecraft Java 1.20.4, MCHPRS 0.5.2, entrá a `127.0.0.1:25565` y usá **`/tp 8837 89 8`**. Mirá al sur. El frente está a 172 bloques. Si falta parte de la imagen, aumentá la distancia de renderizado a 16 chunks.

1. Bajá la palanca izquierda, esperá un segundo y pulsá el botón central. Se apagan las cuatro luces del ojo izquierdo.
2. Probá la otra palanca. La imagen se conserva entre pulsos.
3. Dejá ambas arriba y pulsá otra vez para encender los dos ojos.

En la [parcela (17,0)](../ROM256/servidor/world/plots/p17,0) las palancas están en (8839,89,11) y (8835,89,11), el botón en (8837,89,11). Un conducto bajo el balcón lleva las tres líneas hacia atrás. El botón escribe los bytes centrales de la palabra 26, en 0x20068. Las palancas activan WD[12:9] y WD[22:19]. El [laboratorio](laboratorio.schem) arranca vacío. La parcela guarda el resultado de cargar las 64 palabras con las entradas físicas y el botón. La vista al inicio de este informe reproduce las lámparas leídas al reabrirla.

## Elección de los cruces

Probé una hilera de cuatro TILE con ambas mitades, decodificación, reloj y cargas de 32 lámparas. Las pistas transversales se cruzan con las longitudinales a otra altura. Cada entrada baja por dos inversores para alimentar ambas mitades. Los comparadores aíslan los retornos y los repetidores evitan que una mitad alimente a la otra. Los datos de escritura pasan por debajo de los paneles y la lectura vuelve por arriba. El controlador añade ocho bloques debajo del frente y dos encima.

| Montaje | X × Y × Z | Huella | Bloques ocupados | CLK → luz ↑ / ↓ | CLK → Q ↑ / ↓ | AW → Q ↑ / ↓ |
|---|---|---:|---:|---:|---:|---:|
| Hilera, paso Z 3 | 257 × 42 × 192 | 49.344 | 135.860 | 71 / 73 | 115 / 115 | 118 / 67 |
| Hilera, paso Z 2 | 257 × 42 × 161 | 41.377 | 129.128 | 69 / 71 | 111 / 111 | 114 / 62 |
| **Pantalla, paso Z 2** | **257 × 138 × 161** | **41.377** | **409.628** | **117 / 119** | **159 / 159** | **162 / 108** |

Máximos observados en ticks de redstone hasta el último cambio. Las flechas indican encendido y apagado de la salida. Se escribieron palabras enteras en los extremos de cada hilera y se alternaron direcciones complementarias. En las dos variantes de hilera se verificaron 79 flancos y 176 estados por motor. El paso de dos ahorró 31 bloques de fondo, el 16,1 % de la planta. El controlador completo añade 78.796 bloques a las ocho parejas.

## Conexión física · revisión 1

El origen local es la esquina mínima (0,0,0). El frente mira al norte. La lámpara (columna c, fila r) está en (254−4c, 133−4r, 0). El observador mira al sur, con el bit 0 a la izquierda. Las parejas de [TILE](../TILE/ESTADO.md) se intercalan cada 128 en X y 32 en Y. El paso de los cruces en Z es 2. Para repetir módulos VIDEO independientes con un bloque libre, reservar pasos de 258, 139 y 162 respectivamente.

Los [pines](pines.json) están en Z=160, ordenados desde el bit 0. AW[5:4] elige la hilera desde arriba, AW[3:1] la fila interna y AW[0] la mitad. Solo la pareja elegida recibe WE activo.

| Bus | X por bit | Y | Rumbo | Conexión prevista |
|---|---|---|---|---|
| WD | 189−4i | 5 | −Z | LANE.WD |
| Q | 189−4i | 129 | +Z | MAP.VID_Q |
| BE | 147, 143, 83, 79 | 15 | −Z | LANE.BE |
| AW | 70, 96, 99, 103, 74, 78 | 31, 23, 23, 23, 31, 31 | −Z | MAP.ADDR[7:2] |
| WE | 82 | 31 | −Z | CTRL.STORE AND MAP.VID_SEL en COMMIT válido |
| CLK | 119 | 23 | −Z | CLOCK.CLK |

El [ensayo](ensayo.schem) ocupa 257 × 138 × 162 y suma 152 bloques. El laboratorio mide 260 × 146 × 347, ocupa 422.096 bloques y empieza en (8708,8,4). VIDEO se ubica en (2,8,176) dentro del laboratorio. Para ensamblar, usar la pieza sin mandos y reservar espacio para adaptar la salida a MAP y equilibrar CLK con las demás ramas.

## Pruebas y reproducción

MCHPRS [normal](tiempos_normal.json) y [Redpiler](tiempos_redpiler.json) coincidieron en los 632 estados y 283 flancos de la pantalla completa. Cada estado compara Q, su carga y las 2.048 lámparas con un arreglo de bytes. Se cubren las esquinas, columnas 15, 16, 31 y 32, bit 31 de 0x200FC, punteado, damero, palabras distintas, borrado, lectura tras SB, BE nulo, WE bajo y cambios durante CLK alto.

En otra prueba de 96 flancos por motor se reprodujo el período de CLOCK en los pines, con 384 ticks en alto y 384 en bajo. Se cambiaron las entradas 24 ticks antes y después de la subida. Esa ventana funcionó en el ensayo. Hay que volver a medir con los cables de la placa. El laboratorio se verificó en ambos motores y se releyó la parcela guardada con el motor normal.

Estos comandos regeneran y verifican una copia temporal de la parcela desde la raíz del proyecto.

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/VIDEO
tmp=$(mktemp -d)
for paso in 3 2; do
  python3 "$dir/generar.py" --hileras 1 --paso "$paso" --destino "$tmp/$paso"
  for modo in normal redpiler; do
    python3 "$dir/verificar.py" "$motor" "$modo" --directorio "$tmp/$paso"
  done
done
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo"
  python3 "$dir/ventana.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" redpiler
python3 "$dir/probar_panel.py" "$motor" normal --guardar "$tmp/p17,0"
python3 "$dir/probar_panel.py" "$motor" normal --leer "$tmp/p17,0"
```

Sigue [21 · PAD](../../fichas/21-PAD.md). Usar el balcón como referencia para los ocho controles de juego. Probar los 256 valores de KEYS antes de unirlos a MAP.
