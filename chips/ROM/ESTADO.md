# 17 · ROM de programa y constantes

**Revisión 1 en Java 1.20.4 y MCHPRS 0.5.2.** El cartucho de [2 KiB](ROM.schem) tiene 512 palabras. El de [16 KiB](juegos/ROM.schem) tiene 4.096 y está instalado junto a MAP, CTRL, LANE y una RAM64 de 256 bytes. La demostración lee patrones de prueba. Para ejecutar programas todavía hay que llevar Q a STATE.IR_IN y cerrar el circuito de la CPU.

## Cruzar de banco con una palanca

En `127.0.0.1:25565`, usá **`/tp 7250 44 8`**, mirá al sur y un poco hacia abajo. Dejá las tres palancas verdes apagadas. Cambiá la palanca amarilla **Cruce** en (7250,44,11) y esperá cuatro segundos a que se estabilicen las luces.

| Cruce | Dirección en bytes | AW | Dato en las 32 lámparas |
|---|---|---|---|
| Apagada | 0x03FC | 255, última palabra del banco 0 | 0x89ABCDEF |
| Encendida | 0x0400 | 256, primera palabra del banco 1 | 0xFEDCBA98 |

Las palancas verdes suman 2, 4 y 8 KiB. Con las tres encendidas se pasa del banco 14 al 15. El byte bajo está abajo, con el bit de menor peso a la izquierda mirando al sur. La palanca modifica los bits 2 a 10 de la entrada PC. CTRL queda en FETCH. El dato atraviesa ROM, MAP y LANE en modo palabra antes de llegar a las lámparas. Las entradas PC cableadas en el panel figuran como `null` en la lista de palancas de PC. Sus mandos están en CRUCE.

La parcela (14,0) usa el [laboratorio de 16 KiB](juegos/laboratorio.schem), con origen mundial (7172,8,4). La placa completa de memoria con su panel mide 393 × 130 × 508 y ocupa 2.217.195 bloques. Se comprobaron las 16 posiciones y la vuelta al inicio en Redpiler y al abrir una copia de la parcela en el motor normal.

## Disposición elegida

El [generador](generar.py) reutiliza la matriz de [ROM256](../ROM256/generar.py). AW[7:0] identifica la palabra local y AW[8] a AW[K−1] habilitan el banco dentro del mismo decodificador. Cada fila combina todos los bits de dirección. Las filas descartadas mantienen apagadas sus antorchas de datos. Las 32 salidas se reúnen en columnas comunes de vidrio y repetidores. La ROM es combinacional y carece de reloj y de escritura.

| Bancos × palabras por piso | Pisos | Caja X × Y × Z | Huella | Bloques con adaptadores | Subida / bajada en Q |
|---|---:|---|---:|---:|---|
| 2 × 32 | 16 | 77 × 66 × 102 | 7.854 | 224.342 | 50 / 50 |
| 2 × 64, elegida | 8 | 138 × 34 × 102 | 14.076 | 218.536 | 34 / 34 |
| 16 × 128 | 32 | 269 × 130 × 114 | 30.666 | 1.907.019 | 115 / 115 |

Las dos primeras usan los mismos binarios densos y las mismas cargas. Elegí 64 palabras por piso para reducir la altura en 32 bloques y ahorrar 5.806 bloques y 16 ticks, a cambio de 6.222 posiciones más en planta. La salida ya queda a la altura de MAP. El modelo de 16 KiB dedica tres bloques de ancho a las bajadas dentro de la cara del cartucho. Los 4.872 bloques de adaptación están incluidos en la tabla.

Los orígenes locales son (0,0,0). La cara de ambos conectores es oeste (−X). AW entra a Y=5 y Q sale a Y=32. El paso con aire es 139 × 35 × 103 o 270 × 131 × 115, respectivamente. Los pines se enumeran de bit bajo a alto en [2 KiB](pines.json) y [16 KiB](juegos/pines.json). El paso vertical entre bancos internos es de 16 bloques para 2 KiB y 8 para 16 KiB. El primer banco ocupa los pisos inferiores. Las dos ROM de 2 KiB se compararon con 114 bloques de ensayo adicionales por variante. La de 16 KiB lleva 120.

## Integración y tiempos

En la placa se intercambian los ejes X y Z del cartucho. La cara de conexión queda al norte. La ROM empieza en (153,0,239) para dos bancos y en (141,0,239) para dieciséis. ADDR[10:2] o ADDR[13:2] alimenta AW. Las nuevas pistas de dirección pasan por debajo de la placa. Los 32 pines Q quedan en (192 + 2i,32,239), cada uno unido por un repetidor hacia el norte al pin ROM_Q de MAP. El origen mundial de la ROM instalada es (7313,8,243).

| Montaje sin panel | Caja | Bloques | Cables y mandos incluidos |
|---|---|---:|---:|
| [2 KiB](integracion.schem) | 393 × 89 × 377 | 511.985 | 25.349 |
| [16 KiB](juegos/integracion.schem) | 393 × 130 × 508 | 2.202.904 | 27.791 |

Los máximos son ticks de redstone observados en los cambios ensayados. En la prueba directa se muestrearon los pines Q cada tick con un repetidor y una lámpara por bit. En la integración se observaron Q y LD durante 550 ticks por cambio cronometrado. Los resultados de ambos motores coincidieron.

| Camino | 2 KiB, subida / bajada | 16 KiB, subida / bajada |
|---|---|---|
| PC → Q | 78 / 76 | 159 / 159 |
| PC → LD | 135 / 134 | 216 / 216 |
| TMP → Q | 78 / 76 | 166 / 167 |
| TMP → LD | 135 / 134 | 221 / 225 |
| CLK → Q al salir de FETCH | 206 / 213 | 275 / 292 |
| CLK → LD al salir de FETCH | 264 / 269 | 333 / 349 |

Ambas variantes de 2 KiB pasaron las 512 lecturas en ambos motores. En la de 16 KiB, Redpiler recorrió las 4.096 direcciones en código Gray. La [prueba dirigida de MCHPRS normal](juegos/bordes_normal.json) completó 90 transiciones sobre 40 direcciones, incluidas las 15 fronteras y los bits individuales de AW. El barrido adicional de las 4.096 palabras en el motor normal se interrumpió antes de completarse. Para repetirlo, quitá `--bordes` de la prueba directa. Las palabras de los dos primeros bancos se contrastan con los dos CSV originales. Los otros 14 usan firmas calculadas a partir del índice de palabra.

La [prueba de placa](probar_placa.py) hizo 21, 25 y 53 comprobaciones con uno, dos y dieciséis bancos, respectivamente, y nueve flancos por configuración en cada motor. Incluye lecturas de datos con y sin signo, escritura prohibida a ROM, RESET y fallo en la primera dirección fuera de lo instalado. Un solo banco rechaza FETCH en 0x400, dos lo aceptan y rechazan 0x800, dieciséis rechazan 0x4000. Se comprueban HALT, CAUSE=1 en FETCH y CAUSE=7 en accesos de datos inválidos.

[Placa de 16 KiB en MCHPRS](juegos/placa_normal.json) · [Redpiler](juegos/placa_redpiler.json) · [Barrido de la ROM](juegos/tiempos_redpiler.json)

## Cambiar de binario

Desde la raíz, generá la imagen en otra carpeta. El ejemplo usa el programa del cursor. Las palabras se leen en orden little-endian, los bytes restantes se completan con cero y una imagen demasiado grande se rechaza antes de escribir archivos.

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/ROM
tmp=$(mktemp -d)
bin=software/cursor.bin
python3 "$dir/generar.py" --bancos 2 --imagen "$bin" --destino "$tmp"
python3 "$dir/verificar.py" "$motor" redpiler "$tmp" "$bin"
python3 "$dir/montar.py" "$tmp"
python3 "$dir/probar_placa.py" "$motor" redpiler "$tmp" "$bin"
python3 "$dir/laboratorio.py" "$tmp"
python3 "$dir/probar_panel.py" "$motor" redpiler "$tmp" --imagen "$bin"
```

Conservá la cantidad de bancos y filas para sustituir solo `ROM.schem`. Al cambiar capacidad, usá el montaje regenerado, que ajusta también los permisos de MAP. Para probarlo en otro espacio, copiá el nuevo `laboratorio.schem` con nombre propio a `chips/ROM256/servidor/schems/` y usá `//load nombre` y `//paste -u` en una parcela libre. La colocación debe incluir aire para retirar las antorchas de la imagen anterior si se sustituye un cartucho. El archivo `pines.json` registra el SHA-256 de los bytes instalados. Se probaron el cursor, un binario de 1.032 bytes que cruza de banco y su rechazo al pedir un solo banco.

## Repetir las mediciones

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/ROM
tmp=$(mktemp -d)
python3 "$dir/generar.py" --bancos 1 --destino "$tmp/uno"
python3 "$dir/generar.py" --bancos 2 --filas 32 --destino "$tmp/alta"
python3 "$dir/generar.py" --bancos 2 --destino "$tmp/dos"
python3 "$dir/generar.py" --bancos 16 --destino "$tmp/juegos"
for f in uno dos juegos; do
  python3 "$dir/montar.py" "$tmp/$f"
  for modo in normal redpiler; do
    python3 "$dir/probar_placa.py" "$motor" "$modo" "$tmp/$f"
  done
done
for modo in normal redpiler; do
  for f in alta dos; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/$f"
  done
done
python3 "$dir/verificar.py" "$motor" normal "$tmp/juegos" --bordes
python3 "$dir/verificar.py" "$motor" redpiler "$tmp/juegos"
python3 "$dir/laboratorio.py" "$tmp/juegos"
python3 "$dir/probar_panel.py" "$motor" redpiler "$tmp/juegos"
"$motor" "$tmp/juegos/laboratorio.schem" parcela "$tmp/p14,0" 4 8 4 </dev/null
```

Sigue [18 · RAM](../../fichas/18-RAM.md). Probar las palabras 63 y 64 con escrituras parciales antes de replicar más bancos. El perfil juegos de esta carpeta amplía la ROM. La RAM de la placa sigue siendo un único banco.
