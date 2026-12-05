# DEC · Decodificador de instrucciones RV32I

**Revisión 1.** Circuito combinacional de hormigón celeste para Java 1.20.4, MCHPRS 0.5.2. Recibe una instrucción de 32 bits y entrega la clase de operación, los números de registro, los campos de función y dos señales para control. Funciona sin reloj.

## Cómo probarlo en el mundo

Entrá a `127.0.0.1:25565`, usá `/tp 23 10 341` y mirá hacia el norte, a las lámparas. La demostración arranca con la palabra `00000073`. Con la palanca roja apagada, la amarilla selecciona ECALL o EBREAK. Al encender la roja se apagan las dos lámparas SYSTEM, se enciende BAD y las cuatro luces OP indican 15. Apagá ambas para volver a ECALL.

El origen de laboratorio.schem en el mundo es (15,8,278). Las palancas amarilla y roja están en (21,11,343) y (25,11,340). Cada una cambia un bit real de la instrucción, IR[20] e IR[25] respectivamente. Para rearmar la demostración desde el archivo, prendé IR[0], IR[1], IR[4], IR[5] e IR[6]. Las demás palancas empiezan apagadas.

## Circuito y tabla de verdad

El primer plano comprueba los siete bits de opcode y activa una de once líneas de clase reconocidas. Debajo, veinte filas comprueban las condiciones adicionales de la tabla. Se comparte una comprobación de los seis bits de funct7 distintos de IR[30]. Para SYSTEM se comprueban también los campos que deben valer cero, excepto IR[20], que distingue las dos palabras. Si ninguna fila se activa, los inversores de salida entregan OP=15 y BAD=1.

OP se expresa en decimal. Las palabras, el opcode y funct7 están en hexadecimal. Un campo sin restricción admite todos sus valores.

| OP | Clase | Opcode | Condición de validez |
|---:|---|---|---|
| 0 | ALU con registros | 33 | funct7=00 para cualquier F3, o funct7=20 con F3=0 (SUB) o 5 (SRA) |
| 1 | ALU con inmediato | 13 | F3=1 exige funct7=00. F3=5 admite 00 o 20. Los demás F3 admiten cualquier inmediato |
| 2 | LOAD | 03 | F3 en 0, 1, 2, 4, 5 |
| 3 | STORE | 23 | F3 en 0, 1, 2 |
| 4 | BRANCH | 63 | F3 en 0, 1, 4, 5, 6, 7 |
| 5 | JAL | 6F | Todos |
| 6 | JALR | 67 | F3=0 |
| 7 | LUI | 37 | Todos |
| 8 | AUIPC | 17 | Todos |
| 9 | FENCE | 0F | F3=0 |
| 10 | SYSTEM | 73 | Exactamente 00000073 (ECALL, SYS=1) o 00100073 (EBREAK, SYS=2) |
| 15 | Ilegal | Cualquiera | Todas las palabras restantes. BAD=1 y SYS=0 |

BAD=0 en todas las filas válidas. SYS=0 fuera de ECALL y EBREAK. Incluso ante una palabra ilegal, los campos directos reflejan los bits de IR. RD toma [11:7], RS1 toma [19:15], RS2 toma [24:20], F3 toma [14:12] y ALT toma [30].

## Pines y conexión

DEC.schem mide **73 × 10 × 54** en X, Y, Z, con los soportes incluidos. El origen local (0,0,0) es la esquina mínima y el paso dejando un bloque libre es (74,11,55). Todos los pines son repetidores. El cable del vecino ocupa el bloque adyacente por la cara indicada. El índice 0 siempre es el bit menos significativo. [pines.json](pines.json) enumera los 58 pines y la cara de cada uno.

| Puerto | XYZ local | Sentido |
|---|---|---|
| IR[0..6] | (12−2i,5,0) | Entra desde el norte |
| IR[12..14], IR[30] | (40,5,0), (44,5,0), (48,5,0), (52,5,0) | Entra desde el norte |
| IR[7..11], [15..19], [20..24] | Encima del pin RD, RS1 o RS2 correspondiente, en Y=5 | Entra desde el este |
| IR[25..29], IR[31] | X=72, Y=5, Z=36,38,40,42,44,46 | Entra desde el este |
| RD[i], RS1[i], RS2[i] | X=72, Y=1, Z=4+6i, 6+6i, 8+6i respectivamente | Sale al este hacia RF |
| F3[i], ALT | (40+4i,1,0) y (52,1,0) | Sale al norte hacia ejecución |
| OP[i], BAD, SYS[i] | (2i,1,53), (8,1,53), (10+2i,1,53) | Sale al sur hacia los consumidores de clase y control |

## Espacio, retardo e integración

Las tres variantes llevaron un repetidor y una lámpara en cada salida. Se aplicaron los mismos 8.340 vectores por variante en Redpiler. Se muestrearon los 26 pines en cada tick durante catorce transiciones dirigidas. Los tiempos son máximos observados en ticks de redstone, medidos desde el cambio de IR hasta el asentamiento del último pin.

| Variante | Caja X × Y × Z | Huella X × Z | Bloques ocupados | Subida | Bajada |
|---|---|---:|---:|---:|---:|
| Condiciones directas | 100 × 10 × 54 | 5.400 | 8.406 | 23 | 24 |
| Comprobaciones compartidas, pines en línea | 99 × 10 × 54 | 5.346 | 6.573 | 23 | 24 |
| **Comprobaciones compartidas, pines laterales** | **73 × 10 × 54** | **3.942** | **6.604** | **23** | **24** |

La variante lateral reduce la huella un 26,3 % frente a la lineal y usa 31 bloques más. Las direcciones de registro se asentaron en 4 ticks en el ensayo de campos. El cambio entre ECALL y EBREAK tardó 17 ticks de ida y 18 de vuelta.

**Prueba con el RF físico.** En integracion.schem, DEC está en (0,4,2) y RF en (86,0,5). Los quince cables avanzan hacia +X sin cruzarse. Conservan la coordenada Z de cada bit y suben 0, 4 u 8 bloques para encontrarse con las tres alturas del RF. El conjunto con palancas, cables y cargas de lectura mide 223 × 26 × 132 y ocupa 128.055 bloques. Son 714 bloques sobre la suma de los dos chips. El ensayo de DEC solo mide 75 × 10 × 58 y ocupa 6.746 bloques.

## Verificación

En el motor normal y en Redpiler se compararon los 26 pines y las lámparas con el modelo de referencia. Cada motor pasó 8.340 vectores, incluidos los 128 opcodes, todos los pares F3/funct7 para R e I, palabras reservadas, cambios individuales en los 32 bits de ECALL y EBREAK, y las 82 palabras de la sección de código de inicio.S y grafica.c compilados para RV32I. También pasaron las 231 instrucciones tomadas directamente de la ejecución de pruebas/logica.py.

Con DEC conectado a RF se intentó escribir cada registro, incluido x0, y se comprobaron los dos buses de 32 bits antes y después de cada flanco. Después se barrieron las 1.024 parejas de direcciones. Pasaron las 1.088 lecturas por motor. Al pasar simultáneamente ambos puertos de x0 a x31 con todos los bits encendidos, la última salida física del RF se asentó en **33 ticks**. En el sentido inverso tardó **32 ticks**.

En el servidor se comprobaron las 26 lámparas con ECALL, EBREAK, dos palabras SYSTEM ilegales, ADDI de inmediato negativo, MUL y SUB. Se restauró ECALL y se verificó al volver a entrar.

## Reproducción

Desde la raíz del repositorio, con Python 3.10+, Clang para RISC-V, LLD y llvm-objcopy instalados, ejecutar lo siguiente.

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dest=$(mktemp -d)
python3 chips/DEC/generar.py --destino "$dest"
python3 chips/DEC/laboratorio.py --destino "$dest"
clang --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 -Os \
  -ffreestanding -fno-builtin -fno-pic -mno-relax -msmall-data-limit=0 \
  -nostdlib -fuse-ld=lld -Wl,--no-relax -Wl,--build-id=none \
  -T software/mapa.ld software/inicio.S software/grafica.c -o "$dest/grafica.elf"
llvm-objcopy --only-section=.text -O binary "$dest/grafica.elf" "$dest/grafica.bin"
for modo in normal redpiler; do
  python3 chips/DEC/verificar.py "$motor" "$dest" --modo "$modo" --texto "$dest/grafica.bin"
  for prueba in proyecto tiempos registros; do
    python3 chips/DEC/verificar.py "$motor" "$dest" --modo "$modo" --prueba "$prueba"
  done
done
```

Para reproducir la comparación, generar las variantes con `--variante directas` o `--variante lineal` en carpetas distintas y repetir las pruebas funcionales y de tiempos con el mismo binario. La siguiente ficha es **10 · IMM**, el generador de inmediatos para los formatos I, S, B, U y J.
