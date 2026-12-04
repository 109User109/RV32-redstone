# SHIFT · Desplazador RV32 de 32 bits · revisión 1

SHIFT desplaza A entre 0 y 31 posiciones. RIGHT apagada selecciona izquierda (SLL). RIGHT encendida selecciona derecha, con ceros para SRL o con copias de A[31] para SRA si ARITH está encendida. Con N=0 se conserva la palabra en los cuatro estados de los mandos. El chip es de hormigón amarillo, combinacional, en Sponge v2 para Java 1.20.4 y MCHPRS 0.5.2.

## Probar en el mundo

En el servidor local `127.0.0.1:25565`, plot (0,0), usá **`/tp 80 28 401`**. En esa pasarela podés alcanzar ambos mandos. Las lámparas están hacia el sur (+Z), con Y[0] en (37,29,404) y Y[31] en (130,29,404). Los carteles marcan los extremos y cada grupo de cuatro. El montaje quedó con A=80000001, N=31 y ambas palancas de modo apagadas.

| Palanca azul en (78,28,399) | Palanca roja en (82,28,399) | Luces encendidas | Resultado hexadecimal |
|---|---|---|---|
| Apagada | Cualquiera | Solo Y[31] | 80000000 |
| Encendida | Apagada | Solo Y[0] | 00000001 |
| Encendida | Encendida | Las 32 | FFFFFFFF |

A[i] se cambia en (37+3i,17,415). Los cinco mandos de distancia, de peso 1, 2, 4, 8 y 16, están en (12,23,415), (12,23,427), (12,23,442), (12,23,465) y (12,11,486). Se suman los pesos de las palancas encendidas. El origen mundial de laboratorio.schem es (12,8,395). laboratorio.json enumera los pines del panel en coordenadas locales.

## Cómo funciona

Cinco etapas consecutivas desplazan 16, 8, 4, 2 y 1 posiciones. En cada una, el bit correspondiente de N y la señal RIGHT habilitan uno de tres recorridos de redstone. Un recorrido conserva los índices y los otros dos los mueven a izquierda o derecha. Los comparadores en modo resta del selector MUX bloquean las ramas inactivas. Por ejemplo, para N=5 solo se activan los recorridos de 4 y de 1.

El circuito calcula A[31] AND ARITH una vez. Una línea lleva ese bit hasta las posiciones que quedarían vacías al desplazar a la derecha. En la rama izquierda siempre entran ceros. La generación y distribución del relleno ocupa **588 bloques**, medidos al volver a generar la misma geometría sin esa red.

La primera etapa ocupa el piso inferior. Después, los 32 bits suben doce bloques por escaleras de vidrio y las cuatro etapas restantes vuelven en sentido opuesto. La entrada y la salida quedan hacia el norte, a distinta altura. El ascenso de vidrio en cada selector reúne las ramas sin agregar etapas de antorchas al recorrido de datos.

## Interfaz

SHIFT.schem mide **126 × 26 × 92** en X, Y, Z, con 42.410 bloques ocupados y huella de 11.592. El origen local es la esquina mínima (0,0,0). El paso con un bloque libre entre cajas es (127,27,93). Los pines son repetidores. El cable externo se coloca en el bloque vecino por la cara indicada.

| Puerto | XYZ local | Cara y sentido |
|---|---|---|
| A[i] | (24+3i,9,10) | Entra desde el norte hacia +Z |
| N[0] a N[4] | (0,15,9), (0,15,21), (0,15,36), (0,15,59), (0,3,80) | Entran desde el oeste hacia +X |
| RIGHT | (0,9,13) | Entra desde el oeste hacia +X |
| ARITH | (125,5,10) | Entra desde el norte hacia +Z |
| Y[i] | (24+3i,21,0) | Sale al norte hacia −Z |

En EX, A procede del primer operando, N de B[4:0] o I[4:0], RIGHT de la comparación F3=5 y ARITH de ALT. El bus Y alimentará la selección de resultado de ejecución. pines.json contiene cada coordenada, las orientaciones y los orígenes de los montajes.

## Comparación física

Se aplicaron los mismos 5.672 vectores en Redpiler a cada geometría, con un repetidor y una lámpara por salida. El tiempo es el último cambio observado del bus Y en 22 transiciones dirigidas, en ticks de redstone.

| Orden | Pliegue | Caja X × Y × Z | Huella | Bloques | Mayor retardo medido |
|---|---|---|---:|---:|---:|
| 16,8,4,2,1 | Plano | 126 × 14 × 169 | 21.294 | 41.430 | 40 |
| 1,2,4,8,16 | Tras la tercera | 126 × 26 × 113 | 14.238 | 42.410 | 45 |
| 8,1,4,16,2 | Tras la tercera | 126 × 26 × 89 | 11.214 | 42.410 | 42 |
| **16,8,4,2,1** | **Tras la primera** | **126 × 26 × 92** | **11.592** | **42.410** | **41** |

Elegí el orden descendente plegado. Ahorra 9.702 bloques de superficie frente al plano y suma un tick al máximo medido. Ocupa tres bloques más de fondo que el plegado más corto y responde un tick antes en el recorrido más lento ensayado.

| Cambio en el diseño elegido | Ida / vuelta en ticks |
|---|---:|
| A=0 ↔ 80000001, N=0, cualquiera de los tres modos | 34 / 34 |
| Mismo cambio de A, N=31, SLL o SRL | 34 / 34 |
| Mismo cambio de A, N=31, SRA | 39 / 39 |
| N=0 ↔ 31 con A=80000001, SLL | 34 / 37 |
| N=0 ↔ 31 con A=80000001, SRL o SRA | 37 / 37 |
| ARITH apagada ↔ encendida con A=80000000, N=31 y RIGHT encendida | 40 / 40 |
| RIGHT apagada ↔ encendida con A=80000001, N=31 y ARITH apagada | 41 / 41 |

## Captura en una fase EXEC

ensayo.schem mide 127 × 26 × 94 y agrega 174 bloques para mandos y cargas. En captura.schem los 32 pines Y están cableados a un REG de 32 bits y un piso. Los enlaces desplazan lateralmente seis bloques la mitad alta del bus para salvar el distribuidor de reloj del REG. SHIFT está en (1,0,22) y REG en (25,20,12), con el eje Z del registro invertido. El montaje completo mide 127 × 26 × 114 y ocupa 44.057 bloques, 1.647 por encima del chip aislado.

En el motor normal y en Redpiler se comprobaron **5.672 salidas de palabra por motor** contra el modelo del proyecto y una segunda comparación numérica. El barrido incluye cada distancia, cada bit individual, extremos, palabras aleatorias y los cuatro estados de RIGHT y ARITH. En el montaje con REG se aplicaron otras 256 operaciones por motor, con **768 comprobaciones** de Y, de la retención antes del flanco y de Q después del flanco.

En ese ensayo los operandos se mantuvieron estables durante **64 ticks de redstone antes de un único flanco ascendente**. La frecuencia definitiva de la placa depende de integrar los selectores de EX y distribuir su reloj. En el mundo se leyeron también las 32 lámparas con los tres modos y se restauró la demostración inicial.

## Reproducción

Desde chips/SHIFT, con Python 3 y el motor del proyecto:

```sh
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 generar.py --destino /tmp/shift32
python3 laboratorio.py --destino /tmp/shift32
for modo in normal redpiler; do
    for prueba in funcional tiempos captura; do
        python3 verificar.py "$motor" /tmp/shift32 --modo "$modo" --prueba "$prueba"
    done
done
```

Para reproducir la tabla, usar otra carpeta de destino con `--orden descendente --plegar 0`, `--orden ascendente --plegar 3` o `--orden equilibrado --plegar 3`. La variante instalada es la predeterminada. La próxima ficha es **09 · DEC**, el decodificador de instrucciones RV32I.
