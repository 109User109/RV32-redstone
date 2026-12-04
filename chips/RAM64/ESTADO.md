# RAM64 · banco de 256 bytes · revisión 1

**64 direcciones de palabra × 32 bits.** La lectura es continua. Una subida de CLK guarda WD en la dirección A si WE está activo. BE[0] habilita los bits 7..0 y BE[3] los bits 31..24. Los bytes deshabilitados conservan su valor. Las celdas están hechas con repetidores y comparadores sobre **hormigón naranja**. El vidrio permite subir las señales entre pisos.

## Probar en Minecraft

En Java 1.20.4, entrá a **127.0.0.1:25565** y usá **`/tp 234 12 260`**. La plataforma naranja tiene carteles y el pasillo frente a ella reúne las palancas de los dos bancos. El montaje está en el plot (0,0), con origen mundial (140,8,265).

| Control | XYZ mundial | Uso |
|---|---|---|
| A[i] | (234,13,266 + 4i) | Dirección local, i de 0 a 5 |
| BANK | (234,11,308) | Bajo selecciona el banco 0; alto selecciona el 1 |
| WE | (234,13,295) | Permite escribir |
| CLK | (234,13,303) | Subir para escribir; bajar para rearmar |
| BE[j] | (234,13 + 16j,299) | Habilitación del byte j |
| WD[8j+k] | (234,9 + 16j,313 + 7k) | Dato a escribir, k de 0 a 7 |
| Lámpara Q[8j+k] | (234,20 + 16j,320 + 7k) | Lectura, ocho luces por altura |

**Prueba rápida de lectura:** dejá A=0 y cambiá solo BANK. En la demostración guardé `11BB3344` en el banco 0 y `89ABCDEF` en el banco 1. El banco 1 también tiene `76543210` en la dirección 63. Se dejó seleccionado el banco 0 con CLK bajo, WE alto, BE=1111 y WD=0.

**Para escribir sin alterar esos ejemplos**, seleccioná A=1 y el banco 0. Con todas las BE encendidas, subí únicamente WD[0], esperá que se asienten las entradas y subí CLK. La primera luz de Q se enciende. Bajá CLK y apagá WD[0]. La luz sigue encendida mientras no vuelvas a escribir esa dirección.

## Circuito y conexión

La variante elegida reparte 16 direcciones y ocho bits por piso. Cuatro pisos cubren las 64 direcciones de cada byte. Los cuatro bytes completan **16 pisos**. Cada fila decodifica sus seis bits de dirección una vez. Esa señal habilita sus comparadores de lectura y alimenta la selección de escritura. El comparador de una celda descarta su dato cuando la fila queda deseleccionada. Un repetidor restaura la señal de salida.

Un repetidor bloqueado lateralmente conserva cada bit. La dirección decodificada, WE, la BE de ese piso y dos copias del reloj con distinto retardo abren una ventana de escritura en la subida de CLK. Al cerrarse, la celda conserva el valor. En la pareja, A, WD, BE y CLK son comunes. BANK dirige WE únicamente al banco elegido y controla el multiplexor de las 32 salidas.

- **RAM64.schem** es el banco integrable. **ensayo.schem** agrega mandos y una lámpara por bit. **pareja.schem** contiene los dos bancos, el selector de escritura y el multiplexor de lectura. Los tres son Sponge v2 para MCHPRS 0.5.2. Los esquemas nuevos arrancan en cero.
- **pines.json** enumera los XYZ de cada bit, los sentidos, las dos transformaciones y las sondas de bloqueo. El origen local es la esquina mínima. Todos los pines del banco están sobre la cara oeste (−X); el cable externo se coloca en x=−1. A, WD, BE, WE y CLK entran hacia +X; Q sale hacia −X.
- En la geometría elegida los pines locales son A[i]=(0,5,1+4i), WE=(0,5,30), CLK=(0,5,38), BE[j]=(0,5+16j,34), WD[8j+k]=(0,1+16j,48+7k) y Q[8j+k]=(0,13+16j,53+7k). La dirección cuenta palabras; en el bus de bytes corresponde a ADDR[7:2]. El selector de la pareja corresponde a ADDR[8].
- En la pareja, el banco 0 tiene origen local (88,0,0) y refleja X. El banco 1 conserva la orientación y tiene origen (100,0,0). Entre caras quedan **11 bloques**, con un paso medido de **100 bloques entre esquinas mínimas en X**. En la salida común, `pinQ` identifica el repetidor y `Q` su lámpara. Para cajas independientes, el paso geométrico con dos bloques de aire es 91/68/105 en X/Y/Z.

## Comparación física y temporal

Medí los tres montajes completos con la misma carga. Las cajas son X × Y × Z; la huella es X × Z. El tiempo de lectura parte de un cambio de dirección, y el de escritura, de la subida de CLK con entradas preparadas. El final es el último cambio del repetidor de salida. La columna BANK mide únicamente el cambio entre bancos con la misma dirección local. Los valores son máximos observados en ticks de redstone. Los máximos de subida y bajada en los pines coincidieron.

| Direcciones por piso | Caja del banco | Huella | Bloques ocupados | Lectura / escritura del banco | Caja de la pareja | Huella | Bloques ocupados | Lectura / escritura / BANK de la pareja |
|---:|---|---:|---:|---:|---|---:|---:|---:|
| 8 | 49 × 130 × 103 | 5.047 | 209.064 | 49 / 50 | 109 × 130 × 105 | 11.445 | 421.076 | 53 / 54 / 24 |
| **16** | **89 × 66 × 103** | **9.167** | **206.560** | **40 / 40** | **189 × 66 × 105** | **19.845** | **415.908** | **44 / 44 / 16** |
| 32 | 169 × 34 × 103 | 17.407 | 206.624 | 44 / 45 | 349 × 34 × 105 | 36.645 | 415.956 | 48 / 49 / 12 |

La pareja elegida reduce un **46 %** la huella respecto de la variante de 32 direcciones por piso y tiene el menor máximo de lectura y escritura de las tres. El cableado, los mandos, la selección y las cargas agregan **2.788 bloques** a las dos piezas. Q[31] llegó a los 44 ticks en las pruebas extremas. Con datos de 32 bits que cambiaron todos a la vez, el desfase máximo entre salidas fue de 10 ticks. La lámpara más tardía se encendió a los 44 y terminó de apagarse a los 46.

**Pulso y margen.** Desde el reloj común, la celda de A=0, bit 0, abrió su bloqueo al tick 9, capturó al 10 y cerró al 13. La de A=63, bit 31, abrió al 25, capturó al 26 y cerró al 29. Para paso manual, mantener A, BANK, WD, BE y WE estables **32 ticks antes y después del flanco** da margen sobre las pruebas. Un tren de 256 escrituras cambió las cinco entradas con CLK todavía alto, seis ticks antes de bajarlo. Pasó con ventanas simétricas de 20, 28 y 32 ticks; con 12 hubo errores. También repetí la ventana de 20 ticks en el motor normal y pasaron las 256 lecturas de control. La salida completa se debe muestrear después del asentamiento. Una carga o longitud de cable distinta requiere medir el nuevo recorrido.

## Escala estimada a 8 KiB

8 KiB requieren **32 bancos**, equivalentes a 16 parejas. Una disposición posible usa dos parejas en X, cuatro en Z y dos niveles en Y. Reservando 12 bloques entre parejas en X, ocho en Z y 12 entre niveles, la envolvente estimada de las parejas y esos canales es **390 × 144 × 444**. Las 16 parejas de ensayo sumarían 6.654.528 bloques ocupados antes de sustituir controles locales y añadir el cableado global. Se midió físicamente una pareja.

Para los 2.048 índices de palabra, A[5:0] identifica la fila, A[6] selecciona el banco de la pareja y A[10:7] elige la pareja. Hay que distribuir WD, BE, reloj y escritura, decodificar las 16 habilitaciones y reunir 16 buses Q. Un árbol binario de retorno tiene cuatro niveles y 15 selectores de 32 bits.

Como presupuesto preliminar para CLK, un distribuidor centrado en planta a la altura de los pines inferiores necesita alcanzar aproximadamente 101 bloques en X, 170 en Z y subir 78 al nivel superior. Con restauración cada 15 bloques horizontales y cada ocho de subida plegada, las tres ramas en serie añaden unos **29 ticks** hasta el pin de la pareja más alejada. A eso se suman la distribución local medida, el ajuste de fases y el retorno. Para el retorno, cuatro niveles del MUX32 ya ensayado añaden al menos ocho ticks de camino de datos con selectores estables, más enlaces. Estas cifras son estimaciones de encaminamiento; el reloj global y el encaje de los demás módulos quedan por medir.

## Verificación reproducible

- Escribí palabras pseudoaleatorias en todas las direcciones ascendiendo y descendiendo, y releí en orden inverso. Cada pareja pasó **1.101 comprobaciones de palabra** con Redpiler. La elegida también pasó las 1.101 con el motor normal de MCHPRS.
- En ambos bancos se probaron las 16 máscaras BE, WE=0, los extremos locales 0/63, los límites entre grupos de pisos y el cambio de dirección, datos y habilitaciones con CLK detenido en alto. Las pruebas de tiempos también conmutaron las seis líneas locales a la vez. El caso `11223344`, WD=`AABBCCDD`, BE=`0100` dio `11BB3344`.
- Un cliente conectado al servidor leyó las 32 lámparas después de una escritura completa, una parcial, una bloqueada por WE y escrituras en el segundo banco. Se verificó el hormigón naranja en el mundo.

Desde esta carpeta, usando Python 3 y el motor de pruebas del proyecto:

```sh
python3 generar.py --destino /tmp/ram64
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 verificar.py "$motor" /tmp/ram64 --modo normal
python3 verificar.py "$motor" /tmp/ram64 --modo redpiler
python3 verificar.py "$motor" /tmp/ram64 --prueba tiempos
python3 verificar.py "$motor" /tmp/ram64 --montaje ensayo --prueba tiempos
python3 verificar.py "$motor" /tmp/ram64 --prueba bloqueo
python3 verificar.py "$motor" /tmp/ram64 --prueba margen --pre 20 --post 20
```

Para repetir las alternativas, generar con `--filas 8` o `--filas 32` y usar los pines de ese directorio. El siguiente módulo del plan es **RF**, el archivo de registros.
