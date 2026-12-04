# MUX · selector de palabras · revisión 1

**MUX32 elige una de dos palabras de 32 bits.** Con S bajo sale A. Con S alto sale B. MUX16 aplica la misma regla a palabras de 16 bits para vídeo. La selección es combinacional y se puede cambiar con el circuito en marcha.

Los soportes y los bloques que transmiten señal son de **hormigón cian**. Las escaleras de polvo usan vidrio para dejar subir la señal. Las piezas y los montajes están en Sponge v2, para Minecraft Java 1.20.4 y MCHPRS 0.5.2.

## Probar en el servidor

Entrá en `127.0.0.1:25565`. En el plot (0,0), usá **`/tp 232 10 178`** para llegar al árbol de 32 bits. Está al este de los carteles, junto al registro. Un segundo montaje permite probar el MUX16 aislado en **`/tp 264 10 171`**.

| Selector | Posición mundial | Efecto |
|---|---|---|
| S0 | (235,15,178) | Elige la primera o la segunda palabra de cada pareja |
| S1 | (238,13,180) | Elige la pareja inferior o superior en el orden de entradas |
| S del MUX16 | (266,13,174) | Elige entre A y B |

| S1 | S0 | Entrada del árbol | Patrón precargado |
|---:|---:|---|---|
| 0 | 0 | I0 | 00000000 |
| 0 | 1 | I1 | FFFFFFFF |
| 1 | 0 | I2 | AAAAAAAA |
| 1 | 1 | I3 | 55555555 |

Cada palabra tiene su propia fila de palancas por piso. Las lámparas del árbol empiezan en (244,9,181), con ocho bits por piso. El servidor quedó con S1=1 y S0=0. El montaje de vídeo quedó con A=AAAA, B=5555 y S=0.

## Funcionamiento y conexiones

Cada bit usa dos comparadores en modo resta. La rama descartada recibe fuerza 15 por un costado, suficiente para llevar su salida a cero con cualquier dato. La rama elegida recibe cero por ese costado y entrega el dato al bloque de hormigón común. Un repetidor convierte el resultado en una salida digital de fuerza completa. Cada par de bits vecinos comparte las señales laterales. El selector sube por una escalera central de vidrio y se distribuye en dos líneas por piso.

`MUX32.schem` y `video16/MUX16.schem` son las piezas integrables. Cada directorio contiene también `ensayo.schem` con las dos entradas y las lámparas, `arbol4.schem` con tres piezas conectadas y `pines.json` con todas las coordenadas. El origen local es la esquina mínima (0,0,0). +X es este y +Z es sur.

| Pin en la geometría elegida | XYZ local | Cara de conexión |
|---|---|---|
| A[i] | (x, h+3, 0) | Norte, hacia −Z |
| B[i] | (x, h+3, 2) | Sur, hacia +Z |
| Y[i] | (x, h+1, 2) | Sur, hacia +Z |
| S | (0,5,3) | Oeste, hacia −X |

Para ambos anchos, **x = 5 + 2 × (i módulo 8)** y **h = 6 × ⌊i/8⌋**. Las coordenadas apuntan al componente: un comparador en A y B, un repetidor en S e Y. El primer bloque de cable se coloca en la posición adyacente por la cara indicada. B e Y están en la misma cara, a dos alturas distintas.

El árbol conecta Y[i] de la primera hoja con A[i] de la raíz, y Y[i] de la segunda hoja con B[i]. S0 llega a las dos hojas y S1 llega a la raíz. Los 64 enlaces del árbol de 32 bits incluyen restauración antes de los comparadores de la raíz. La primera hoja se pega en (4,2,1), la segunda en (4,2,16) con Z reflejado y la raíz en (4,0,7), en coordenadas locales del árbol. Su origen mundial es (235,8,170). El origen del banco aislado de vídeo es (266,8,170). Para reservar cajas independientes con un bloque de aire, el paso geométrico X/Y/Z del chip es 21/25/6 para MUX32 y 21/13/6 para MUX16.

## Espacio y rendimiento

Todas las variantes se generaron y se midieron con la misma carga, un repetidor de observación y una lámpara por bit. La caja incluye soportes, huecos y adaptadores. La huella es X × Z. Los retardos están medidos en ticks de redstone desde el cambio de palanca hasta el pin Y. Las columnas de tiempo indican **cambio de dato activo / cambio de selección**.

| Bits y pisos | Chip X × Y × Z | Huella | Ocupados | Retardo chip | Árbol X × Y × Z | Huella | Ocupados | Retardo árbol |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 32, 1 | 68 × 6 × 4 | 272 | 646 | 2 / 10 | 72 × 8 × 18 | 1.296 | 2.740 | 5 / 13 |
| 32, 2 | 36 × 12 × 5 | 180 | 660 | 2 / 8 | 40 × 14 × 18 | 720 | 2.782 | 5 / 11 |
| **32, 4** | **20 × 24 × 5** | **100** | **692** | **2 / 8** | **24 × 26 × 18** | **432** | **2.878** | **5 / 11** |
| 16, 1 | 36 × 6 × 4 | 144 | 326 | 2 / 8 | 40 × 8 × 18 | 720 | 1.396 | 5 / 11 |
| **16, 2** | **20 × 12 × 5** | **100** | **340** | **2 / 7** | **24 × 14 × 18** | **432** | **1.438** | **5 / 10** |
| 16, 4 | 12 × 24 × 5 | 60 | 372 | 2 / 8 | 16 × 26 × 18 | 288 | 1.534 | 5 / 11 |

Para 32 bits elegí cuatro pisos. El árbol ocupa dos tercios menos de superficie que la fila plana, usa 138 bloques más y reduce de 13 a 11 ticks el peor cambio de selección. De sus 2.878 bloques, 802 corresponden a cableado, mandos y observación adicionales a las tres piezas. Para vídeo elegí dos pisos por su menor retardo de selección.

**Salida más lejana.** En MUX32, Y[31] sube y baja en 2 ticks al cambiar el dato seleccionado y hasta en 8 al cambiar S. En el árbol los máximos para ambos flancos son 5 y 11 ticks. El desfase máximo entre bits es cero para datos y un tick para selección. La lámpara más tardía del árbol se enciende en hasta 12 ticks y termina de apagarse en hasta 14. En MUX16, Y[15] y los demás bits se asientan juntos, en 2 ticks para datos y hasta 7 para selección.

## Verificación

El verificador carga los bloques del Sponge en el motor de MCHPRS v0.5.2. Para cada uno de los seis diseños se ejecutó en modo normal y con Redpiler. Ambos motores coincidieron en las lecturas y en los tiempos.

- Se probaron cero, todos unos, los dos patrones alternados, un uno móvil y palabras pseudoaleatorias con semilla fija. Para cada posición de selección se leyeron los pines y las lámparas. Al invertir las entradas descartadas, se volvió a leer el bus en cada uno de los 16 ticks siguientes.
- Por motor y geometría de 32 bits se comprobaron 2.448 lecturas de palabra en el banco aislado y 4.896 en el árbol, además de las trazas de tiempo. En 16 bits se comprobaron 1.296 y 2.592 respectivamente.
- En el servidor, un cliente Java leyó las 32 lámparas en 00, 01, 10 y 11. La salida se mantuvo en AAAAAAAA al cambiar I0[0] con I2 seleccionada. También leyó AAAA, 5555 y AAAA al conmutar el MUX16 aislado.

Para regenerar y repetir desde esta carpeta:

```sh
python3 generar.py --destino /tmp/mux32
python3 generar.py --ancho 16 --destino /tmp/mux16
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 verificar.py "$motor" /tmp/mux32 --modo normal
python3 verificar.py "$motor" /tmp/mux32 --modo redpiler
python3 verificar.py "$motor" /tmp/mux16 --modo normal
python3 verificar.py "$motor" /tmp/mux16 --modo redpiler
```

Para reproducir una variante plana o plegada, usar `--pisos 1`, `--pisos 2` o `--pisos 4` al generar y consultar los pines de ese directorio.
