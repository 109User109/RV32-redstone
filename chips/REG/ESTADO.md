# REG · registro habilitado de 32 bits · revisión 1

**El chip guarda los 32 bits en el flanco ascendente cuando EN está encendido.** Con EN apagado conserva la palabra. Q está disponible para lectura continua. La pieza integrada mide **30 × 16 × 6 bloques**. Con dos copias en cascada y un reloj compartido, los 32 bits de cada Q se asientan a los **6 ticks de redstone**, tanto al subir como al bajar.

## Probarlo en el mundo

Minecraft Java 1.20.4, MCHPRS v0.5.2, conexión local `127.0.0.1:25565`. Usá `/tp 249 12 140` para llegar al frente del montaje, en el plot (0,0). Hay cuatro carteles frente a los registros. La entrada de datos mira al norte. Los bits se cuentan de oeste a este, ocho por piso, empezando abajo por el bit 0.

| Control o lectura en el mundo | XYZ |
|---|---|
| Primera palanca de datos D[0] | (235,9,145) |
| Habilitación del registro A | (247,11,145) |
| Habilitación del registro B | (247,11,153) |
| Palanca del reloj común | (251,9,152) |
| Primera lámpara de A | (235,9,152) |
| Primera lámpara de B | (235,9,160) |

Con ambas habilitaciones encendidas y el reloj abajo, levantá D[0]. Al subir el reloj, se enciende la primera lámpara de A. Bajá el reloj, apagá D[0] y volvé a subirlo. A se apaga y B se enciende porque B recibió el valor anterior de A. Cada captura necesita una nueva subida del reloj.

## Circuito e interfaz

El comparador recibe CLK por atrás y una copia del mismo reloj retardada por un costado. En la subida produce un pulso breve. La otra entrada lateral, alimentada por la inversión de EN, inhibe ese pulso cuando EN vale cero. El pulso sube por una escalera de vidrio en el centro y se distribuye hacia los dos lados de cada piso. Las antorchas y los repetidores laterales desbloquean momentáneamente el repetidor que guarda cada bit. Un camino de datos retardado antes de ese repetidor permite que las dos copias capturen en el mismo flanco y que B reciba la palabra anterior de A.

`REG.schem` es la pieza integrable Sponge v2, con sus soportes. `cascada.schem` contiene dos piezas completas, palancas, lámparas, distribución de reloj y un repetidor de enlace por bit. `pines.json` enumera los puertos por índice lógico y las coordenadas de prueba. El origen local es la esquina mínima (0,0,0).

| Pin de REG | Coordenadas locales (X,Y,Z) | Conexión |
|---|---|---|
| D[i] | (x, y, 0) | Entrada por la cara norte |
| Q[i] | (x, y, 5) | Salida por la cara sur |
| CLK | (14, 3, 0) | Entrada por la cara norte |
| EN | (12, 3, 0) | Entrada por la cara norte |

Para el bit i, **y = 1 + 4 × ⌊i/8⌋**. El resto de dividir i por 8 elige **x** en la lista **0, 3, 6, 9, 18, 21, 24, 27**. Cada XYZ identifica el repetidor. El cable externo empieza en el bloque vecino de la cara indicada.

En la cascada, los orígenes locales de A y B son (0,0,1) y (0,0,9), ambos sin rotación. El origen mundial del montaje es (235,8,145). CLK llega a las dos copias; ENA y ENB son independientes. Cada Q[i] de A excita una lámpara y un repetidor que alimenta D[i] de B. Cada Q[i] de B excita su lámpara. El paso de integración medido es **8 en Z**. Para reservar otras copias independientes con un bloque de aire, los pasos geométricos son **31 en X, 17 en Y y 7 en Z**. El paso entre bits dentro de un grupo es 3 en X y entre pisos es 4 en Y.

## Comparación medida

Las tres variantes se generaron como esquemas completos con la misma carga y los mismos vectores. La huella es X × Z. El conteo de bloques incluye soportes, mandos, enlaces y lámparas en la pareja. Se midió desde el cambio en la palanca común hasta Q, leyendo cada bit en cada tick.

| Pisos × bits | REG X × Y × Z | Huella REG | Bloques REG | Pareja X × Y × Z | Huella pareja | Bloques pareja | Última subida / bajada en Q | Desfase máximo entre bits | Menor período simétrico aprobado |
|---|---|---:|---:|---|---:|---:|---|---:|---:|
| 1 × 32 | 102 × 4 × 6 | 612 | 765 | 102 × 4 × 16 | 1.632 | 1.816 | 9 / 9 | 3 | 12 |
| 2 × 16 | 54 × 8 × 6 | 324 | 779 | 54 × 8 × 16 | 864 | 1.844 | 7 / 7 | 1 | 10 |
| **4 × 8** | **30 × 16 × 6** | **180** | **807** | **30 × 16 × 16** | **480** | **1.900** | **6 / 6** | **0** | **8** |

El plegado elegido ahorra **70,6 % de superficie** frente a la fila plana. Usa 42 bloques más por registro y necesita 16 bloques de altura. Los 286 bloques que agrega la pareja por encima de las dos piezas incluyen el cableado y los controles de prueba.

**Margen de reloj para esta carga.** El período de 8 ticks corresponde a 4 altos y 4 bajos. Los semiperíodos ensayados fueron de 2 a 12 ticks. Los dos motores aprobaron desde 4 en la pieza elegida, incluyendo un tren de 128 capturas con palabras y habilitaciones independientes. En una prueba separada alrededor del flanco, tanto D como EN pasaron con una ventana de **3 ticks de preparación y 2 de retención**. Los barridos individuales con el otro margen fijado en 16 pasaron desde 1 tick de preparación y 0 de retención. Para una ruta nueva se debe incluir el tiempo de los cables externos. En el montaje elegido Q[0] y Q[31] alcanzaron el valor final a los 6 ticks. Las lámparas se encendieron a los 6 y terminaron de apagarse a los 8.

## Evidencia y reproducción

- MCHPRS normal y Redpiler cargaron el Sponge de cada variante. Se comprobaron 0xAAAAAAAA, 0x55555555, un uno móvil por los 32 bits, palabras pseudoaleatorias, habilitaciones independientes, cambios de entrada con CLK detenido y cambios de D y EN mientras CLK permanecía alto.
- Se verificaron los dos registros después de cada subida y cada bajada durante **100 pulsos con EN apagado**, variando los datos.
- En el servidor en vivo, un cliente leyó las 64 lámparas. La primera captura dio A=AAAAAAAA y B=00000000. La segunda dio A=55555555 y B=AAAAAAAA. Se dejaron A y B en cero, CLK bajo y ambas habilitaciones encendidas.
- El generador permite anchos de 1 a 32 bits. Se ejecutó la prueba funcional con Redpiler para cada uno de esos 32 anchos.

Desde esta carpeta, con Python 3 y el motor de pruebas del proyecto:

```sh
python3 generar.py --destino /tmp/reg32
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 verificar.py "$motor" /tmp/reg32 --modo normal
python3 verificar.py "$motor" /tmp/reg32 --modo redpiler
```

Para repetir la comparación, generar con `--pisos 1`, `2` o `4` en directorios distintos. Para una palabra más pequeña, agregar por ejemplo `--ancho 8`. Usar el archivo de pines de la geometría generada.
