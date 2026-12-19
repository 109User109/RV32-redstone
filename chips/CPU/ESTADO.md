# CPU · Primera placa con RAM y reloj común

**Probá la escritura y la lectura desde Minecraft Java 1.20.4.** Desde la raíz ejecutá `chips/ROM256/servidor/iniciar.sh`, entrá a `127.0.0.1:25565` y usá **`/tp 12074.5 113 6.5`**. Mirá al sur y abajo. La [parcela (23,0)](../ROM256/servidor/world/plots/p23,0) usa MCHPRS 0.5.2. El programa está grabado en la ROM.

Activá RUN, la palanca a la derecha del botón STEP. Cuando se encienda HALT, apagá RUN. La CPU necesita 17 pulsos. A 100 ticks por segundo tarda unos dos minutos, más si el servidor va lento. También podés usar STEP con RUN apagada, dejando al menos ocho segundos entre pulsos.

**El resultado es 43.** Desde `/tp 12061 113 5`, mirando al sur, buscá la fila inferior DATO. Se encienden las lámparas con pesos **1, 2, 8 y 32**. La fila sigue la entrada de escritura de RF. Al detenerse el reloj en EBREAK, conserva el resultado de la suma. El dato guardado en RAM es 42.

| Pasos | Instrucción terminada | Efecto |
|---:|---|---|
| 3 | LUI x1,0x10 | x1 contiene la dirección 0x10000 |
| 6 | ADDI x2,x0,42 | x2 contiene 42 |
| 9 | SW x2,0(x1) | RAM[0] recibe 42 |
| 12 | LW x3,0(x1) | x3 recupera 42 de RAM |
| 15 | ADDI x4,x3,1 | x4 contiene 43 |
| 17 | EBREAK | PC=20, PH=3, HALT=1 y CAUSE=3 |

Para volver al inicio, apagá RUN y dejá terminar el pulso. Activá RESET, esperá cuatro segundos, pulsá STEP, esperá ocho segundos y bajá RESET. Se conservan la RAM y los registros generales. Si querés ver cómo se cancela una escritura en la primera ejecución, usá RESET después del octavo paso. El noveno flanco vuelve a FETCH sin escribir.

## Montaje y pines

El [generador](generar.py) instala un solo CTRL y un solo CLOCK. Reutiliza la placa de [DEBUG](../DEBUG/ESTADO.md) y el distribuidor de [MAP](../MAP/montar.py). El nuevo modo externo de este último deja libres las entradas OP y F3 para DEC. MAP controla la selección de direcciones de ROM y RAM. FETCH_OK, MAP_ERR y ALIGN_ERR llegan a CTRL. La RAM exige simultáneamente STORE y RAM_SEL. La selección de carga se decodifica a partir de los cuatro bits de OP. Los 32 comparadores de cada rama dejan pasar TMP o LANE.LD a RF.WD.

Las direcciones PC y TMP entran en pares intercalados a paso cuatro en Y=45. Las filas de SD y de retorno se cruzan por debajo de la ejecución. En el cruce de los montantes de IR con el bus B se añadieron repetidores para aislar ambas señales. El trazado mantiene la huella de la placa anterior, 229.320 bloques de planta. La memoria se ubica por debajo de la CPU.

[CPU.schem](CPU.schem) mide **455 × 178 × 504**, con 1.171.989 bloques y paso con aire de (456,179,505). El origen local es la esquina mínima. [laboratorio.schem](laboratorio.schem) añade 40 palancas apagadas con sus soportes para KEYS y VID_Q. Su origen mundial es (11780,8,4). [pines.json](pines.json) enumera las coordenadas locales de los mandos, contactos y sondas con el bit menos significativo primero.

| Instancia | Origen o transformación dentro de CPU.schem |
|---|---|
| CTRL con EX, STATE, RF, IMM y CLOCK | (0,116,8), sin giro |
| DEC | (163−z,160+y,138−x) |
| DEBUG | (271,104,0), con visor de datos adicional al oeste |
| MAP | (188,34,218) |
| LANE | (152,34,282) |
| RAM64 | (356,34,282) |
| ROM256 | (209+z,11+y,401+x) |

La ROM de 1 KiB cubre 0x0000–0x03FF y la RAM de 256 bytes 0x10000–0x100FF. MAP reserva los rangos de vídeo y teclas. Por ahora la pantalla y el mando se prueban en otras parcelas. Las escrituras a vídeo no se almacenan en esta placa.

## Verificación

[verificar.py](verificar.py) prueba 28 flancos con STEP, RUN y RESET en cada motor. Se verificó también una copia de la parcela guardada. Al cancelar SW durante COMMIT no hubo pulsos de escritura y la palabra quedó en cero. En marcha continua el programa escribió 42 y lo recuperó en x3. Tras el siguiente RESET la celda conservó el 42.

| Placa de prueba | Ocupados | Huella | CLK hasta CTRL, STATE, RF y RAM64 | Activación y desactivación de RAM.WE |
|---|---:|---:|---:|---:|
| Sin DATO | 1.159.911 | 229.320 | 67 ticks | 525 y 1047 ticks |
| Con DATO | 1.172.069 | 229.320 | 67 ticks | 525 y 1047 ticks |

Los tiempos de WE se cuentan desde el comienzo del período de EXEC de SW en RUN. El flanco de COMMIT llega en el tick 874. Las cuatro entradas de reloj subieron juntas y quedaron altas durante 384 ticks de cada período de 768. En los flancos de SW y LW se comprobaron 24 ticks estables a cada lado en RAM.WE, RF.WE, BE, dirección de RAM y ambos buses de escritura. Elegí el visor de 32 bits porque permite comprobar el retorno de las cargas y mantiene el mismo período. Añade 12.158 bloques.

[pruebas.py](pruebas.py) ejecuta seis binarios más en MCHPRS normal y Redpiler. El de 60 flancos lee la ROM como datos y prueba SB, SH, SW, LB, LBU, LH, LHU y LW. La palabra 63 pasa de FFFFFFFF a FFFF80FF y luego a FEDD80FF. Una escritura en 0x10100 da causa 7 y preserva las palabras 0 y 63. Otros programas comprueban SW desalineado con causa 6, escritura en ROM con causa 7, salto fuera de ROM con causa 1 y ambos diagnósticos anteriores con EBREAK.

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/CPU
tmp=$(mktemp -d)
python3 "$dir/programas.py"
python3 "$dir/generar.py"
python3 "$dir/generar.py" --sin-visor --destino "$tmp/simple"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo"
  python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/simple"
done
for caso in bytes alineacion rom fetch diagnostico saltos; do
  python3 "$dir/pruebas.py" "$motor" "$tmp" "$caso" normal redpiler
done
python3 "$dir/verificar.py" "$motor" lectura chips/ROM256/servidor/world/plots/p23,0
python3 pruebas/logica.py
```

Para continuar, conectar PAD a MAP.KEYS y VIDEO.Q a MAP.VID_Q en Z=399 de la pieza sin palancas de prueba. Las líneas WD y BE salen de LANE hacia RAM. Separar los ramales de vídeo sin alimentar las demás entradas, distribuir la dirección de palabra y habilitar VIDEO con STORE y VID_SEL. Verificar de nuevo CLK en los cinco receptores.
