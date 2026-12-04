# RF · Banco de registros RV32 · revisión 1

El chip expone 32 registros de 32 bits. RS1 elige la palabra que aparece en A y RS2 elige B. Al subir CLK con WE activo, el registro RD toma WD. Los dos lectores pueden apuntar a la misma palabra, incluida la de destino. x0 siempre lee cero. Se construyeron 992 celdas de almacenamiento para x1 a x31. Los soportes son de hormigón verde lima y las subidas de control usan vidrio. Minecraft Java 1.20.4, MCHPRS 0.5.2, Sponge v2.

## Entrar y usar el montaje

Servidor local `127.0.0.1:25565`, plot (0,0). El montaje de prueba tiene origen mundial (340,8,265), sin rotación. Los mandos están en el oeste, junto a `/tp 336 9 266`. Las lámparas están en el este, junto a `/tp 480 9 316`. Hay carteles por puerto y marcas cada cuatro bits. Las palancas de un bus aumentan de peso hacia +Z. Para los datos y las luces, el segundo grupo de 16 está doce bloques más arriba.

Se dejó x1 con AAAAAAAA y x31 con 55555555, RS1=1, RS2=31, WE=0 y CLK abajo. En el panel oeste, RS1[0] está en (340,17,268). Apagalo para que A muestre cero y B siga mostrando 55555555. Volvé a encenderlo para recuperar la lectura anterior. Para escribir otra palabra, prepará RD y WD, activá WE, esperá el asentamiento y subí CLK. Bajalo para rearmar y desactivá WE al terminar.

## Circuito y pines

Cada fila se dedica a un registro escribible. En la variante elegida los primeros 16 bits están en el grupo inferior y los otros 16 en el superior. Cada grupo tiene tres planos. El inferior contiene WD, el decodificador de RD, el pulso de escritura y los repetidores que guardan los bits. Un repetidor lateral bloquea cada celda salvo cuando coinciden RD, WE y la ventana de la subida de CLK. Dos caminos de reloj con retardos diferentes forman la ventana. Un tramo vertical de antorchas entrega el mismo dato a los otros dos planos, con igual polaridad. Cada plano de lectura decodifica su propia dirección. Un comparador en resta por celda y lector permite que solo la fila elegida alimente su salida. Al seleccionar x0, el puerto que lo lee devuelve cero. x0 carece de fila de escritura.

La pieza integrable es `RF.schem`. El origen local es la esquina mínima (0,0,0). Todos los puntos de la tabla son repetidores. En la cara oeste, el primer bloque de cable se coloca en x=−1. En el este, en x=135. Los índices empiezan en el bit menos significativo. Para WD, A y B, g es la parte entera de i/16 y k es el resto de i/16.

| Puerto | Coordenada local (X,Y,Z) | Hacia dónde va el cable |
|---|---|---|
| RD[i], i de 0 a 4 | (0,5,1+6i) | DEC entra por el oeste |
| RS1[i] | (0,9,3+6i) | DEC entra por el oeste |
| RS2[i] | (0,13,5+6i) | DEC entra por el oeste |
| WE | (0,5,32) | CTRL.RF_WE entra por el oeste |
| CLK | (0,5,36) | CLOCK.CLK entra por el oeste |
| WD[i], i de 0 a 31 | (0,1+12g,45+5k) | El selector de LANE.LD y STATE.TMP entra por el oeste |
| A[i] | (134,5+12g,51+5k) | Sale hacia EX.A por el este |
| B[i] | (134,9+12g,51+5k) | Sale hacia EX.B y STATE.B por el este |

A[i] y B[i] están en la misma columna Z y a cuatro bloques de altura entre sí. Los dos buses pueden continuar rectos hacia el este. La pieza mide 135 × 26 × 127 incluyendo soportes. El paso geométrico con un bloque libre es (136,27,128). La ubicación final de EX y STATE determinará las distancias externas, el ramal de B y sus retardos.

En `ensayo.schem` el origen del chip es (1,0,0). Cada salida atraviesa un repetidor externo y enciende su propia lámpara. Las 49 entradas tienen palancas externas. La caja con estos conectores es 138 × 26 × 127 y contiene 121.027 bloques, 290 más que la pieza. El archivo `pines.json` enumera cada pin, punto de mando y sonda. Los carteles y las dos pasarelas se agregaron al montaje del servidor.

## Comparación física

La versión de 32 columnas lleva toda la palabra en una fila horizontal. Las demás reparten las mismas columnas entre dos, cuatro u ocho grupos superpuestos. Se probó primero un RF pequeño de cuatro registros lógicos y 32 bits con los dos lectores. Para comparar los cuatro RF completos se aplicaron los mismos vectores con un repetidor y una lámpara por cada salida.

| Columnas × grupos | Caja del chip X × Y × Z | Huella X × Z | Bloques ocupados | Lectura A/B subida y bajada | Escritura hasta A / B | WE hasta x31 |
|---|---|---:|---:|---|---|---:|
| 4 × 8 | 135 × 98 × 67 | 9.045 | 220.646 | 32 / 31 | 34 / 36 | 23 |
| 8 × 4 | 135 × 50 × 87 | 11.745 | 154.040 | 27 / 26 | 29 / 31 | 17 |
| **16 × 2** | **135 × 26 × 127** | **17.145** | **120.737** | **27 / 26** | **29 / 31** | **14** |
| 32 × 1 | 135 × 14 × 207 | 27.945 | 104.128 | 32 / 31 | 34 / 36 | 13 |

Tiempos en ticks de redstone. La lectura mide x0 ↔ x31 en ambos lectores simultáneamente, con todos los bits cambiando. La escritura mide desde la subida común de CLK hasta que se asienta el último de los 32 pines A o B de x31, tanto al escribir unos como al escribir ceros. WE se midió en su antorcha de inhibición de la fila x31 en el último grupo, en ambos sentidos. En el diseño elegido, el bloqueo de la celda de x31[31] se abrió al tick 23 y cerró al 27. Los tiempos del chip terminan en el pin de salida y el ensayo mantiene conectada la carga externa durante la medición.

Elegí 16 columnas por la velocidad de lectura y escritura, el tiempo de distribución de WE y la altura. Frente a ocho columnas ocupa 33.303 bloques menos y usa 24 bloques menos de altura, con 5.400 bloques más de superficie. Frente a la fila de 32 columnas reduce la huella en 10.800 y la lectura de subida en cinco ticks. Los máximos corresponden a los cambios ensayados. La frecuencia completa de CPU dependerá del circuito de ejecución y del retorno de datos.

## Pruebas y reproducción

- El prototipo x0–x3 pasó 136 comprobaciones de palabra. En los RF completos se recorrieron las 1.024 parejas ordenadas de RS1 y RS2 sobre contenidos distintos, y se comprobaron x0, x31, RD coincidente con uno o ambos lectores, WE=0 y el reloj sostenido alto mientras cambian datos, direcciones y habilitación.
- El RF elegido pasó 2.880 comprobaciones funcionales en el motor normal y otras 2.880 en Redpiler. El verificador lee los valores antiguos directamente en los pines en el flanco y el resultado posterior en las lámparas. Ambos motores coincidieron en los tiempos de la tabla.
- Para el margen de escritura se mantuvieron las entradas estables 32 ticks antes y después de la subida. Un tren de 128 escrituras cambió RD, WD y WE mientras el reloj seguía alto. Se contrastaron 512 palabras durante la prueba en cada uno de los dos motores. Los márgenes describen esta carga.
- En el servidor un cliente accionó las palancas y leyó las 64 lámparas. Distinguió x1 de x31, leyó x31 en ambos puertos y volvió a x0 en A mientras B siguió devolviendo x31.

Desde este directorio, con Python 3 y el motor incluido en el proyecto:

```sh
python3 generar.py --registros 4 --destino /tmp/rf4
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 verificar.py "$motor" /tmp/rf4 --modo normal
python3 generar.py --destino /tmp/rf32
python3 verificar.py "$motor" /tmp/rf32 --modo normal
python3 verificar.py "$motor" /tmp/rf32 --modo redpiler
python3 verificar.py "$motor" /tmp/rf32 --prueba tiempos
python3 verificar.py "$motor" /tmp/rf32 --prueba margen --pre 32 --post 32
```

Para reproducir las variantes, generar con `--columnas 4`, `8`, `16` o `32` en carpetas separadas. La siguiente ficha del plan es **06 · ADD**, el sumador/restador de 32 bits.
