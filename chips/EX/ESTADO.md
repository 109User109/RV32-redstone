# 11 · EX, unidad de ejecución RV32I · revisión 3

EX calcula dos palabras de 32 bits en paralelo. **Y** es el resultado de la operación, la dirección efectiva de un acceso a memoria o el enlace PC+4 de un salto. **NPC** es la dirección de la siguiente instrucción. Es una pieza combinacional de hormigón azul para Minecraft Java 1.20.4 y MCHPRS 0.5.2.

## Revisión 3 · 32 carriles paralelos

Para ver las filas en la [placa con CLOCK](../CLOCK/ESTADO.md) entrá a `127.0.0.1:25565`, volá hasta **`/tp 4360 65 365`** y mirá al sur y abajo. El panel se encuentra en **`/tp 4392 21 107`**. El origen mundial de la placa es (4100,8,4) en la parcela (8,0).

Para probar EX con PC manual, usá **`/tp 4892 10 143`** mirando al sur en la parcela (9,0). El origen es (4612,8,4) y la palanca PC[2] está en (4892,9,147). Con JAL +12, Y cambia de 0x44 a 0x48 y NPC de 0x4C a 0x50. El [montaje de STATE](../STATE/ESTADO.md) con reloj manual ocupa (10,0).

![Planta y perfil de los soportes de EX en las revisiones 2 y 3](comparacion.png)

Cada [carril](filas.py) tiene 12 bloques de ancho. El bit i empieza en X=72+12i. Cada carril reúne la selección de operandos, la suma, la lógica y el incremento de PC. Así se eliminan cuatro buses de 32 bits entre piezas. ADD usa la configuración de un piso del generador de 32 bits. Por debajo vuelven Y en celeste y NPC en cian. Los enlaces de PC también van en cian. El resto de los datos viaja en azul y las conexiones de control entre piezas en gris.

Los cruces largos en dirección X se concentran hasta Z=333. Al sur quedan los carriles de datos y sus líneas de selección. Los pines de SHIFT se abren hacia ambos lados. Las entradas de inmediato se agrupan en columnas con tomas a distinta profundidad. El frente conserva los 200 pines y las dos reservas de DEC y STATE en toda la altura.

| Con las mismas cargas | Revisión 2 | Revisión 3 |
|---|---:|---:|
| Caja X × Y × Z | 495 × 97 × 505 | 455 × 49 × 496 |
| Huella X × Z | 249.975 | 225.680 |
| Planos y redes entre piezas | 23 y 409 | 11 y 281 |
| Bloques de interconexión | 345.991 | 193.414 |
| Bloques de EX | 639.715 | 381.915 |
| Bloques con RF, IMM y cargas | 766.824 | 509.024 |
| Máximo desde RF estable hasta Y, en ticks | 529 | 382 |
| Máximo desde RF estable hasta NPC, en ticks | 522 | 395 |

El paso con aire es (456,50,497). La caja pierde un 54,4 % de volumen y la huella baja un 9,7 %. Los bloques de interconexión se cuentan por diferencia antes y después de `Wiring.connect`, incluidos los soportes, las bajadas y las subidas. Los enlaces locales están incluidos en el total de EX.

Los [carriles aislados](probar_filas.py) pasaron 512 patrones por motor, con lecturas de Y, NPC y el segundo operando de CMP. Se comprobaron 803 casos directos y 36 con RF e IMM en MCHPRS normal y Redpiler. Los dos motores coincidieron en las [28 transiciones medidas](mediciones.json). Los máximos fueron SLTU y BLTU −4, iguales en subida y bajada del bit 31 de B. Se repitieron las pruebas de STATE y CLOCK y se leyó una copia de cada parcela guardada. Para integrar CTRL, partir de la placa con CLOCK y volver a medir las ramas de reloj y los tiempos de captura con la carga nueva.

## Revisión 2 · referencia anterior

En `127.0.0.1:25565` usá **`/tp 2332 10 143`** y mirá al sur (+Z). La parcela (4,0) tiene origen (2052,8,4), sin giro. PC[2] está en (2332,9,147). Y y NPC se leen en las alturas mundiales 17 y 25, con el peso creciendo hacia +X. La versión anterior sigue en (2,0) para comparar. La parcela (5,0) incorpora [STATE](../STATE/ESTADO.md).

Se conservaron los 200 pines y el sumador compartido. Se redistribuyeron las cuatro columnas lógicas, SHIFT, el control y ADD. Antes se reservaban ocho bloques de altura por plano. Ahora la salida en Z de un plano y la entrada del siguiente consultan la misma tabla de ocupación, con un paso de cuatro bloques. En X se aprovechan dos filas por cada ocho bloques de fondo. Las redes con pines más altos se ubican primero. Quedan 23 planos y 409 redes, sin troncales sobre la reserva frontal de STATE.

| Misma carga de RF e IMM | Rev. 1 | Rev. 2 |
|---|---:|---:|
| Caja X × Y × Z | 495 × 185 × 473 | 495 × 97 × 505 |
| Huella X × Z | 234.135 | 249.975 |
| Bloques de EX | 693.413 | 639.715 |
| Bloques con vecinos y cargas | 820.522 | 766.824 |
| RF estable hasta Y, máximo observado | 601 | 529 |
| RF estable hasta NPC, máximo observado | 589 | 522 |

Se ahorran 88 bloques de alto y 53.698 bloques colocados a cambio de 32 de fondo. El volumen de la caja baja un 44,0 %. El paso con aire es (496,98,506). Las dos reservas de [pines.json](pines.json) están libres en toda la altura de EX sola.

Los dos motores aprobaron los 803 casos directos y 36 integrados de la revisión 2. Las 28 transiciones medidas dieron tiempos idénticos en ambos motores. [Mediciones de las dos revisiones](mediciones.json). Se volvió a cargar la parcela guardada en el motor normal y se leyó la secuencia de las 64 lámparas al encender y apagar PC[2].

El panel arranca en **JAL x1,+12**, instrucción 00C000EF. Todos los valores de esta tabla están en hexadecimal.

| Palanca PC[2] | PC | Y, enlace | NPC, destino |
|---|---:|---:|---:|
| Apagada | 40 | 44 | 4C |
| Encendida | 44 | 48 | 50 |

## Comparación original de sumadores · revisión 1

En la variante compartida, un selector entrega A o PC al primer operando del sumador. El segundo recibe B o I según la instrucción. Así se aprovecha ADD para aritmética, direcciones efectivas y destinos relativos. Otro circuito calcula PC+4 en cuatro pisos de ocho bits. CMP produce igualdad y las dos comparaciones de orden. SHIFT toma los cinco bits bajos de la distancia. Los selectores de salida implementan las operaciones lógicas, el paso directo de I en LUI, el enlace de los saltos y la selección del próximo PC. JALR limpia el bit 0 de A+I. El sumador, el comparador y el desplazador se importan de las piezas ya publicadas.

Se construyó también una variante con un segundo ADD de 32 bits para PC+I. Ambas tienen la misma interfaz y entregan Y y NPC en la misma fase EXEC. Cada salida cargó un repetidor y una lámpara. La tabla incluye soportes, pines y cableado. La huella es el rectángulo X × Z que hay que ubicar en el mundo.

| Propiedad | Sumador compartido, instalado | Sumador dedicado a PC+I |
|---|---:|---:|
| Caja EX sola, X × Y × Z | 495 × 185 × 473 | 493 × 185 × 497 |
| Huella, bloques de suelo | 234.135 | 245.021 |
| Bloques ocupados de EX | 693.413 | 723.750 |
| Caja con RF, IMM y cargas | 495 × 185 × 473 | 493 × 185 × 497 |
| Bloques ocupados con RF, IMM y cargas | 820.522 | 850.859 |
| Desde el primer cambio en RF hasta Y estable, ticks de redstone | 601 | 692 |
| Desde el primer cambio en RF hasta NPC estable | 589 | 546 |
| Desde la palabra completa de RF estable hasta Y estable | 601 | 686 |
| Desde la palabra completa de RF estable hasta NPC estable | 589 | 540 |

El compartido ahorra **30.337 bloques** y reduce el peor tiempo del conjunto en **91 ticks** contando desde el primer cambio del registro, o en **85 ticks** contando desde que los 32 bits de RF están estables. El dedicado da el menor retardo hacia NPC. La pieza sigue ocupando casi una parcela en planta; los recorridos de los buses entre piezas pesan en el tiempo de ejecución. Parte del espacio frontal ya aloja a RF e IMM. La caja por sí sola no da la velocidad de la CPU.

## Pines comunes a las tres revisiones

Origen local (0,0,0). Los conectores son repetidores activos en alto. Todos están en Z=144, cara norte. El bloque de empalme queda en Z=143. Los buses se enumeran del bit 0 al 31.

| Puerto | Sentido | Coordenadas locales |
|---|---|---|
| A, B | Entrada desde RF | X=109−5×(i mod 16). A está en Y=5 y B en Y=9; sumar 12 de altura para i≥16. |
| I | Entrada desde IMM | X=164+X del pin I[i] de IMM; Y=1. El orden físico sigue el cableado de los inmediatos. |
| PC, Y, NPC | PC entra; Y y NPC salen | Comparten X=272+4i. Las alturas respectivas son 1, 9 y 17. |
| OP, F3, ALT | Entradas desde DEC | Y=5; OP en X=408+4i, F3 en X=428+4i, ALT en X=444. |

RF se gira 90° en planta. Su punto local (x,y,z) pasa a (160−z,y,8+x). IMM se traslada a (164,0,99). Sus 96 salidas de datos terminan a dos bloques de los pines de EX: **un repetidor por bit** completa el enlace. El tamaño del montaje integrado se conserva porque los dos vecinos entran en los huecos previstos.

Desde la revisión 2 los tres buses del frente enlazan directamente con STATE. El banco integrado de STATE usa el hueco contiguo a la reserva para sus mandos. Se mantienen separados el ensayo de EX con PC manual y el de STATE con PC registrado.

## Validación original de la revisión 1

- **803 vectores por variante, en motor normal y Redpiler.** Los controles recorren las 16 clases de OP, los ocho códigos F3 y los dos estados de ALT. Hay casos de bit individual, desbordamiento, comparación con signo, direcciones y datos pseudoaleatorios de semilla fija. Se leen los 32 bits de Y y los 32 de NPC en los pines y en las cargas.
- **36 casos por variante con RF e IMM reales.** Se escriben siete registros por flanco, se leen palabras mediante RS1 y RS2 y se lleva una instrucción a IMM. Los controles OP en EX e IMM reciben la misma clase mediante dos juegos de mandos. La distribución común desde DEC queda para el ensamblado.
- **Aceptación.** Con PC=0x40, JAL +12 entrega Y=0x44 y NPC=0x4C. JALR con A=0x21 e I=0 entrega NPC=0x20 y conserva el enlace 0x44. BEQ entre 0x21 y 2, con desplazamiento +2, sigue a NPC=0x44.
- **Temporización.** En 28 transiciones dirigidas de RF.A o RF.B se observaron los 64 bits de salida en cada tick durante 1.400 ticks. Se registraron los 32 bits del puerto de RF y se usaron dos orígenes de tiempo: el primer cambio del puerto y el tick a partir del cual toda la palabra de RF permanece válida. Ambos terminan cuando toda la palabra de salida alcanza su valor definitivo. En EX compartida, A−1 tarda 598 ticks al pasar A de 0 a 1, y 601 al volver. La rama BLTU con desplazamiento −4 tarda 589 ticks en ambos sentidos al cambiar B[31]. Los máximos son los observados con estas cargas. Para fijar CLOCK hay que añadir el recorrido y la captura en STATE.
- El motor normal y Redpiler dieron los mismos tiempos de asentamiento en las 28 maniobras de ambas variantes. [Mediciones por transición y por bus](mediciones.json)
- El laboratorio físico tiene los mismos pines y cargas de datos que el montaje de integración, más carteles, mandos inicializados y una plataforma. En el servidor se leyeron las 64 lámparas antes, durante y después del cambio manual de PC[2]. En el archivo de la parcela guardada se verificaron de nuevo Y=0x44, NPC=0x4C, PC[2] apagada y 100 ticks de redstone por segundo configurados.

## Archivos y reproducción

[Generador](generar.py) · [Pieza integrable](EX.schem) · [Ensayo directo](ensayo.schem) · [RF + IMM + EX](integracion.schem) · [Laboratorio jugable](laboratorio.schem) · [Traspaso y plan restante](../../ESTADO-PROYECTO.md)

Desde la raíz del repositorio. El generador actual produce la compartida de revisión 3 y la dedicada original. La revisión 2 se conserva en el commit 82aea8c. La compartida de revisión 1 se conserva en el commit fc7a1d9.

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dest=$(mktemp -d)
for modo in normal redpiler; do
  python3 chips/EX/probar_filas.py "$motor" "$modo"
done
for variante in compartida dedicada; do
  python3 chips/EX/generar.py --variante "$variante" --destino "$dest/$variante"
  for modo in normal redpiler; do
    python3 chips/EX/verificar.py "$motor" "$dest/$variante" --modo "$modo"
    python3 chips/EX/medir.py "$motor" "$dest/$variante" --modo "$modo" --tiempos
  done
done
```

Para reconstruir una copia independiente de la parcela de EX, ejecutar `"$motor" chips/EX/laboratorio.schem parcela "$dest/p9,0" 4 8 4 </dev/null`.

## Cruces de un bloque

La parcela (3,0) conserva las [muestras y matrices de prueba](cruces/LEEME.md). El panel de STATE usa tres puentes de este tipo. Las troncales largas de EX aprovechan el espacio compartido entre planos sin insertar un repetidor en cada intersección.
