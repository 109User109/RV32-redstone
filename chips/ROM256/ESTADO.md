# ROM256 · revisión 1

Banco combinacional de 256 palabras de 32 bits para Java 1.20.4 y MCHPRS 0.5.2. La versión elegida usa ocho pisos de 32 palabras. La pareja ocupa **159 × 35 × 98** bloques y su lámpara más lejana se asentó en **29 ticks de redstone** en los ensayos. El banco solo, con la misma carga de lámpara, tardó **26 ticks**.

## Entrar y probar

En Minecraft Java 1.20.4, usar conexión directa a **127.0.0.1:25565** desde esta computadora. El montaje está en el plot (0,0), en creativo. La aparición está sobre la pasarela en (128,128,128). Las ocho palancas inferiores avanzan hacia el sur, con A[0] primero. La palanca de arriba selecciona el banco. Los carteles de las lámparas marcan el bit de menor peso de cada grupo de cuatro.

| Elemento en el mundo | Coordenadas (X,Y,Z) |
|---|---|
| Origen de pareja.schem, sin rotación | (49,122,131) |
| A[i], i de 0 a 7 | (128,127,132 + 4i) |
| A[8], selector | (128,156,162) |
| Lámpara Q[i], i de 0 a 31 | (128,153,166 + 2i) |

Con todas las palancas bajas, Q muestra `01234567`. Subir solo A[0] da `B585E9FF`. Volver a bajar A[0] y subir solo A[8] da `FEDCBA98`. La parcela está configurada a 100 RTPS. Para volver al frente del chip se puede usar `/tp 128 128 128`. Si se cierra el servicio, `./servidor/iniciar.sh` lo vuelve a levantar con su mundo guardado.

## Pieza y conectores

`ROM256.schem` contiene el primer patrón denso. `ROM256_B.schem` contiene el segundo. `cursor.schem` contiene los 44 bytes del cursor seguidos por 980 bytes cero. Los tres tienen la misma interfaz. `pareja.schem` es el montaje independiente con los dos patrones densos, nueve palancas, selección y 32 lámparas.

El origen local es la esquina mínima (0,0,0). +X es este y +Z es sur. Las coordenadas apuntan al **bloque repetidor del pin**. El vecino externo de todos los pines está una posición al oeste. Los índices completos y la transformación de cada instancia están en `pines.json`.

| Puerto de un banco | Coordenadas locales | Sentido |
|---|---|---|
| A[i], i de 0 a 7 | (0,5,1 + 4i) | Entrada desde el oeste, flujo +X |
| Q[i], i de 0 a 31 | (0,32,35 + 2i) | Salida hacia el oeste, flujo −X |

A cuenta palabras. Q[0] es el bit menos significativo del byte de menor dirección. Para leer desde una dirección de byte alineada se conecta ADDR[9:2] a A[7:0]. En la pareja de prueba, ADDR[10] equivale al selector A[8]. La lectura es asíncrona. Se puede capturar la palabra después de que se asiente.

El decodificador distribuye cada literal de dirección por un carril compartido. Si un bit de la fila difiere, una antorcha activa la línea de descarte. Solo en la fila seleccionada quedan encendidas las antorchas de los bits programados a uno. Los 32 carriles inferiores recogen esos bits. Escaleras de vidrio con polvo llevan la dirección y el retorno entre pisos con una regeneración cada dos pisos. Dos ramas aisladas por bit combinan las salidas de los bancos según A[8].

## Tamaño y tiempo

Todas las parejas se generaron completas con los mismos binarios, selector y lámparas. La huella es X × Z. Los bloques ocupados incluyen soportes, vidrio, mandos, aislamiento y lámparas. La pasarela del mundo queda fuera del esquema de ensayo.

| Palabras por piso × pisos | Pareja X × Y × Z | Huella | Bloques ocupados | Última subida / bajada en Q[31], ticks |
|---|---|---:|---:|---:|
| 8 × 32 | 63 × 131 × 98 | 6.174 | 247.786 | 35 / 36 |
| 16 × 16 | 95 × 67 × 98 | 9.310 | 226.314 | 29 / 30 |
| **32 × 8** | **159 × 35 × 98** | **15.582** | **216.546** | **29 / 29** |
| 64 × 4 | 287 × 19 × 98 | 28.126 | 212.658 | 35 / 35 |
| 128 × 2 | 543 × 11 × 98 | 53.214 | 211.724 | 50 / 50 |
| 256 × 1, matriz plana | 1.055 × 7 × 98 | 103.390 | 212.474 | 82 / 82 |

El plegado elegido reduce la huella un **84,9 %** y el peor retardo observado un **64,6 %** frente a la pareja plana. Usa 4.072 bloques ocupados adicionales. La variante de 16 palabras por piso ahorra otro 40,3 % de planta respecto de la elegida, a costa de 32 bloques más de altura y un tick adicional de bajada. La de 64 usa un 2 % menos de volumen envolvente que la elegida, con seis ticks más de espera. Las parejas de 128 y 256 exceden los 512 bloques de ancho de un plot estándar.

Cada banco elegido mide **74 × 34 × 98**, con huella de 7.252. El banco A ocupa 107.748 bloques y el B, 107.806. El montaje agrega **992 bloques** de conexión y ensayo. Los bancos se enfrentan con 11 bloques entre caras y 85 bloques entre esquinas mínimas en X. La instancia izquierda refleja X sobre su origen local (73,0,0) del montaje y la derecha conserva los ejes en (85,0,0). Para reservar cajas independientes con dos bloques de aire, los pasos geométricos en X/Y/Z son 76/36/100. La unión ensayada es la pareja en X.

## Verificación

El banco de ensayo Rust abre el Sponge con el lector de MCHPRS v0.5.2, actualiza los bloques y deja estabilizar el estado inicial. Actúa sobre las palancas y lee las 32 lámparas. Los valores esperados de A y B proceden por separado de sus CSV. Se probaron los cuatro extremos y una permutación de las 512 direcciones, con ventana de 120 ticks por lectura. Para latencia, Redpiler toma una muestra de cada lámpara por tick. La tabla indica el último cambio observado de cada polaridad, incluidos transitorios, desde el cambio de dirección. Q[31] es la salida físicamente más alejada en Z. Los mismos máximos se observaron sobre el conjunto de las 32 salidas.

- **Pareja densa:** 512/512 direcciones correctas con el motor normal y 512/512 con Redpiler. Las palabras en 000, 0FF, 100 y 1FF fueron 01234567, 89ABCDEF, FEDCBA98 y 76543210.
- **Servidor en vivo:** un cliente Java de protocolo 1.20.4 recorrió las 512 direcciones en código Gray. Cambió una palanca por vez, avanzó el tiempo del plot con `/radv 80` y reconstruyó cada palabra leyendo los 32 estados de lámpara recibidos por red. Las 512 coincidieron con los CSV y la última lectura dejó todas las palancas bajas.
- **Banco individual:** 256/256 correctas con palancas y una lámpara por bit. Última subida y bajada en Q[31] a los 26 ticks. La selección y salida común de la pareja agregaron tres ticks al máximo observado.
- **Cursor:** se ensayó el cursor en A y el patrón denso en B. Las 512 lecturas coincidieron. La dirección 0 entrega 000200B7 y las últimas 245 palabras del cursor valen cero.

Los máximos corresponden a las transiciones ensayadas. Se verificaron todas las direcciones de lectura. Para diseñar el reloj de otro módulo haría falta medir la carga y el cableado de ese módulo.

## Repetir o cambiar la imagen

Ejecutar desde esta carpeta. El generador requiere Python 3.10 o posterior y usa la biblioteca estándar. Recibe de 0 a 1.024 bytes y completa con ceros. Una imagen nueva con la geometría por defecto conserva los pines.

```sh
python3 generar.py --destino /tmp/rom256-densa
python3 generar.py --imagen ../../software/cursor.bin --destino /tmp/rom256-cursor
motor=$(./compilar-motor.sh | tail -n 1)
python3 verificar.py "$motor" /tmp/rom256-densa --normal
python3 verificar.py "$motor" /tmp/rom256-densa
python3 verificar.py "$motor" /tmp/rom256-densa --solo
python3 verificar.py "$motor" /tmp/rom256-cursor --cursor
```

Para repetir una variante, pasar `--filas 16`, `32`, `64` u otro valor admitido a `generar.py` y usar su directorio como entrada de `verificar.py`. Cambiar la geometría cambia los pines de Q en altura. Para pegar otra copia en un espacio libre del servidor, usar `//load pareja.schem` y `//paste -au`.
