# Parábola en C · Parcela 25

> La parcela 25 actual contiene [Snake](../SNAKE/ESTADO.md). Este informe corresponde al commit `a89715f`. Para la gráfica usá `/rp compile --io-only` antes de acelerar.

**La CPU de redstone ejecuta código C compilado a RV32I.** La palanca Izquierda mueve la curva cuatro filas. El programa lee el mando, escribe en la memoria de vídeo y deja de dibujar mientras el bit 0 conserve su valor.

| Izquierda apagada | Izquierda encendida |
|---|---|
| ![Curva al abrir la parcela](visor.svg) | ![Curva cuatro filas más arriba](arriba.svg) |

Las vistas se generaron leyendo las 8.192 lámparas de una copia de la [parcela 25 original](https://github.com/109User109/RV32-redstone/blob/a89715f/chips/ROM256/servidor/world/plots/p25,0) con Redpiler. Cada píxel de la pantalla de 64 × 32 ocupa 2 × 2 lámparas contiguas.

## Probar la gráfica

1. Con Minecraft Java 1.20.4 entrá a `127.0.0.1:25565`. Si el servidor local está apagado, ejecutá `chips/ROM256/servidor/iniciar.sh` desde la raíz.
2. Usá **`/tp 13056 79 9.5`** y mirá al sur. La gráfica ya está dibujada. Si no ves el frente completo, probá con 16 chunks de renderizado.
3. Ejecutá **`/rp compile --io-only`** dentro de la parcela y esperá a que termine la compilación. Activá **RUN** en (13058,79,12) y **Izquierda** en (13053,79,12). Apagá Izquierda para que la curva baje.
4. Dejá que termine de redibujar antes de apagar RUN. El programa actualiza la pantalla por filas. Si pausás a mitad del dibujo, volvé a activar RUN para completarlo.

Solo esta parcela se preparó con un límite de 20.000 ticks de redstone por segundo. Si el servidor sostiene esa velocidad, el cambio tarda unos nueve segundos, más hasta 0,39 s para leer el mando. Con el motor normal puede tardar varios minutos. Consultá el ritmo efectivo con `/rtps`. Para depurar, bajá RUN, usá `/rtps 100` y `/rp r` y andá a `/tp 13099 297 6.5` para acceder a STEP y RESET. Para recuperar el ritmo de la demo, usá `/rp compile --io-only` y `/rtps 20000`.

## Dos programas en el mismo circuito

[compilar-inicio.sh](../../software/compilar-inicio.sh) usa Clang, LLD y LLVM para RV32I/ILP32 sin bibliotecas del host. La opción `__inicio` del [enlazador](../../software/mapa.ld) limita la ROM a 1 KiB y la RAM a 256 bytes. El puntero de pila empieza en 0x10100 con 128 bytes reservados. El perfil juegos conserva su memoria de 16 KiB y 8 KiB y su reserva de 512 bytes. Se verificaron los límites de pila con 512, 1.024, 2.048, 4.096 y 8.192 bytes de RAM y el rechazo de 768.

| ROM | Bytes | Pila reservada por el prólogo de main | Instrucciones hasta el primer dibujo completo | Subir / bajar | Bloques |
|---|---:|---:|---:|---:|---:|
| [Original](../../software/grafica.c) en [laboratorio.schem](laboratorio.schem) | 328 | 16 | 1.006 | 975 / 975 | 2.207.591 |
| [Por filas](../../software/grafica_filas.c) en [GRAFICA.schem](GRAFICA.schem) | 640 | 64 | 149 | 71 / 69 | 2.208.326 |

La original calcula cuadrados con sumas, limpia el frente y actualiza los píxeles por separado. La elegida calcula en compilación las máscaras para cada mitad de fila. La CPU usa la tecla para elegir la dirección de destino en VRAM y escribe 34 palabras de imagen y ocho de borrado. Este ahorro sirve para las dos posiciones de esta curva fija. El laboratorio conserva el cálculo dinámico.

Los [conteos](medidas.json) vienen de la [red lógica](referencia.py). El punto de medida es la vuelta a la instrucción LW que consulta el mando. Ambas versiones tardan tres instrucciones en sondear sin cambios. La versión por filas reserva 64 bytes en el prólogo y accede a los 52 superiores. La original usa 16. Al iniciar, la ROM elegida ejecuta 80 instrucciones hasta la primera consulta y 69 para dibujar. La parcela quedó en PC=0x1A8 y fase FETCH, con RUN apagado.

## Pruebas físicas y velocidad

[verificar.py](verificar.py) ejecutó ambos esquemas con Redpiler en MCHPRS 0.5.2. Se comparó cada lámpara con la fórmula `y = 28 − floor((x−32)²/64) − 4 × (PAD & 1)` para PAD igual a 0, 1, 3 y 0. El 3 comprueba que el bit 1 no provoca un dibujo nuevo. El motor normal ejecutó las 149 instrucciones iniciales de la versión por filas y guardó el primer cuadro. Se reabrió la copia con el nuevo ritmo y se repitieron las comprobaciones con Redpiler. La original se probó en la red lógica y en Redpiler.

[medir.py](medir.py) alternó cuatro veces el bit 0 sin detener RUN en una copia de la parcela. Se midió tiempo de pared en el motor local compilado, sin límite de velocidad y con lotes de 1.000 ticks. Se excluyeron la compilación, el envío al cliente y la lectura completa del frente. Se comprobó cada cuadro antes del cambio siguiente.

| Acción | Ticks | Segundos de las dos pruebas | Instrucciones/s |
|---|---:|---|---|
| Subir | 184.032 | 2,411 y 2,361 | 29,45 y 30,08 |
| Bajar | 178.848 | 2,370 y 2,341 | 29,12 y 29,47 |

La placa conserva el [cableado de SISTEMA](../SISTEMA/ESTADO.md), su reloj de 864 ticks y el retardo común de 75 ticks. Cambian la ROM y un cartel. Las dos variantes ocupan 455 × 362 × 504, con huella de 229.320 bloques y paso de (456,363,505). El origen local es (0,0,0) y el mundial (12804,8,4). [Pines y sondas](pines.json) enumera los buses desde el bit 0. Los mandos se accionan desde el norte y alimentan hacia +Z. El frente mira hacia −Z. CPU, PAD y VIDEO conservan las posiciones y los sentidos de la parcela 24.

## Espacio para los bancos

[espacio.py](espacio.py) cuenta los bloques ocupados dentro de cajas rectangulares con un bloque de separación, manteniendo cuatro bloques de margen horizontal respecto de los bordes de la parcela. Trabaja sobre el esquema real sin retirar la memoria instalada.

- La ROM de 16 KiB cabe en (376,1,1) al intercambiar X y Z. Su caja pasa a 114 × 130 × 269.
- Al oeste hay una caja vacía de 111 × 206 × 489 desde (1,1,1). Admite 15 bloques RAM64 de 103 × 66 × 89 después de intercambiar X y Z, con orígenes (1, 1+70j, 1+100k) para j de 0 a 2 y k de 0 a 4. Con el banco actual sumarían 4 KiB.
- La caja completa de la RAM de 8 KiB invade como mínimo 583.605 bloques existentes entre las dos orientaciones. Es el recuento dentro de la caja y su margen, no la cantidad de choques entre bloques sólidos.

El análisis comprueba encaje geométrico. Todavía falta conectar los bancos, los selectores y los retornos. El primer ensayo propuesto es añadir un segundo RAM64, probar 0x100FC y 0x10100 y medir de nuevo el reloj y la lectura antes de repetir el montaje.

## Reproducción desde la raíz

Los archivos publicados se compilaron con Clang 23.1.4. El script de espacio usa NumPy. La prueba de precarga normal puede tardar varios minutos.

```sh
set -eu
dir=chips/GRAFICA
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-inicio.sh "$tmp"
python3 "$dir/generar.py" "$tmp"
python3 "$dir/referencia.py" "$tmp"
for f in grafica.bin grafica_filas.bin GRAFICA.schem laboratorio.schem pines.json medidas.json; do
    cmp "$dir/$f" "$tmp/$f"
done
python3 "$dir/verificar.py" "$motor" redpiler --original
python3 "$dir/verificar.py" "$motor" redpiler
python3 "$dir/verificar.py" "$motor" precarga "$tmp/inicial"
"$motor" "$tmp/inicial" ritmo "$tmp/p25,0" 20000
python3 "$dir/verificar.py" "$motor" lectura-rp "$tmp/p25,0" --directorio "$tmp"
python3 "$dir/medir.py" "$motor" "$tmp/p25,0"
python3 "$dir/espacio.py"
python3 pruebas/logica.py
```
