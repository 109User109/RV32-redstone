# 18 · RAM de 8 KiB

**La [RAM](RAM.schem) contiene 32 bancos de 64 palabras, con 32 bits por palabra y cuatro habilitaciones de byte.** La [placa de memoria](integracion.schem) reúne la RAM con 16 KiB de ROM, MAP, LANE y CTRL. Cabe en una parcela de MCHPRS 0.5.2 para Minecraft Java 1.20.4. La ROM contiene patrones de ensayo. PC, TMP, OP, F3 y SD todavía se manejan con palancas.

## Probar la memoria

En `127.0.0.1:25565`, usá **`/tp 7768 44 8`** y mirá al sur y un poco hacia abajo. La palanca amarilla **Cruce** está en (7768,44,11). Cambiala una vez y esperá a que se estabilicen las luces. Los seis segundos del cartel suponen 100 ticks de redstone efectivos por segundo. Con carga puede tardar más. El byte bajo está abajo y el bit menos significativo a la izquierda.

| Cruce | Dirección en bytes | Banco y palabra local | Lámparas |
|---|---|---|---|
| Apagada | 0x100FC | Banco 0, palabra 63 | AA55AA55 |
| Encendida | 0x10100 | Banco 1, palabra 0 | 55AA55AA |

La [parcela (15,0)](../ROM256/servidor/world/plots/p15,0) usa el [laboratorio](laboratorio.schem) en (7684,8,4). La precarga usa las entradas de la propia placa. Ejecuta dos escrituras de palabra con `AA55AA55` y `55AA55FF`, y una escritura de byte que reemplaza el último FF por AA. Queda seleccionada una lectura de palabra en COMMIT, con CLK, WE y Cruce apagados. La palanca modifica TMP[8] y los seis bits invertidos TMP[7:2]. Las 32 lámparas reciben la salida de LANE. Al pegar el esquema suelto hay que repetir la precarga para ver los patrones.

![Planta de la placa y perfil con los pisos y los buses](plano.svg)

## Disposición y capacidad

Cada byte tiene una matriz de 32 columnas y 64 pisos, con paso de cuatro bloques en Y. Dos pisos consecutivos forman un banco. AW[5:0] elige la palabra y AW[10:6] el banco. Cada fila decodifica los once bits antes de habilitar sus comparadores de lectura y abrir sus repetidores de escritura. WD y BE se comparten por byte. La escritura se permite solo si coinciden la dirección, BE, WE y el pulso de subida de CLK.

El distribuidor ocupa los primeros 34 bloques en X. Las troncales recorren Z en Y=18 y las derivaciones cruzan en Y=16. Los retardos del reloj compensan el recorrido y el ascenso de cada rama. Los retornos bajan junto a las matrices. El orden de norte a sur es byte 3, 1, 2 y 0 para dejar libre la esquina de MAP bajo el byte alto. Todos los cruces quedan dentro de la caja de la RAM.

| Bancos × columnas | Pisos por byte | Caja X × Y × Z | Huella | Bloques | AW → Q ↑ / ↓ | CLK → Q ↑ / ↓ |
|---|---:|---|---:|---:|---:|---:|
| 2 × 16 | 8 | 123 × 105 × 495 | 60.885 | 472.956 | 103 / 101 | 121 / 121 |
| 2 × 32 | 4 | 203 × 89 × 495 | 100.485 | 472.364 | 90 / 88 | 122 / 121 |
| **32 × 32** | **64** | **203 × 329 × 495** | **100.485** | **7.449.928** | **330 / 328** | **345 / 345** |

Mediciones en ticks de redstone hasta el último cambio en Q con una lámpara por bit, en ambos motores. AW alterna 63 y 64 con ceros y unos. CLK escribe en los extremos de la memoria. Las cuatro entradas de reloj de las matrices cambian juntas a los **55 ticks**. El flanco se propaga después a las celdas según el piso y la columna. Los tiempos corresponden a estas pruebas, sin garantía de máximo para todas las direcciones.

Elegí 32 columnas por piso. En la pareja ahorran 592 bloques y 16 de altura, y reducen 13 ticks la lectura a cambio de ampliar la huella. Con 16 columnas, 32 bancos requerirían 128 pisos por byte, unos 585 bloques de alto. Con 32 columnas la altura es 73 + 8 × bancos. A partir de Y=8 se dispone de 376 bloques en este servidor. **32 bancos es la mayor potencia de dos que cabe con esta disposición**. El distribuidor, el reloj y los retornos externos a las matrices suman 48.664 bloques, el 0,65 % del módulo.

## Interfaz de la revisión 1

El origen local es (0,0,0). Los [pines](pines.json) están en la cara oeste, con el bit cero primero. Las entradas AW, WD, BE, WE y CLK apuntan a +X. Q apunta a −X. El bloque externo se coloca en X=−1. El paso de cajas independientes con un bloque de aire es 204 × 330 × 496. El [ensayo](ensayo.schem) desplaza el módulo un bloque a +X y agrega 162 bloques entre mandos, lámparas y soportes.

| Pieza de la placa | Origen local | Transformación antes de sumar el origen |
|---|---|---|
| CTRL | (12,1,131) | Identidad |
| LANE | (100,23,120) | Identidad |
| MAP | (136,23,56) | Identidad |
| ROM de 16 KiB | (141,0,239) | (z,y,x) |
| RAM de 8 KiB | (304,0,0) | Identidad |

La placa ocupa **507 × 329 × 508** con 9.447.727 bloques, incluidos 29.251 de conexiones y ensayo. El laboratorio con panel ocupa 9.460.484. MAP reparte ADDR[12:2] y valida la dirección completa antes de truncarla. CTRL.STORE y MAP.RAM_SEL gobiernan WE. LANE conecta WD y BE directamente. Q retorna por MAP.RAM_Q y RWORD hasta LANE.LD.

El [enlazador](../../software/mapa.ld) mantiene por defecto RAM en 0x10000–0x11FFF y la pila en 0x12000. Probé el ejemplo gráfico con Clang y LLD para RV32I/ILP32. El binario de 328 bytes coincide con el anterior. Para variantes de 512, 1024, 2048, 4096 u 8192 bytes se puede pasar `-Wl,--defsym=__ram_bytes=512` antes de `-T software/mapa.ld`, sustituyendo 512 por la capacidad instalada. Comprobé los cinco valores de pila y el rechazo de 768 bytes. La reserva mínima de pila sigue siendo de 512 bytes.

## Pruebas

- En la pareja se hicieron 18 lecturas directas en el motor normal y 20 en Redpiler por variante. En 8 KiB se hicieron [30 en normal](tiempos_normal.json) y [62 en Redpiler](tiempos_redpiler.json). La prueba adicional escribe un patrón diferente en cada banco y relee en orden inverso. Se probaron los bits altos, el cambio 31/32, la última palabra y la inhibición por WE o BE. La máscara 0101 sobre `89ABCDEF` con WD=`FEDCBA98` deja `89DCCD98` en la palabra 64 y conserva `11223344` en la 63.
- Con la placa de 512 bytes y la de 8 KiB se prueban 60 estados durante 37 flancos por motor. Se comprueban las cargas de palabra, byte sin signo y media palabra con signo, la última dirección válida, el fallo con CAUSE=7 al intentar escribir en el primer byte externo y la conservación de la palabra cero tras RESET. [Normal](placa_normal.json) y [Redpiler](placa_redpiler.json).
- En el panel, la ida y vuelta desde Cruce hasta Q tarda 412 y 415 ticks. Hasta LD tarda 443 y 445. Se comprueban además las lámparas después de 600 ticks. [Normal](panel_normal.json) y [Redpiler](panel_redpiler.json). Al reabrir una copia de la parcela, los tiempos en ticks coincidieron y las 32 lámparas volvieron al patrón inicial. La prueba completa de reapertura, ida y vuelta llevó 31 segundos de pared en esta máquina.
- El [banco de pruebas](../ROM256/motor.rs) indexa las posiciones con eventos pendientes y procesa los eventos vencidos por lotes en el mismo orden de prioridad. El modo lectura abre una copia de una parcela sin ticks pendientes. Con los dos bancos de 32 columnas, las lecturas y los tiempos coincidieron con el banco de pruebas anterior en ambos motores. El servidor en uso conserva su ejecutable. Al regenerar los esquemas de RAM64 y las tres placas de memoria anteriores, sus archivos Sponge se conservaron byte por byte.

## Reproducir desde la raíz

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/RAM
tmp=$(mktemp -d)
for n in 16 32; do
  python3 "$dir/generar.py" --bancos 2 --columnas "$n" --destino "$tmp/par$n"
  for modo in normal redpiler; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/par$n"
  done
done
python3 "$dir/generar.py" --destino "$tmp/juegos"
for perfil in par32 juegos; do
  python3 "$dir/montar.py" "$tmp/$perfil"
  for modo in normal redpiler; do
    python3 "$dir/probar_placa.py" "$motor" "$modo" "$tmp/$perfil"
  done
done
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/juegos"
done
python3 "$dir/laboratorio.py" "$tmp/juegos"
python3 "$dir/probar_panel.py" "$motor" redpiler "$tmp/juegos"
python3 "$dir/probar_panel.py" "$motor" normal "$tmp/juegos" --guardar "$tmp/p15,0"
python3 "$dir/probar_panel.py" "$motor" normal "$tmp/juegos" --leer "$tmp/p15,0"
```

Sigue [19 · TILE](../../fichas/19-TILE.md). Comparar dos formas de mostrar 16 × 8 píxeles con memoria local y probar dos paneles vecinos. Al integrar la CPU quedan por unir el control y reloj de ambas placas, STATE, DEC, EX y el retorno de cargas a RF.
