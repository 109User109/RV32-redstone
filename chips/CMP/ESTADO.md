# CMP · Comparador entero de 32 bits · revisión 1

CMP recibe A y B y entrega tres señales simultáneas. EQ indica igualdad, LT indica A < B con signo en complemento a dos y LTU indica A < B sin signo. La lectura es continua. El chip usa hormigón rosa, polvo, antorchas, comparadores, repetidores y subidas de vidrio. Los archivos son Sponge v2 para Java 1.20.4 y MCHPRS 0.5.2.

## Probarlo en el mundo

El servidor local es `127.0.0.1:25565`. En el plot (0,0) quedó un RF verde lima conectado al CMP rosa. Usá `/tp 481 35 191` para llegar a la pasarela de resultados. Mirá hacia el norte, en dirección −Z. Las tres lámparas inferiores, de oeste a este, son EQ, LT y LTU. Arriba están las condiciones inversas NE, GE y GEU, disponibles para las ramas de ejecución.

El ejemplo inicial compara x1 = FFFFFFFF con x3 = 00000001. Solo se enciende LT en la fila inferior. Para probar igualdad, andá a los mandos del RF con `/tp 298 22 47` y apagá RS2[1] en (300,21,47). Ambos lectores quedan apuntando a x1 y se enciende EQ. Volvé a prender la misma palanca para restaurar el ejemplo. WE quedó desactivada. También están cargados x2 = 80000000 y x4 = 7FFFFFFF.

El origen mundial del montaje es (300,8,36). Las lámparas inferiores están en (479,36,187), (481,36,187) y (483,36,187). Las superiores están dos bloques más arriba. Los carteles y las pasarelas rosas son parte del laboratorio. Desde un cliente Java se leyeron las seis lámparas al cambiar los selectores y se volvió a comprobar el ejemplo inicial después de salir y entrar al servidor.

## Por qué decide el bit de mayor peso

Cada celda detecta por separado los casos A[i]=0 y B[i]=1, y A[i]=1 y B[i]=0. Los bits iguales dejan ambas pistas apagadas. Dentro de un grupo, una pista recoge los casos «menor» y la otra los casos «mayor». Los bits de mayor peso están más cerca del extremo de lectura y llegan con más intensidad. En los grupos de cuatro, un comparador conserva la señal del primer bit. Desde el menos significativo hasta el más significativo, una discrepancia aislada alcanza el extremo con intensidades 2, 5, 10 y 15.

El comparador de resta del grupo entrega una señal positiva cuando gana la pista «menor». Una segunda señal indica si difirió algún bit. Al combinar grupos, la decisión del grupo superior reemplaza a la inferior cuando hay diferencia, y la deja pasar cuando hay igualdad. Los dos pisos resuelven sus grupos en paralelo. Los bits 0–30 comparten toda la comparación de orden. Si el bit 31 es distinto, el que tiene un uno es menor en LT y mayor en LTU. EQ requiere igualdad en ambos pisos y en el signo.

## Pines e integración

La pieza integrable es **CMP.schem**. Su origen es la esquina mínima local (0,0,0). La caja es **46 × 29 × 102 bloques**, con huella de 4.692 y 5.644 bloques ocupados. El paso con un bloque libre entre cajas es (47,30,103). Los pines son repetidores. Para A y B se conecta el cable en x=−1 y para las salidas en z=102.

| Puerto | XYZ local | Sentido exterior |
|---|---|---|
| A[i] | (0, 1+12g, 4+5k) | Entra por el oeste hacia +X |
| B[i] | (0, 5+12g, 4+5k) | Entra por el oeste hacia +X |
| EQ | (41,24,101) | Sale al sur hacia +Z |
| LT | (43,24,101) | Sale al sur hacia +Z |
| LTU | (45,24,101) | Sale al sur hacia +Z |

g es la parte entera de i/16 y k es el resto. El bit 0 es el menos significativo. **pines.json** enumera cada XYZ y las coordenadas de los dos montajes de prueba.

- **ensayo.schem** agrega 64 palancas y un repetidor con lámpara en cada una de las tres salidas. Mide 47 × 29 × 104 e incluye 137 bloques externos.
- **integracion.schem** coloca RF en (1,0,0) y CMP en (138,4,47), ambos sin rotación. Los 64 enlaces son rectos, con un repetidor y un polvo por bit. Las alturas y el paso entre bits coinciden con el RF existente. La salida alimenta seis cargas que implementan las condiciones BEQ, BNE, BLT, BGE, BLTU y BGEU. El conjunto mide 184 × 33 × 152 con 126.762 bloques ocupados. Los mandos, enlaces y cargas suman 381 bloques sobre RF y CMP. El reloj del montaje escribe el banco de registros. El comparador responde al cambiar RS1 o RS2.
- En la placa, las entradas van a EX.CMP desde los operandos elegidos por ejecución. La prueba física usa RF.A y RF.B directamente. El recorrido a través del selector de inmediatos se medirá cuando se construya EX.

## Comparación medida

Se mantuvieron la geometría de pines y las cargas externas para los tres tamaños de grupo. Todos ocupan la misma caja porque conservan la separación del RF. Los tiempos de la tabla son ticks de redstone hasta el último cambio del pin, medidos al introducir o retirar la única diferencia en el bit 0. Se ensayaron ambos sentidos de comparación.

| Bits máximos por grupo | Bloques del chip | EQ subida / bajada | LT subida / bajada | LTU subida / bajada |
|---:|---:|---:|---:|---:|
| 2 | 6.476 | 38 / 38 | 47 / 47 | 47 / 47 |
| 3 | 5.956 | 39 / 39 | 41 / 41 | 41 / 41 |
| **4** | **5.644** | **39 / 39** | **36 / 36** | **36 / 36** |

Con cuatro bits se ahorran 832 bloques frente a los grupos de dos y el orden llega 11 ticks antes. El mayor asentamiento observado en el barrido de diferencias individuales sobre los 32 bits fue de 39 ticks. En la variante elegida, las subidas finales de vidrio también redujeron EQ de 43 a 39 ticks y LT/LTU de 42 a 36 respecto del prototipo con torres de antorchas. En el conjunto con RF, con RS1=x0 fijo y x1=1, conmutar RS2 entre x0 y x1 tardó 58 ticks hasta la última salida del CMP en cada sentido. Estos tiempos corresponden a los recorridos ensayados.

## Verificación y reproducción

El chip se comprobó con **4.646 pares** por motor. La prueba contrasta las salidas con `referencia/chips.py` y la comparación numérica en Python. Incluye los extremos de signo, operandos iguales, discrepancias en cada posición, prioridad entre cada pareja de posiciones y las 256 combinaciones posibles de dos grupos de cuatro bits en cada tramo de la palabra. El montaje RF→CMP comprobó además **1.088 lecturas de las seis lámparas** por motor, incluidas las 1.024 parejas de registros y las lecturas antes y después de cada escritura.

Desde este directorio, con Python 3 y el motor del proyecto

```sh
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 generar.py --destino /tmp/cmp32
python3 verificar.py "$motor" /tmp/cmp32 --modo normal
python3 verificar.py "$motor" /tmp/cmp32 --modo redpiler
python3 verificar.py "$motor" /tmp/cmp32 --prueba tiempos
python3 verificar.py "$motor" /tmp/cmp32 --prueba registros
python3 verificar.py "$motor" /tmp/cmp32 --prueba tiempos-rf
```

Las alternativas se generan con `--grupo 2` o `--grupo 3` en carpetas separadas. El siguiente módulo es **08 · SHIFT**, el desplazador de 32 bits.
