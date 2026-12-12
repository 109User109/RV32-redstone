# 13 · CLOCK, revisión 1

El reloj violeta entrega un flanco por acción de STEP en reposo o un tren de pulsos con RUN. El período de la placa es de **768 ticks de redstone**. CLK llega al mismo tiempo a RF y a STATE. Se verificó en MCHPRS 0.5.2 normal y Redpiler para Minecraft Java 1.20.4.

## Probarlo en el servidor

Entrá a `127.0.0.1:25565` y usá **`/tp 4392 21 107`**. Mirá hacia el este y abajo. El botón de piedra STEP está en (4394,21,109) y la palanca RUN en (4394,21,105). La lámpara en (4386,21,110) indica el nivel de CLK. La parcela (8,0) con EX revisión 3 arranca con ambos mandos apagados.

1. Pulsá STEP una vez. Al sur, en Z=122, se encienden TMP[2], NEXT[2] y NEXT[3]. El bit 0 está en X=4372 y los siguientes suman 4 en X. TMP está en Y=17 y NEXT en Y=25.
2. Esperá **8 segundos** antes de volver a pulsar. La lámpara se apaga a mitad del ciclo. Durante la segunda mitad el reloj se está rearmando. Las pulsaciones durante el ciclo pueden perderse.
3. Encendé RUN para repetir y apagalo para detener la serie. Un pulso que ya empezó se completa. La frecuencia nominal con la parcela a 100 ticks por segundo es un flanco cada 7,68 segundos.

El panel usa JAL +12 y deja EXEC_EN y RETIRE activos a la vez para comprobar que PC toma el **NEXT anterior**. Por eso las lámparas avanzan cada dos pulsos. Los valores esperados son decimales.

| Flanco | PC | TMP | NEXT |
|---|---:|---:|---:|
| 1 | 0 | 4 | 12 |
| 2 | 12 | 4 | 12 |
| 3 | 12 | 16 | 24 |
| 4 | 24 | 16 | 24 |

Para seleccionar las fases a mano, usá EXEC_EN, RESET y RETIRE en X=4374, 4378 y 4382 respectivamente, Y=21 y Z=110. Mantené una selección estable antes de STEP. El control automático de las fases queda para CTRL.

**Demostración rápida** en `/tp 3700 11 127`, mirando al este. RUN está en (3703,11,125) y STEP en (3703,11,129). Esta parcela (7,0) tiene dos contadores Johnson de 12 bits con 24 estados y período de 80 ticks, unos 0,8 segundos. Las dos filas de lámparas empiezan en (3741,9,118) y (3933,9,118). Los bits se van encendiendo y después apagando en orden. Esta frecuencia es para el ensayo de los contadores.

## Construcción y ajuste

[Generador](generar.py) · [Pieza integrable](CLOCK.schem) · [Pines y retardos](pines.json) · [Panel de la placa](laboratorio.schem) · [Contadores rápidos](demo.schem)

Origen local (0,0,0), caja **25 × 2 × 16** con soportes, huella 400, 287 bloques y paso con aire (26,3,17). El ensayo simple con botón de piedra, palanca y lámpara mide 26 × 2 × 17 y ocupa 292 bloques.

| Pin | XYZ local | Conexión |
|---|---|---|
| RUN | (0,1,3) | Entrada oeste activa en alto |
| STEP | (0,1,7) | Entrada oeste por flanco ascendente |
| CLK | (9,1,0) | Salida al norte, flanco ascendente |

Un comparador resta una copia retardada de STEP y limita el pedido al comienzo de la pulsación. RUN mantiene el pedido. Una realimentación corta sostiene el pulso y otra, con 103 repetidores, lo corta y da tiempo al rearme. La primera subida sale 10 ticks después de la acción desde reposo. El alto y el bajo duran 384 ticks cada uno.

El semiperíodo es un tick más la suma de los retardos de la lista `ajustes_xyz_ticks`. Con RUN apagado y el ciclo terminado, cada incremento de un tick en un repetidor de la lista suma dos al período. Por ejemplo, en el laboratorio el repetidor local (7,1,4) está en (3378,21,106). Si pasa de 3 a 4, el período pasa de 768 a 770. Para cambios mayores se puede generar otra pieza con `--semi`. Verificar el margen con las cargas y el tamaño de la nueva pieza antes de cambiar la placa.

La [placa de prueba](integracion.schem) empieza en (4100,8,4) en el laboratorio. CLOCK se traslada a (295,12,98) sin giro. Los cables de reloj se dividen antes de los controles. La rama norte usa tres puentes de un bloque de desnivel sobre RETIRE, RESET y EXEC_EN. La otra añade siete ticks de compensación hacia STATE. Ambas llegan 25 ticks después de CLK, al repetidor de RF en (124,5,8) y al de STATE en (402,7,137), relativos a la placa. La caja mide 455 × 49 × 496. El ensayo integrado tiene 548.822 bloques y el laboratorio 548.869, 858 más que el de STATE.

## Comparación con la misma carga

Cada [contador](contadores.py) realimenta un REG de doce bits con el último bit invertido. El estado lo mantiene el circuito. El programa de prueba compara la palabra física con la secuencia prevista. Los detectores de CLK están separados 192 bloques. Ambos montajes miden 272 × 6 × 38 con huella 10.336 y 2.881 bloques. La compensación cambia cuatro retardos sin añadir bloques.

| Distribución | Subida y bajada cerca, desde CLK | Subida y bajada lejos | Diferencia | Pulso alto | Menor período simétrico aprobado |
|---|---:|---:|---:|---:|---:|
| [Directa](directo.schem) | 9 | 21 | 12 | 384 | 24 |
| [Compensada](par.schem) | 21 | 21 | 0 | 384 | 24 |

- [Ensayo y mediciones](mediciones.json). Se comprobaron 48 capturas por período en 17 períodos de 16 a 800 ticks por distribución y motor. Los contadores repitieron estados a 16, 18, 20 y 22. Desde 24 pasaron todos los períodos probados. En las dos distribuciones a 768 y en la demostración a 80 se midió cada tick durante 20 STEP y 48 capturas en RUN. También se probaron 34 maniobras de cambio de RUN con y sin STEP, la entrada sostenida y la parada sin pulsos dobles.
- [Integración](probar_placa.py). En ambos motores se observaron 20 pulsos manuales y 24 continuos en JAL, con lectura de CLK, RF y STATE en cada tick. Se repitieron siete secuencias de FETCH, EXEC y COMMIT con mandos separados, incluyendo RESET al retirar. Se comprobaron 11 escrituras en x31 mientras STATE capturaba el dato anterior. Se repitieron los ensayos de las dos demostraciones sobre copias en memoria de las parcelas guardadas.
- [Medición con escritura de RF](medir.py). En SLTU, Y se estabilizó a los 412 ticks del flanco en RF. En BEQ +2, NPC tardó 408. Se midieron ambos sentidos en los pines de entrada de STATE. Con 24 ticks de preparación, los márgenes observados son **332 y 336 ticks**. [Motor normal](tiempos_normal.json) · [Redpiler](tiempos_redpiler.json). Este presupuesto todavía debe incluir los recorridos que se agreguen con CTRL, memorias y periféricos.

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/CLOCK
python3 "$dir/generar.py"
python3 "$dir/montar.py"
python3 "$dir/demo.py"
python3 "$dir/verificar.py" "$motor"
for modo in normal redpiler; do
  for prueba in integracion laboratorio fases; do
    python3 "$dir/probar_placa.py" "$motor" "$modo" "$prueba"
  done
  python3 "$dir/medir.py" "$motor" "$modo"
done
tmp=$(mktemp -d)
"$motor" "$dir/laboratorio.schem" parcela "$tmp/p8,0" 4 8 4 </dev/null
"$motor" "$dir/demo.schem" parcela "$tmp/p7,0" 110 8 100 </dev/null
```

El siguiente módulo es [CTRL](../../fichas/14-CTRL.md). Partir de la placa de prueba con los mandos apagados. Incorporar una rama de CLK para CTRL, medir el desfase y comprobar que RESET bloquea STORE y RF_WE. Validar una sola retirada por secuencia FETCH, EXEC y COMMIT.
