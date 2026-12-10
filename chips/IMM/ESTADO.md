# IMM · Generador de inmediatos RV32I

**Revisión 1.** Java 1.20.4 y MCHPRS 0.5.2. IMM recibe la instrucción de 32 bits y la clase OP que produce DEC. Entrega en paralelo los 32 bits del inmediato para la unidad de ejecución. La pieza usa hormigón magenta y es combinacional.

## Panel jugable

Entrá a `127.0.0.1:25565`, usá **`/tp 606 10 82`** y mirá al norte. La plataforma está en la parcela (1,0), configurada a 100 ticks de redstone por segundo. En el panel se puede cambiar una instrucción ADDI real. Cada lámpara tiene un cartel con el número de bit que representa.

| Amarilla IR[30] | Roja IR[31] | Instrucción de entrada | Inmediato que muestran las lámparas |
|---|---|---|---|
| Abajo | Abajo | 3FF00093 | 000003FF = 1023 |
| Arriba | Abajo | 7FF00093 | 000007FF = 2047 |
| Abajo | Arriba | BFF00093 | FFFFFBFF = −1025 |
| Arriba | Arriba | FFF00093 | FFFFFFFF = −1 |

La amarilla está en (604,11,80) y la roja en (608,11,80). El mundo guardado arranca con ambas abajo. Para reproducir la demostración al pegar el archivo de laboratorio en otro mundo, poner la palabra 3FF00093 en las palancas IR. El archivo empieza con todas apagadas.

## Cómo se forma la salida

| Clase enviada por DEC | Formato | Bits que toma IMM, de mayor a menor peso |
|---|---|---|
| 1, 2, 6 · ALU inmediata, LOAD, JALR | I | IR[31:20] extendido con signo |
| 3 · STORE | S | IR[31:25], IR[11:7], extendido con signo |
| 4 · BRANCH | B | IR[31], IR[7], IR[30:25], IR[11:8], 0, extendido con signo |
| 5 · JAL | J | IR[31], IR[19:12], IR[20], IR[30:21], 0, extendido con signo |
| 7, 8 · LUI, AUIPC | U | IR[31:12] seguido de doce ceros |
| 0, 9 a 15 | Sin inmediato | Cero |

La elección de cero para las clases sin inmediato está permitida en la ficha. En los formatos con signo, IR[31] determina si las posiciones superiores se rellenan con unos o con ceros. Los desplazamientos de salto y rama ya salen en bytes.

El primer plano reconoce en paralelo las ocho clases de OP que usan inmediato. El plano siguiente combina cada bit de IR con las clases que lo necesitan. El generador reúne las combinaciones idénticas en 41 columnas. Por ejemplo, la extensión de signo de I[20] a I[30] comparte una línea para las clases 1 a 6. Las líneas cortas que necesitan distintos bits de salida pueden ocupar la misma fila cuando sus recorridos quedan separados. Un repetidor en cada salida aísla el cable del consumidor.

## Interfaz física y variantes

El origen local es (0,0,0), en la esquina mínima. La caja de **IMM.schem mide 100 × 12 × 44 bloques** en X, Y, Z, incluidos soportes y pines. Para dejar un bloque de aire entre dos cajas, el paso es (101,13,45). Los 68 conectores son repetidores activos en alto.

| Bus | Cara y posición de la pieza | Conexión de la placa |
|---|---|---|
| IR[0..31] | Sur, Y=7, Z=43. El vecino entra desde +Z | STATE.IR compartido con DEC. Los bits 0 a 6 terminan en el conector de IMM |
| OP[0..3] | Norte, X=34+4i, Y=11, Z=0. Entra desde −Z | DEC.OP |
| I[0..31] | Sur, Y=1, Z=43. Sale hacia +Z | EX.I |

Las posiciones X de IR e I siguen el cableado por formato y las columnas de ambos buses quedan desplazadas entre sí. Para cablear EX, la entrada de cada bit debe corresponder al índice lógico de la lista I. Cada lista de coordenadas empieza por el bit 0. [Coordenadas de los pines y de los tres montajes](pines.json)

Las tres variantes llevan un repetidor y una lámpara por salida en el ensayo. Se aplicaron los mismos 2.117 vectores y 228 transiciones de temporización. Se midió el último asentamiento de todos los pines I, observando su estado en cada tick de redstone.

| Disposición | Caja X × Y × Z | Huella | Bloques ocupados | Subida | Bajada |
|---|---|---:|---:|---:|---:|
| Fuentes en orden de IR, selector en un extremo | 100 × 12 × 52 | 5.200 | 7.198 | 24 | 24 |
| Fuentes intercaladas, selector en un extremo | 100 × 12 × 44 | 4.400 | 5.706 | 22 | 22 |
| **Fuentes intercaladas, selector en el centro** | **100 × 12 × 44** | **4.400** | **5.738** | **21** | **21** |

La variante central ahorra 800 bloques de superficie y 1.460 bloques colocados frente a la lineal. Mover el selector al centro cuesta 32 bloques frente a la otra intercalada y reduce en un tick el mayor retardo observado.

## Integración y pruebas

[ensayo.schem](ensayo.schem) mide 100 × 12 × 47 y ocupa 5.906 bloques. Permite variar IR y OP por separado. En [integracion.schem](integracion.schem), un único juego de 32 palancas alimenta físicamente a ambos chips. Los cuatro pines OP de DEC controlan IMM. El origen local de IMM es (0,0,10). La caja de DEC está en (108,4,61), girada 180° en torno al eje Y.

También se compararon los tres montajes con el mismo DEC, las 13.898 instrucciones y las 90 transiciones en Redpiler.

| Variante con DEC | Caja X × Y × Z | Bloques con cableado y cargas | Subida hasta I | Bajada hasta I |
|---|---|---:|---:|---:|
| Lineal | 181 × 14 × 146 | 24.726 | 83 | 80 |
| Intercalada con selector en un extremo | 181 × 14 × 138 | 22.634 | 81 | 80 |
| **Intercalada con selector en el centro** | **181 × 14 × 138** | **22.278** | **76** | **76** |

En el montaje central, los cables de reparto, las palancas y las cargas suman 9.936 bloques sobre los dos chips. El retardo de la tabla se mide desde las palancas compartidas hasta el último pin I e incluye la distribución de IR, el decodificador, los enlaces OP e IMM. El laboratorio añade la pasarela, los carteles y los dos mandos frontales. Conserva la misma caja, ocupa 22.823 bloques y se pegó en (532,8,20).

Los dos motores, normal y Redpiler, comparan cada palabra de salida con el modelo de referencia. El ensayo cubre los 16 valores OP, cada bit de IR por separado en ambas polaridades, patrones alternos y palabras aleatorias. En el conjunto DEC→IMM se probaron **13.898 instrucciones por motor**. El barrido incluye los 4.096 inmediatos de ADDI, los 4.096 de SW y los 4.096 desplazamientos pares de BEQ entre −4096 y +4094. Para J y U se probaron extremos, bits individuales y palabras aleatorias. Se comprobaron los pines en dos ticks consecutivos y las 32 lámparas. En una prueba separada, ambos motores pasaron las 82 palabras de la sección de código del programa grafica.c y su arranque inicio.S, compilados para RV32I.

| Prueba de aceptación en el servidor | Palabra IR | Salida leída |
|---|---|---|
| ADDI x1,x0,−1 | FFF00093 | FFFFFFFF |
| SW x1,−4(x2) | FE112E23 | FFFFFFFC |
| BEQ x0,x0,−4 | FE000EE3 | FFFFFFFC |
| JAL x1,+8 | 008000EF | 00000008 |
| LUI x1,0xABCDE | ABCDE0B7 | ABCDE000 |

## Reproducción

Desde la raíz del repositorio con Python 3.10 o posterior y el motor del proyecto, ejecutar lo siguiente.

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dest=$(mktemp -d)
python3 chips/IMM/generar.py --destino "$dest"
for modo in normal redpiler; do
  for montaje in ensayo integracion laboratorio; do
    python3 chips/IMM/verificar.py "$motor" "$dest" --modo "$modo" --montaje "$montaje"
  done
  for montaje in ensayo integracion; do
    python3 chips/IMM/verificar.py "$motor" "$dest" --modo "$modo" --montaje "$montaje" --tiempos
  done
done
```

Para probar el mismo programa C, compilar desde la raíz con Clang y LLD y extraer la sección de instrucciones.

```sh
clang --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 -Os \
  -ffreestanding -fno-builtin -fno-pic -mno-relax -msmall-data-limit=0 \
  -nostdlib -fuse-ld=lld -Wl,--no-relax -Wl,--build-id=none \
  -T software/mapa.ld software/inicio.S software/grafica.c -o "$dest/grafica.elf"
llvm-objcopy --only-section=.text -O binary "$dest/grafica.elf" "$dest/grafica.bin"
python3 chips/IMM/verificar.py "$motor" "$dest" --montaje integracion --texto "$dest/grafica.bin"
```

Para repetir la comparación, generar con `--variante lineal` o `--variante intercalada` en directorios distintos. La variante instalada es `central`. El próximo paso es **11 · EX**, la unidad que calcula el resultado de la instrucción y la próxima dirección de programa.
