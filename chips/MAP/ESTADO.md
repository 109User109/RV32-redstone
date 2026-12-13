# 16 · MAP, bus de memoria y periféricos

**Revisión 1 en Minecraft Java 1.20.4 y MCHPRS 0.5.2.** La [placa de prueba](integracion.schem) une MAP, CTRL, LANE, ROM256 y RAM64. El reloj manual llega a CTRL y RAM64 en el mismo tick. Las entradas PC, TMP, SD, OP y F3 se fijan con mandos de ensayo. Vídeo y teclas todavía se prueban con datos externos.

## Ver por qué se detiene una escritura a ROM

En `127.0.0.1:25565`, usá **`/tp 6715 14 230`** y mirá al norte y abajo. El [panel](laboratorio.schem) de la parcela (13,0) tiene tres controles en Y=14, Z=227. De izquierda a derecha están RESET (X=6711), STEP (6714) y TMP[16] (6717). Las luces de fase, retiro, parada y causa están en Z=223. Esperá **ocho segundos entre pasos**.

1. Con ambas palancas bajas, pulsá STEP tres veces. El ensayo intenta escribir `0x80FEFE81` en la dirección 0. CTRL pasa por EXEC y COMMIT y se detiene en HALT. Se encienden CAUSE[0], [1] y [2]. El código 7 indica un permiso inválido. La ROM conserva `0x01234567` y la RAM sigue en cero.
2. Subí RESET, esperá un segundo, pulsá STEP una vez y bajá RESET tras el paso. Las luces de parada y causa se apagan.
3. Subí TMP[16] para dirigir la misma operación a `0x10000`. Esperá un segundo. Con dos pasos se enciende RETIRE en COMMIT. El tercero escribe en RAM y vuelve a FETCH. El cuarto muestra el dato de RAM en LD. RESET conserva la memoria.

La parcela se guardó en FETCH, antes del primer paso. Se verificó la secuencia sobre el esquema en ambos motores y sobre una copia del archivo guardado.

## Diseño y dimensiones

[MAP.schem](MAP.schem) usa el origen local (0,0,0). Los índices de [pines.json](pines.json) comienzan por el bit menos significativo. El paso con un bloque libre es 212 × 65 × 183 en X, Y, Z.

| Cara del conector | Entradas | Salidas |
|---|---|---|
| Norte (−Z) | PH, PC, TMP, OP y F3 | ADDR |
| Sur (+Z) | ROM_Q, VID_Q y KEYS | FETCH_OK, ALIGN_ERR, MAP_ERR, RAM_SEL y VID_SEL |
| Este (+X) | RAM_Q | |
| Oeste (−X) | | RWORD |

Las caras indican el vecino de conexión de cada repetidor. La sección de datos encaja entre LANE y RAM64. Los tres buses de lectura de 32 bits entran por grupos independientes. Un comparador en resta por entrada y bit aísla las fuentes. KEYS aporta ocho bits y deja en cero los otros 24.

El selector toma PC en FETCH y TMP en las demás fases. La matriz comprueba los bits superiores antes de truncar a la dirección local. FETCH_OK exige ROM instalada y alineación de palabra. CTRL da prioridad a ALIGN_ERR sobre MAP_ERR. Fuera de las regiones válidas RWORD conserva la selección por defecto de ROM que usa la referencia. Los permisos impiden capturar ese dato. Solo se admite LW en la base del mando.

| Paso de las entradas de datos | Caja con soportes | Huella | Bloques en inicio | Bloques en juegos |
|---|---|---:|---:|---:|
| 2, elegido | 211 × 64 × 182 | 38.402 | 28.594 | 28.581 |
| 4 | 263 × 64 × 182 | 47.866 | 36.442 | 36.429 |

El paso 2 ahorra **7.848 bloques** y alinea las 32 salidas de ROM256 con los pines de MAP. Ambas variantes llevan las mismas 561 piezas de prueba adicionales en [ensayo.schem](ensayo.schem). El perfil inicio usa un banco de cada tipo. En juegos se validaron los límites para 16 bancos de ROM y 32 de RAM mediante entradas de prueba. Los parámetros del generador admiten las potencias de dos intermedias. Se probó además el paso 2 con dos bancos de ROM y uno de RAM mediante firmas externas. Pasó 725 casos en cada motor.

## Mediciones

Por variante, perfil y motor se comprobaron 725 casos y se midieron 78 transiciones. Se probaron las fronteras de cada región, los bits altos de dirección, la alineación, los permisos y cuatro firmas distintas. Los máximos observados de subida / bajada en ticks de redstone coincidieron en los dos motores. Se muestreó la salida cada tick durante 180 ticks.

| Camino | Paso 2 | Paso 4 |
|---|---|---|
| PH → ADDR | 28 / 28 | 28 / 28 |
| PH → RWORD | 109 / 99 | 121 / 111 |
| TMP → RWORD | 91 / 86 | 103 / 98 |
| PH → FETCH_OK | 49 / 40 | 49 / 40 |
| PH → MAP_ERR | 41 / 55 | 41 / 55 |
| PH → ALIGN_ERR | 28 / 28 | 28 / 28 |
| ROM_Q → RWORD | 44 / 44 | 48 / 48 |
| RAM_Q → RWORD | 16 / 16 | 24 / 24 |
| VID_Q → RWORD | 21 / 21 | 26 / 26 |
| KEYS → RWORD | 22 / 22 | 29 / 29 |

[Mediciones normales](tiempos_normal.json) · [Redpiler](tiempos_redpiler.json)

## Integración con los bancos reales

El montaje de inicio mide 393 × 89 × 313 y ocupa 400.433 bloques. Las cinco piezas suman 375.850. Los enlaces de datos usan 9.480 y los demás cables y mandos usan 15.103. El [laboratorio](laboratorio.py) ocupa 402.613 bloques en la misma caja y tiene origen mundial (6660,8,4).

| Pieza | Origen en la placa | Adaptación |
|---|---|---|
| MAP | (136,23,56) | Los cruces de dirección quedan debajo de los bancos |
| CTRL | (12,1,131) | PH vuelve a MAP y las tres señales de diagnóstico vuelven a CTRL |
| ROM256 | (157,0,239) | X y Z intercambiados. Un repetidor por salida de datos |
| LANE | (100,23,120) | WD y BE atraviesan el espacio de MAP por 36 pistas rectas |
| RAM64 | (304,23,120) | Q entra a MAP y RWORD va a LANE, con un repetidor por bit en cada enlace |

Cada motor pasó **532 comprobaciones de estado y 69 flancos**. Se recorrieron las 256 palabras de ROM y las 64 de RAM. Se ensayaron SW, SH, SB, lectura, desalineación, escritura a vídeo, acceso al mando y RESET durante STORE. Se comprobaron direcciones prohibidas que comparten los índices bajos de las palabras 0 y 63 de RAM. El ensayo verifica la conservación de la RAM después de las faltas. El PC está fijo durante cada operación. La retención del registro de PC se ensayó aparte en [CTRL](../CTRL/ESTADO.md).

Desde la palanca CLK, ambas ramas suben en el tick 35. Se verificó WE en torno al flanco y durante la mitad alta de los pasos inhibidos. En los seis primeros pasos, que incluyen una escritura y una lectura del último byte de RAM, LD tardó hasta 320 ticks desde CLK dentro del período de 768. Falta medir la placa completa con el retorno de escritura a RF.

[Placa normal](placa_normal.json) · [Placa con Redpiler](placa_redpiler.json)

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/MAP
tmp=$(mktemp -d)
python3 "$dir/generar.py"
python3 "$dir/montar.py"
python3 "$dir/laboratorio.py"
python3 "$dir/generar.py" --paso 4 --destino "$tmp/ancha"
python3 "$dir/generar.py" --rom 16 --ram 32 --destino "$tmp/juegos"
python3 "$dir/generar.py" --rom 16 --ram 32 --paso 4 --destino "$tmp/juegos-ancha"
python3 "$dir/generar.py" --rom 2 --destino "$tmp/doble"
for modo in normal redpiler; do
  for carpeta in "$dir" "$tmp/ancha" "$tmp/juegos" "$tmp/juegos-ancha" "$tmp/doble"; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$carpeta"
  done
  python3 "$dir/probar_placa.py" "$motor" "$modo"
  python3 "$dir/probar_panel.py" "$motor" "$modo"
done
"$motor" "$dir/laboratorio.schem" parcela "$tmp/p13,0" 4 8 4 </dev/null
```

Sigue [17 · ROM](../../fichas/17-ROM.md). Para probar el salto de 0x3FC a 0x400, generar MAP con `--rom 2` en otra carpeta y llevar ADDR[10] al selector de banco. Con un solo banco FETCH a 0x400 debe seguir fallando.
