# 14 · CTRL, revisión 1

El controlador avanza por FETCH, EXEC y COMMIT con el reloj común. Si hay una falta, conserva el PC causante y muestra HALT y CAUSE hasta el flanco de RESET. La placa con CTRL cabe en **455 × 49 × 496**, la misma caja que la placa con CLOCK. Versión probada en Minecraft Java 1.20.4 con MCHPRS 0.5.2.

## Panel jugable

En `127.0.0.1:25565` usá **`/tp 5955 21 97`** y mirá al norte y abajo. El botón STEP está en (5956,21,96), la palanca RUN en (5956,21,98). Las luces de fase PH[0] y PH[1] están en X=5956 y 5960, Y=21, Z=89. El bit de menor peso queda a la izquierda mirando al norte.

El panel entrega la instrucción fija **JAL x0,+12** (0x00C0006F). Esperá ocho segundos entre pulsaciones. En marcha continua, cada tres flancos se completa un salto. Para detener el reloj apagá RUN y dejá terminar el pulso. Las lámparas de PH indican la fase que va a ejecutarse en el próximo flanco.

| Pulsos desde el arranque | PH[1:0] | Fase siguiente | PC | TMP | NEXT |
|---:|---|---|---:|---:|---:|
| 0 | 00 | FETCH | 0 | 0 | 0 |
| 1 | 01 | EXEC | 0 | 0 | 0 |
| 2 | 10 | COMMIT | 0 | 4 | 12 |
| 3 | 00 | FETCH | 12 | 4 | 12 |
| 6 | 00 | FETCH | 24 | 16 | 24 |

Para probar una instrucción ilegal, dejá RUN apagada después de tres pulsos. Activá BAD en (6040,25,12). Con dos STEP separados por ocho segundos, PH queda en 11, PC sigue en 12 y se encienden HALT y CAUSE[2]. Apagá BAD. Otro paso conserva la falta. Activá RESET en (6031,25,12), pulsá STEP y luego apagá RESET. El PC vuelve a 0 y se borra CAUSE. HALT bloquea las escrituras aunque CLOCK siga oscilando.

## Diseño y conexiones

El [generador](generar.py) coloca una matriz de productos compartidos y siete bits de registro de flanco. Cuatro bits internos distinguen fase distinta de FETCH, EXEC, COMMIT y HALT. Tres conservan el código de diagnóstico. CAUSE[3] permanece en cero. RESET inhibe las capturas y escrituras antes del flanco y borra los registros de control en ese flanco. En los accesos de datos, ALIGN_ERR tiene prioridad sobre MAP_ERR. La codificación sigue el [contrato](../../placa/CONTRATO.md).

[CTRL.schem](CTRL.schem) tiene origen local (0,0,0), huella 10.665, paso con aire (136,15,80) y 10.325 bloques. Las entradas están en la cara norte salvo CLK, que entra por el oeste. Las salidas están al sur. Los siete retornos en paralelo comparten el nivel Y=9. [Pines y sentidos](pines.json) incluye los 32 contactos de NPC. Sólo los dos bits bajos se usan para comprobar la alineación.

El [montaje](integracion.schem) sitúa CTRL en (312,12,6), sin giro. Los enlaces a NPC[1:0] salen de bloques compartidos con STATE. OP alimenta a la vez EX y CTRL. FETCH_EN, EXEC_EN, RETIRE y RESET llegan a STATE. RF_WE alimenta RF. STORE tiene una lámpara de prueba. El montaje suma 13.648 bloques a los 548.822 de la placa anterior, incluidos 3.323 netos de conexiones y cambios de mandos. El [laboratorio](laboratorio.schem) tiene 562.716 bloques y origen mundial (5636,8,4) en (11,0).

Quedan entradas de prueba para los permisos de MAP, BAD, SYS, la instrucción de STATE y de IMM, OP de IMM, F3, ALT, direcciones de RF y WD. La ROM, el decodificador y el retorno de escritura desde memoria todavía deben conectarse a esta placa. La prueba de STORE observa la habilitación. La escritura de bytes en RAM se comprueba en la [ficha 15](../../fichas/15-LANE.md).

## Medición

Con [el mismo ensayo](ensayo.schem) de 136 × 14 × 81 se midieron 143 flancos por variante y motor. Se comprobaron las cargas antes de cada flanco, los pines cada tick durante 90 ticks y el estado tras bajar CLK. Las diez clases válidas retiraron una vez cada una. Se cubrieron las siete causas, retención, RESET en todas las fases y prioridad de alineación. Ningún caso de entrada en HALT generó pulsos de STORE, RF_WE ni RETIRE.

| Matriz | Caja de CTRL | Bloques | Máximo subida / bajada | Ticks con PH intermedia | Ticks de habilitaciones solapadas |
|---|---|---:|---:|---:|---:|
| Inversa | 135 × 14 × 79 | 10.793 | 42 / 42 | 42 | 40 |
| Directa | 135 × 14 × 79 | 10.325 | 42 / 42 | 42 | 40 |
| Directa compensada | 135 × 14 × 79 | 10.325 | 42 / 42 | 0 | 0 |

La compensación ajusta cuatro repetidores existentes. Desde la excitación del pin CLK, HALT y CAUSE se estabilizaron en 12 ticks, FETCH_EN, EXEC_EN, RETIRE y STORE en 41, PH y RF_WE en 42. Las mediciones son en los pines, antes del retardo de apagado de las lámparas. Los resultados de [normal](tiempos_normal.json) y [Redpiler](tiempos_redpiler.json) coinciden.

En cada motor, la [prueba de placa](probar_placa.py) completó 92 flancos con 17 retiradas, incluidos los saltos de preparación. Se comprobó el PC tras cada falta, la prioridad de RESET durante STORE y LOAD y la conservación de x31. Durante los pasos inhibidos se observaron las tres señales de escritura y la entrada de RF cada tick. En el panel se midieron seis STEP y trece flancos en RUN. El primer CLK aparece al tick 17 y llega simultáneamente a RF, STATE y CTRL al tick 42. El período sigue en 768 ticks, con 384 en alto. En una copia de la parcela guardada se repitieron la marcha, el salto, BAD, la retención y RESET.

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/CTRL
tmp=$(mktemp -d)
python3 "$dir/generar.py"
python3 "$dir/generar.py" --destino "$tmp/directa" --sin-compensar
python3 "$dir/generar.py" --destino "$tmp/inversa" --inverso
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  for carpeta in "$dir" "$tmp/directa" "$tmp/inversa"; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$carpeta"
  done
  python3 "$dir/probar_placa.py" "$motor" "$modo" integracion
  python3 "$dir/probar_placa.py" "$motor" "$modo" laboratorio
done
"$motor" "$dir/laboratorio.schem" parcela "$tmp/p11,0" 4 8 4 </dev/null
```
