# 11 · EX, unidad de ejecución RV32I · revisión 1

EX calcula dos palabras de 32 bits en paralelo. **Y** es el resultado de la operación, la dirección efectiva de un acceso a memoria o el enlace PC+4 de un salto. **NPC** es la dirección de la siguiente instrucción. Es una pieza combinacional de hormigón azul para Minecraft Java 1.20.4 y MCHPRS 0.5.2.

## Entrar y probarla

Servidor local `127.0.0.1:25565`. Usá **`/tp 1308 10 147`** y mirá al sur (+Z). La parcela es (2,0). El montaje tiene origen mundial (1028,8,8) y rotación cero. El mando **PC[2]** está en (1308,9,151). Las lámparas de resultado y destino quedan arriba, en las alturas mundiales 17 y 25. Aumentan de peso hacia +X; cada cuarto bit lleva un cartel.

El panel arranca en **JAL x1,+12**, instrucción 00C000EF. Todos los valores de esta tabla están en hexadecimal.

| Palanca PC[2] | PC | Y, enlace | NPC, destino |
|---|---:|---:|---:|
| Apagada | 40 | 44 | 4C |
| Encendida | 44 | 48 | 50 |

## Implementación y elección

En la variante instalada, un selector entrega A o PC al primer operando del sumador. El segundo recibe B o I según la instrucción. Así se aprovecha ADD para aritmética, direcciones efectivas y destinos relativos. Otro circuito calcula PC+4 en cuatro pisos de ocho bits. CMP produce igualdad y las dos comparaciones de orden. SHIFT toma los cinco bits bajos de la distancia. Los selectores de salida implementan las operaciones lógicas, el paso directo de I en LUI, el enlace de los saltos y la selección del próximo PC. JALR limpia el bit 0 de A+I. El sumador, el comparador y el desplazador se importan de las piezas ya publicadas.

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

## Pines y espacio para conectar STATE

Origen local (0,0,0). El paso para repetir la caja dejando un bloque de aire es **(496,186,474)**. Los conectores son repetidores activos en alto. Todos están en Z=144, cara norte. El bloque de empalme queda en Z=143. Los buses se enumeran del bit 0 al 31.

| Puerto | Sentido | Coordenadas locales |
|---|---|---|
| A, B | Entrada desde RF | X=109−5×(i mod 16). A está en Y=5 y B en Y=9; sumar 12 de altura para i≥16. |
| I | Entrada desde IMM | X=164+X del pin I[i] de IMM; Y=1. El orden físico sigue el cableado de los inmediatos. |
| PC, Y, NPC | PC entra; Y y NPC salen | Comparten X=272+4i. Las alturas respectivas son 1, 9 y 17. |
| OP, F3, ALT | Entradas desde DEC | Y=5; OP en X=408+4i, F3 en X=428+4i, ALT en X=444. |

RF se gira 90° en planta. Su punto local (x,y,z) pasa a (160−z,y,8+x). IMM se traslada a (164,0,99). Sus 96 salidas de datos terminan a dos bloques de los pines de EX: **un repetidor por bit** completa el enlace. El tamaño del montaje integrado se conserva porque los dos vecinos entran en los huecos previstos.

Frente a los buses PC/Y/NPC, el rectángulo X=270..404, Z=64..143 queda libre en la pieza integrable desde Y=0 hasta Y=70 inclusive. La reserva para DEC tiene X=166..248, Z=21..92 y Y=0..68. Las reservas describen espacio medido en EX: todavía hay que colocar STATE, distribuir B, unir los mandos de DEC y validar los márgenes de esos cables. En la maqueta jugable hay lámparas y palancas en el frente. La pieza para ensamblar es EX.schem. [Pines exactos, cargas, reservas y sondas](pines.json)

## Qué se verificó

- **803 vectores por variante, en motor normal y Redpiler.** Los controles recorren las 16 clases de OP, los ocho códigos F3 y los dos estados de ALT. Hay casos de bit individual, desbordamiento, comparación con signo, direcciones y datos pseudoaleatorios de semilla fija. Se leen los 32 bits de Y y los 32 de NPC en los pines y en las cargas.
- **36 casos por variante con RF e IMM reales.** Se escriben siete registros por flanco, se leen palabras mediante RS1 y RS2 y se lleva una instrucción a IMM. Los controles OP en EX e IMM reciben la misma clase mediante dos juegos de mandos. La distribución común desde DEC queda para el ensamblado.
- **Aceptación.** Con PC=0x40, JAL +12 entrega Y=0x44 y NPC=0x4C. JALR con A=0x21 e I=0 entrega NPC=0x20 y conserva el enlace 0x44. BEQ entre 0x21 y 2, con desplazamiento +2, sigue a NPC=0x44.
- **Temporización.** En 28 transiciones dirigidas de RF.A o RF.B se observaron los 64 bits de salida en cada tick durante 1.400 ticks. Se registraron los 32 bits del puerto de RF y se usaron dos orígenes de tiempo: el primer cambio del puerto y el tick a partir del cual toda la palabra de RF permanece válida. Ambos terminan cuando toda la palabra de salida alcanza su valor definitivo. En EX compartida, A−1 tarda 598 ticks al pasar A de 0 a 1, y 601 al volver. La rama BLTU con desplazamiento −4 tarda 589 ticks en ambos sentidos al cambiar B[31]. Los máximos son los observados con estas cargas. Para fijar CLOCK hay que añadir el recorrido y la captura en STATE.
- El motor normal y Redpiler dieron los mismos tiempos de asentamiento en las 28 maniobras de ambas variantes. [Mediciones por transición y por bus](mediciones.json)
- El laboratorio físico tiene los mismos pines y cargas de datos que el montaje de integración, más carteles, mandos inicializados y una plataforma. En el servidor se leyeron las 64 lámparas antes, durante y después del cambio manual de PC[2]. En el archivo de la parcela guardada se verificaron de nuevo Y=0x44, NPC=0x4C, PC[2] apagada y 100 ticks de redstone por segundo configurados.

## Archivos y reproducción

[Generador](generar.py) · [Pieza integrable](EX.schem) · [Ensayo directo](ensayo.schem) · [RF + IMM + EX](integracion.schem) · [Laboratorio jugable](laboratorio.schem) · [Traspaso y plan restante](../../ESTADO-PROYECTO.md)

Desde la raíz del repositorio, con Python 3.10 o superior y el motor del proyecto:

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dest=$(mktemp -d)
for variante in compartida dedicada; do
  python3 chips/EX/generar.py --variante "$variante" --destino "$dest/$variante"
  for modo in normal redpiler; do
    python3 chips/EX/verificar.py "$motor" "$dest/$variante" --modo "$modo"
    python3 chips/EX/medir.py "$motor" "$dest/$variante" --modo "$modo" --tiempos
  done
done
```

El próximo paso reproducible es capturar Y y NPC de este montaje en TMP y NEXT y capturar RF.B en SD bajo el mismo EXEC_EN. En el siguiente RETIRE, comprobar PC=NEXT y repetir con RESET simultáneo.

## Prototipo de cableado para una redistribución de EX

En la parcela (3,0) hay dos muestras de cruces con repetidores y un solo bloque de desnivel. El generador también exporta una matriz de 32 × 32 líneas. Los tiempos de EX de este informe corresponden a la revisión 1. [Esquemas de los cruces, medidas y acceso a la parcela](cruces/LEEME.md)
