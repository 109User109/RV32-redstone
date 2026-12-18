# 22 · DEBUG y primer programa desde ROM

**Java 1.20.4 con MCHPRS 0.5.2.** Desde la raíz ejecutá `chips/ROM256/servidor/iniciar.sh`, entrá en `127.0.0.1:25565` y usá **`/tp 11562.5 17 6.5`**. Mirá al sur y hacia abajo. La [parcela 22](../ROM256/servidor/world/plots/p22,0) arranca con el reloj detenido y las dos palancas apagadas.

## Cinco pasos para ver el diagnóstico

Pulsá el botón central STEP. Dejá **ocho segundos entre pulsos** a los 100 ticks/s configurados. Con carga alta esperá a que se estabilice el panel. A la izquierda está RESET y a la derecha RUN. Las luces amarillas muestran PH, RETIRE, HALT y CAUSE. Los índices crecen hacia +X, a la izquierda mirando al sur. La franja cian agrupa el PC en nibbles. Al tercer paso se enciende PC[2] en (11548,25,9).

| Pulsos | PH[1:0] | Qué ocurrió | PC | x1 | RETIRE | HALT | CAUSE |
|---:|:---:|---|---:|---:|---:|---:|---:|
| 0 | 00 | Listo para FETCH | 0 | 0 | 0 | 0 | 0 |
| 1 | 01 | IR recibió ADDI x1,x0,42 | 0 | 0 | 0 | 0 | 0 |
| 2 | 10 | TMP vale 42 y NEXT vale 4 | 0 | 0 | 1 | 0 | 0 |
| 3 | 00 | COMMIT escribió x1 | 4 | 42 | 0 | 0 | 0 |
| 4 | 01 | IR recibió EBREAK | 4 | 42 | 0 | 0 | 0 |
| 5 | 11 | Parada en EBREAK | 4 | 42 | 0 | 1 | 3 |

Para repetirlo, apagá RUN y dejá terminar el ciclo. Activá RESET, esperá dos segundos, pulsá STEP una vez y esperá ocho segundos antes de bajar RESET. Vuelven PC y PH a cero, se borran HALT y CAUSE y x1 conserva 42. También podés arrancar con RUN. Apagalo al ver HALT para detener el oscilador.

La tabla describe la primera ejecución. x1 se comprueba en sus 32 repetidores de almacenamiento y en la salida B de RF cuando IR contiene EBREAK. En el mundo están en (11381−5·k,29+12·g,31), con g = i div 16 y k = i mod 16 para el bit i de x1. El panel muestra el PC completo. Para ubicar las sondas internas usá [pines.json](pines.json).

## Pieza y coste

[DEBUG.schem](DEBUG.schem) tiene origen local mínimo (0,0,0) y paso con un bloque de aire (129,13,10). Cada pin es un repetidor en Z=8. El vecino se conecta en Z=9. PC entra en X=1+4i, Y=9. En Y=5 entran PH[0], PH[1], RETIRE, HALT y CAUSE[0..3] en X=8,10,…,22. RUN, STEP y RESET salen por +Z en Y=1 y X=19,23,27. Todos los buses van de menor a mayor peso. El [ensayo](ensayo.schem) añade palancas por detrás y una lámpara por mando.

| Variante | Caja XYZ | Huella | Ocupados | Con cargas | Subida / bajada |
|---|---|---:|---:|---:|---:|
| Un repetidor por línea | 128 × 12 × 9 | 1.152 | 2.125 | 2.208 | 1 / 3 ticks |
| Dos repetidores | 128 × 12 × 9 | 1.152 | 2.125 | 2.208 | 2 / 4 ticks |

Se ensayó cada línea de forma independiente y después todas juntas, con las mismas lámparas. Los tiempos incluyen el apagado de la lámpara. Se eligió una etapa porque ahorra un tick en ambos sentidos a igual volumen. El banco cargado mide 128 × 12 × 10. El [laboratorio](laboratorio.schem) mide **455 × 106 × 504**, ocupa 790.953 bloques y tiene una huella de 229.320. Añadir DEBUG y conectar sus señales cuesta 5.489 bloques netos, de los cuales 3.364 corresponden a los enlaces y cambios de mandos. Esta diferencia se mide sobre la placa con ROM, DEC y el retorno de escritura ya colocados.

## Cómo se conectó la placa

El laboratorio tiene origen mundial (11268,8,4). El [generador](generar.py) parte de [CTRL con CLOCK, STATE, RF, IMM y EX](../CTRL/integracion.schem) sin giro, desplazado (0,20,8). El panel se coloca en (271,8,0). Las siguientes coordenadas son locales del laboratorio.

- ROM256 se construye con 32 filas por piso, ocho pisos y salidas a paso cuatro. La transformación de la pieza es (237+z,72+y,176+x). Recibe PC[9:2] y entrega los 32 bits a STATE.IR_IN. El contenido por defecto es [diagnostico.bin](../../pruebas/diagnostico.bin).
- DEC se coloca en (163−z,64+y,138−x). Las 32 pistas de IR circulan por Y=53 y se bifurcan hacia IMM y DEC. DEC alimenta RD, RS1 y RS2 de RF, las funciones de EX, OP de IMM, CTRL y EX, y SYS y BAD de CTRL. La rampa de FETCH_EN pasa por fuera de IR. Los retornos de CLK y RF_WE se desplazaron cinco bloques hacia el norte para dejar libre la entrada de RF.
- Los 32 bits de TMP vuelven a RF.WD por Y=5 y Y=1. Las pistas perpendiculares están separadas por cuatro bloques de altura. PC, indicadores y mandos usan Y=17, 13 y 9. Los cruces no necesitan elevar todos los buses por encima de los chips.
- Pendiente de integrar MAP, LANE, RAM, VIDEO y PAD. FETCH_OK está fijo en uno, ALIGN_ERR y MAP_ERR en cero. La ROM repite direcciones cada 1 KiB. Este montaje es para programas sin accesos de datos dentro de esa ROM. Para LOAD falta seleccionar LANE.LD en lugar de TMP en RF.WD.

## Verificación reproducible

MCHPRS normal y Redpiler dieron los mismos resultados. [verificar.py](verificar.py) observó 14 flancos por motor y otros 14 al abrir una copia de la parcela. Se hicieron dos pasadas, manual y continua, con un flanco adicional en HALT y otro de RESET en cada una. El primer CLK apareció al tick 37 desde STEP y al 39 desde RUN. RF, CTRL y STATE lo recibieron juntos 25 ticks después. El período de RUN fue 768 ticks con 384 en alto. Se verificó el estado de las tres entradas de reloj en cada tick de cada período.

[enlaces.py](enlaces.py) separa las fuentes PC, IR y TMP en una copia temporal, con el reloj parado. Sus 70 casos por motor recorren los bits del PC, las ocho entradas de dirección, la ROM de prueba, IR_IN, ambas ramas de IR, los campos de registros y función, OP y el retorno WD. [programa.py](programa.py) carga otra ROM temporal y solo acciona RUN. En 23 flancos se ejecutaron dos ADDI, SUB, SLLI, ADD, BEQ y JAL con dos palabras ilegales salteadas. EBREAK detuvo la ejecución en PC=36 con CAUSE=3. Los registros x1 a x6 quedaron en 42, 41, 1, 32, 33 y 32.

Desde la raíz del repositorio, con el servidor apagado, se puede repetir todo sin escribir en el mundo.

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/DEBUG
tmp=$(mktemp -d)
python3 "$dir/generar.py"
python3 "$dir/generar.py" --solo-panel --doble --destino "$tmp/doble"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo" "$tmp/doble"
done
python3 "$dir/enlaces.py" "$motor" normal redpiler
python3 "$dir/programa.py" "$motor" normal redpiler
"$motor" "$dir/laboratorio.schem" parcela "$tmp/p22,0" 4 8 4 </dev/null
python3 "$dir/verificar.py" "$motor" lectura "$tmp/p22,0"
python3 pruebas/logica.py
```

Para probar otra ROM de hasta 1 KiB usá `generar.py --programa archivo.bin --destino otra_carpeta`. El siguiente paso es sustituir los permisos fijos por MAP, conectar un banco de RAM64 y probar STORE seguido de LOAD y RESET durante COMMIT con el reloj común.
