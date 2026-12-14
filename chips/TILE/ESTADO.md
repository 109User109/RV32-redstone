# 19 · TILE de 16 × 8 píxeles

**La [pareja](pareja.schem) muestra 32 × 8 píxeles, conserva 256 bits y devuelve la fila seleccionada como una palabra de 32 bits.** El registro de cada píxel alimenta su lámpara aunque la CPU esté leyendo otra fila. El montaje usa Java 1.20.4 y MCHPRS 0.5.2.

![Vista frontal reconstruida con las lámparas de la parcela 16](visor.svg)

## Probar la unión de los paneles

En `127.0.0.1:25565` usá **`/tp 8261 33 8`** y mirá al sur. El frente está a 100 bloques. Desde el balcón se ven los dos paneles y, mirando hacia abajo, los tres controles.

1. Subí la palanca izquierda, esperá un segundo y pulsá el botón central **Guardar**. Se enciende el píxel 15 de la línea inferior.
2. Subí también la derecha y repetí el pulso. El píxel 16 completa la línea.
3. Bajá las dos palancas y volvé a pulsar para recuperar la imagen inicial. Mover una palanca por sí sola conserva la imagen.

Las palancas están en (8263,33,11) y (8259,33,11). El botón está en (8261,33,11). Las tres conexiones pasan por un canal bajo el visor. La [parcela (16,0)](../ROM256/servidor/world/plots/p16,0) se guardó después de escribir las ocho filas con los controles físicos, con ROW=7, WE=1, BE=0110 y CLK bajo. Los restantes bits WD conservan el patrón de la línea inferior. El [laboratorio suelto](laboratorio.schem) arranca vacío. Su origen mundial es (8196,8,4) y el de la pareja dentro del laboratorio es (2,12,104).

## Elección de la geometría

Probé tres pasos horizontales con cuatro bloques entre filas. En la versión de seis, un repetidor separa el comparador de la columna de retorno. En la de cinco, el comparador la alimenta directamente. En la de cuatro, retrasé la posición del registro tres bloques hacia atrás y desvié Q un bloque para que el retorno pase junto al bloqueo del vecino. Al final, WD y Q ocupan la misma X a alturas distintas. El reloj y el selector se reparten a ambos lados por detrás de las lámparas.

| Paso X | TILE X × Y × Z | Huella | Bloques | Pareja X × Y × Z | Huella | Bloques | Cableado de pareja |
|---|---|---:|---:|---|---:|---:|---:|
| 6 | 96 × 32 × 45 | 4.320 | 22.263 | 192 × 32 × 62 | 11.904 | 48.138 | 3.612 |
| 5 | 80 × 32 × 45 | 3.600 | 19.799 | 160 × 32 × 62 | 9.920 | 43.050 | 3.452 |
| **4** | **65 × 32 × 49** | **3.185** | **19.031** | **129 × 32 × 66** | **8.514** | **41.354** | **3.292** |

| Paso X | TILE CLK → luz ↑ / ↓ | Pareja CLK → luz ↑ / ↓ | Pareja CLK → Q ↑ / ↓ | Pareja ROW → Q ↑ / ↓ |
|---|---|---|---|---|
| 6 | 34 / 36 | 47 / 49 | 57 / 57 | 62 / 60 |
| 5 | 33 / 35 | 45 / 47 | 54 / 54 | 58 / 56 |
| **4** | **34 / 36** | **46 / 48** | **60 / 60** | **61 / 60** |

Máximos observados en ticks de redstone desde el cambio del mando hasta el último cambio de la señal indicada. CLK se midió al encender y apagar filas enteras. ROW se midió alternando las filas 0 y 7. Los tiempos coinciden entre motores. El paso 5 lee tres ticks antes en la prueba de dirección. Elegí el **paso 4** porque ocupa un 14,2 % menos de planta en la pareja y da píxeles cuadrados, incluso en las uniones. El frente útil mide 64 × 32 por pieza y 128 × 32 por pareja. De la primera a la última lámpara, contando ambos extremos, hay 61 × 29 y 125 × 29 bloques respectivamente.

## Integración física · revisión 1

La esquina mínima es (0,0,0). El frente mira al norte y se observa mirando al sur. El bit 0 queda a la izquierda. La lámpara de columna i y fila r está en (62−4i, 29−4r, 0). Los [pines](pines.json) están sobre la cara sur. ROW, WD, BE, WE y CLK entran hacia −Z. Q sale hacia +Z. La subida de CLK abre una ventana de escritura solo en la fila seleccionada y los bytes habilitados. BE[0] corresponde a los ocho bits bajos.

- [TILE](TILE.schem) tiene los pines en Z=48. WD[i] y Q[i] comparten X=61−4i, a Y=1 e Y=29. A Y=3 se ubican ROW en X=0,3,7, BE en X=19,15, WE en X=11 y CLK en X=23. El [ensayo](ensayo.schem) añade 78 bloques y termina en Z=49.
- **El paso de repetición es 64 en X y 32 en Y.** La caja mide 65 en X porque el último bloqueo y el primer retorno de la pieza contigua usan espacios distintos de la misma columna. Al ensamblar, pegar solo los bloques ocupados. Para copias independientes en Z, el paso con un bloque de aire es 50.
- En la pareja el panel bajo comienza en (64,0,0), el alto en (0,0,0). Ambos conservan el rumbo. En Z=65, WD[i] y Q[i] usan X=125−4i, con las mismas alturas. BE está a Y=3 en X=83,79,19,15. A Y=11 se ubican ROW en X=32,35,39, WE en X=43 y CLK en X=55. La [integración con mandos](integracion.schem) suma 146 bloques. Para VIDEO usar la pareja sin esos mandos.

## Verificación

En cada variante y motor se comprobaron 539 estados durante 175 flancos de TILE y 931 estados durante 305 flancos de la pareja. Se contrastó cada lámpara, Q y su carga. Las pruebas cubren esquinas, damero 5555/AAAA, máscaras individuales, WE bajo, BE nulo, cambios durante CLK alto y un uno móvil por todos los píxeles. Cambiar solo ROW no alteró la imagen. [Tiempos normales](tiempos_normal.json) · [Tiempos Redpiler](tiempos_redpiler.json)

También probé dos parejas apiladas sin hueco en una caja de 129 × 64 × 67 con mandos independientes. Se verificaron los 512 píxeles y ambos retornos en 32 flancos por pareja con datos distintos y entradas estables 24 ticks antes y después de la subida. Es una ventana ensayada. Queda medir la carga del controlador completo. [Pila normal](pila_normal.json) · [Pila Redpiler](pila_redpiler.json)

Desde la raíz, con Python y el motor del proyecto:

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/TILE
tmp=$(mktemp -d)
for paso in 6 5 4; do
  python3 "$dir/generar.py" --paso "$paso" --destino "$tmp/$paso"
  for modo in normal redpiler; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/$paso"
  done
done
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  python3 "$dir/apilar.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" redpiler
python3 "$dir/probar_panel.py" "$motor" normal --guardar "$tmp/p16,0"
python3 "$dir/probar_panel.py" "$motor" normal --leer "$tmp/p16,0"
```

Sigue [20 · VIDEO](../../fichas/20-VIDEO.md). Ocho parejas cubrirían 64 × 32 píxeles en una caja estimada de 257 × 128 × 66 antes del selector, los retornos compartidos y el reloj global. Empezar por una hilera de dos parejas y probar el cruce de las columnas 31 y 32.
