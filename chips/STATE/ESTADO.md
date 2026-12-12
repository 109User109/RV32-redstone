# 12 · STATE, revisión 1

El módulo naranja guarda PC, IR, TMP, NEXT y SD. Funciona en Minecraft Java 1.20.4 con MCHPRS 0.5.2. El [montaje](integracion.schem) incluye RF, IMM y EX revisión 2, con PC realimentado. Las fases se seleccionan a mano.

## Prueba en el mundo

En `127.0.0.1:25565`, usá **`/tp 2846 21 106`** y mirá al sur (+Z). Los mandos están en Y=21, Z=110. De oeste a este son EXEC_EN (X=2838, amarillo), RESET (2842, rojo), RETIRE (2846, celeste) y CLK (2850, verde). Acercate al borde sur de la plataforma para ver las lámparas de TMP en Y=17 y NEXT en Y=25. El bit 0 de ambas está en X=2836, Z=122. Cada bit siguiente suma 4 en X.

El panel arranca con PC=0 y JAL +12. Para dar un pulso, seleccioná el mando con CLK bajo, esperá un segundo, subí CLK un segundo, bajalo y apagá el mando. Después de RETIRE o RESET dejá pasar 10 segundos antes del siguiente EXEC_EN. Son esperas cómodas de demostración a 100 ticks de redstone por segundo.

| Pulso | PC | TMP | NEXT |
|---|---:|---:|---:|
| EXEC_EN | 0 | 4 | 12 |
| RETIRE | 12 | 4 | 12 |
| EXEC_EN | 12 | 16 | 24 |
| RETIRE | 24 | 16 | 24 |
| RESET junto con RETIRE | 0 | 16 | 24 |

Los valores son decimales. En la primera captura se encienden TMP[2], NEXT[2] y NEXT[3]. Las tres intersecciones de los mandos se ven desde **`/tp 2976 24 143`** mirando hacia abajo. El repetidor inferior inyecta en el soporte del superior. CLK pasa por encima de RETIRE y RESET, y RETIRE también pasa sobre RESET. Cada cruce ocupa un solo bloque de desnivel. Los buses largos usan vías paralelas para evitar pagar un tick por cada intersección.

## Interfaz e integración

La [pieza integrable](STATE.schem) mide **148 × 36 × 49** con soportes, ocupa 13.716 bloques y tiene una huella de 7.252. El origen es (0,0,0) y el paso con aire es (149,37,50). El [ensayo](ensayo.schem) con mandos y lámparas mide 148 × 36 × 50 y ocupa 14.110 bloques. [Pines y coordenadas de los tres montajes](pines.json).

Los repetidores de entrada miran al sur para recibir datos que viajan al norte. Las salidas TMP, NEXT, SD e IR entregan al norte. PC entrega al sur. Para el bit i, x=2+4i, salvo B y SD, donde el orden de oeste a este es 16,0,17,1,…,31,15.

| Señal | Coordenadas locales |
|---|---|
| Y, NPC | (x,9,48), (x,17,48) |
| B, IR_IN | (x,25,44), (x,33,41) |
| TMP, NEXT, SD, IR | (x,h,24) con h=9,17,25,33 |
| PC | (x,1,48) |
| CLK, RESET | (132,7,42), (144,7,42) |
| RETIRE, EXEC_EN, FETCH_EN | (138,h,42) con h=7,11,35 |

NEXT alimenta el retorno a PC a través del bloque en Z=23. Para observarlo se usa una lámpara en lugar de ese bloque. Conservar el camino al repetidor en Z=22. Con RESET activo se bloquean las capturas de IR, TMP, NEXT y SD. PC recibe cero y queda habilitado para el siguiente flanco.

STATE se coloca sin giro en (270,0,95) respecto de EX. El extremo de mandos llega a X=417 en el hueco al sur del incrementador. El laboratorio completo tiene origen mundial (2564,8,4) en la parcela (5,0). La derivación cian toma B en bloques excitados por RF y aísla las dos salidas con repetidores. El orden alternado permite llevar las 32 vías en un solo plano a Y=41 sin cruzarlas. Las 32 bajadas y los adaptadores suman 23.232 bloques netos. Y, NPC y PC encajan directamente. El conjunto mide **495 × 97 × 505**, con 803.686 bloques en el ensayo integrado y 805.811 en el laboratorio.

## Pruebas y reloj

Se ensayaron las mismas cargas y patrones con dos distribuciones de reloj de igual tamaño. Ambas ocupan 13.716 bloques. La compensación ajusta el retardo de los repetidores ya presentes. Se midieron los primeros y últimos cambios de bit desde CLK en la entrada, en ticks de redstone. Los intervalos fueron iguales en subida y bajada.

| Distribución | Llegada a los detectores | TMP | NEXT | SD | IR | PC externo |
|---|---|---|---|---|---|---|
| Sin compensar | 9–21 | 14–22 | 18–26 | 22–30 | 26–34 | 21–29 |
| Compensada, elegida | 21 en los cinco | 26–34 | 26–34 | 26–34 | 26–34 | 33–41 |

La compensación elimina 12 ticks de diferencia entre detectores. Dentro de cada palabra aún hay 8 ticks de diferencia entre los extremos. Para CLOCK, mantener estables datos y habilitaciones al menos 24 ticks antes y 24 después del flanco en la entrada de STATE. Es la menor ventana probada en esta serie. Agregar el tiempo de los cables externos y medir con el reloj instalado.

- Cada variante pasó 128 ciclos por ventana de preparación y retención (64/64, 32/32 y 24/24) en normal y Redpiler. Se leyeron los 160 bits y las cargas antes de la captura, con CLK alto tras cambiar las entradas y después de bajarlo. Incluye dos patrones consecutivos, habilitaciones independientes, RESET simultáneo, un uno móvil y palabras aleatorias.
- En el montaje se probaron siete secuencias de FETCH, EXEC y COMMIT con JAL, dirección de STORE y sumas. Se cambiaron los operandos antes de retirar y se comprobó la retención. Un barrido adicional escribió un uno móvil en x7 y leyó cada bit en RF.B, EX.B, STATE.B y SD. Ambos motores pasaron también la secuencia de siete pulsos del panel. Se repitió sobre una copia en memoria de la parcela guardada, a 100 ticks por segundo y sin eventos pendientes al cargar.
- RF usa un reloj separado para la precarga. IR_IN e IR de IMM, las selecciones y los controles de EX se manejan desde palancas. Falta conectar IR a DEC e IMM, la escritura de vuelta a RF, CLOCK y CTRL para automatizar las fases.

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/STATE
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
python3 "$dir/verificar.py" "$motor"
otra=$(mktemp -d)
python3 "$dir/generar.py" --sin-compensar --destino "$otra"
python3 "$dir/verificar.py" "$motor" "$otra"
for modo in normal redpiler; do
  python3 "$dir/probar_montaje.py" "$motor" "$modo"
  python3 "$dir/probar_panel.py" "$motor" "$modo"
done
"$motor" "$dir/laboratorio.schem" parcela "$otra/p5,0" 4 8 4 </dev/null
```

El último comando produce una copia independiente con el circuito estabilizado. Para la siguiente ficha, [CLOCK](../../fichas/13-CLOCK.md), medir 20 pasos manuales y comparar en continuo una carga cercana con otra lejana. Usar las cinco llegadas de CLK de esta pieza como referencia.
