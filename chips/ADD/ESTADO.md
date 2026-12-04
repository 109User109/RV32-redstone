# ADD · Sumador y restador RV32 · revisión 1

El chip de hormigón morado suma dos palabras de 32 bits con SUB=0 y resta B de A con SUB=1. Y entrega los 32 bits bajos. La operación es combinacional. Se construyó en redstone de Java 1.20.4 para MCHPRS 0.5.2. Los tres esquemas usan Sponge v2.

## Entrar al servidor

Servidor local `127.0.0.1:25565`, plot (0,0). Para ir al panel de entrada usá `/tp 340 18 408`. La palanca SUB está en (340,21,411). Se dejó A=7FFFFFFF, B=00000001 y SUB apagada. En la pasarela de salida superior, junto a `/tp 390 105 452`, la lámpara Y[31] está en (390,105,449).

Al entrar, Y vale 80000000 y solo está encendida Y[31]. Al subir SUB, Y pasa a 7FFFFFFE. Quedan encendidas Y[1] a Y[30]. Volvé a bajar SUB para restaurar la demostración. Hay pasarelas y carteles en ambas caras, con el índice de cada bit. El origen mundial del montaje es (340,8,410).

## Cómo calcula

El control SUB llega a los siete pisos y al acarreo inicial C0. Cada celda combina A, B y SUB. Calcula el equivalente a B′ = B XOR SUB y obtiene las señales P = A XOR B′ y G = A AND B′. La selección de B y su complemento está incorporada en las filas de antorchas que producen P y G. Cada bit de salida es P XOR C. Un comparador y un repetidor implementan el camino del acarreo, que cumple C siguiente = G OR (P AND C).

En la resta, B se complementa y C0 aporta el uno necesario para el complemento a dos. Si todos los bits de un piso propagan, el acarreo entrante llega al piso siguiente por la subida de vidrio. En los otros casos se elige el acarreo generado dentro del piso. La selección aísla también la ruta lenta cuando baja la señal. El acarreo que saldría del bit 31 se descarta.

Para cuantificar la resta, el generador cuenta una segunda geometría con el mismo plegado, las mismas salidas y la suma fijada. Las filas adicionales para B′, la red común de SUB y la alimentación de C0 agregan **5.771 bloques ocupados** en total. Al conmutar solo SUB con A=B=0 se observó actividad transitoria en Y, aunque el resultado final es cero en ambos modos. Conviene capturar Y después del asentamiento. Para PC+4 se puede fijar B=4 y SUB=0. Para PC+inmediato se presenta el inmediato en B y se deja SUB=0.

## Interfaz física

El origen local es la esquina mínima (0,0,0). La caja de la pieza integrable, incluidos soportes y distribución de control, es **69 × 110 × 37** en X,Y,Z. El paso con un bloque libre entre cajas es (70,111,38). pines.json enumera los XYZ en orden lógico desde el bit 0. Para el cable externo de A y B se usa z=−1, para Y se usa z=37 y para SUB se usa x=−1.

| Puerto | Repetidor local | Conexión lógica |
|---|---|---|
| A[i] | (10+12k, 11+16d, 0), cara norte | Primer operando de ejecución |
| B[i] | (14+12k, 11+16d, 0), cara norte | Segundo operando, tras la selección de registro o inmediato |
| SUB | (0,13,0), cara oeste | Control de resta activo en uno |
| Y[i] | (13+12k, 1+16d, 36), cara sur | Resultado hacia la selección de ejecución |

El piso d se cuenta desde cero, de abajo hacia arriba. Abarca sucesivamente los índices **0–2, 3–7, 8–12, 13–17, 18–22, 23–27 y 28–31**. k cuenta desde cero dentro del piso. La menor longitud en los extremos acorta el camino desde el primer acarreo hasta el bit de signo.

## Área y retardo medidos

Cada variante de 32 bits recibió los mismos 1.344 vectores, un repetidor externo y una lámpara en cada salida. Los tiempos se midieron tick por tick en los 32 pines Y con la carga conectada. Las dos columnas del acarreo corresponden a subir y bajar B[0] con A=FFFFFFFF y SUB=0. El máximo es el mayor asentamiento observado en las diez transiciones dirigidas de la prueba de tiempos. La huella es X × Z.

| Organización | Caja X × Y × Z | Huella | Bloques ocupados | Acarreo ida / vuelta | Máximo observado |
|---|---|---:|---:|---:|---:|
| Propagación simple, plana | 388 × 14 × 37 | 14.356 | 17.372 | 75 / 75 | 82 |
| Grupos de hasta 4 | 57 × 126 × 37 | 2.109 | 20.502 | 55 / 55 | 61 |
| **Grupos de hasta 5** | **69 × 110 × 37** | **2.553** | **20.365** | **50 / 49** | **57** |
| Grupos de hasta 6 | 81 × 94 × 37 | 2.997 | 20.228 | 50 / 50 | 57 |
| Grupos de hasta 7 | 93 × 78 × 37 | 3.441 | 19.939 | 52 / 51 | 59 |
| Grupos de hasta 8 | 105 × 62 × 37 | 3.885 | 19.650 | 62 / 58 | 68 |

La variante elegida comparte el mejor máximo observado con la de seis y ocupa 444 bloques menos de superficie. Frente a la cadena simple, reduce la huella un 82,2 %, usa 2.993 bloques más y lleva el acarreo completo de 75 a 50 ticks de redstone en la ida. El barrido adicional de sumas y restas inició el acarreo o préstamo en cada una de las 32 posiciones. Los máximos de ese barrido fueron 56 ticks para bits que terminaron altos y 51 para bits que terminaron bajos.

## Montajes y pruebas

- **ADD.schem** es la pieza integrable. **ensayo.schem** tiene las 65 palancas y las 32 lámparas con su repetidor de carga. Mide 70 × 110 × 40 y suma 226 bloques externos. Los carteles y las pasarelas están en el montaje del servidor.
- **pareja.schem** conecta Y del primer ADD a A del segundo por 32 enlaces rectos. Los chips se colocan en (1,10,1) y (4,0,40) del montaje. La diferencia de altura alinea los buses. Cada enlace usa un repetidor y un tramo de polvo. Las restas se controlan por separado y la segunda salida también alimenta una celda REG con EN y CLK que permite capturar Y[31]. El reloj es de la carga. La caja de la pareja es 73 × 120 × 88 con 41.281 bloques ocupados, 551 más que las dos piezas. En cuatro transiciones que encadenaron ambos ADD, el pin final se asentó entre 63 y 83 ticks.
- El prototipo de cuatro bits pasó las 512 combinaciones de A, B y SUB. La pieza elegida de 32 bits pasó 1.344 comparaciones en el motor normal y otras 1.344 en Redpiler. Incluyen FFFFFFFF+1=0, 0−1=FFFFFFFF, 7FFFFFFF+1=80000000 y 512 pares pseudoaleatorios probados tanto en suma como en resta.
- La pareja pasó 384 comprobaciones con cada motor, incluidos el resultado completo, la conservación del signo antes del flanco y su captura habilitada. Un cliente conectado al servidor también verificó las 32 lámparas en los tres casos límite y en 7FFFFFFF−1=7FFFFFFE.

## Reproducción

Desde esta carpeta, con Python 3 y el motor del proyecto

```sh
motor=$(../ROM256/compilar-motor.sh | tail -n 1)
python3 generar.py --ancho 4 --grupo 2 --destino /tmp/add4
python3 verificar.py "$motor" /tmp/add4 --modo normal
python3 generar.py --destino /tmp/add32
python3 verificar.py "$motor" /tmp/add32 --modo normal
python3 verificar.py "$motor" /tmp/add32 --modo redpiler
python3 verificar.py "$motor" /tmp/add32 --prueba tiempos
python3 verificar.py "$motor" /tmp/add32 --prueba barrido
python3 verificar.py "$motor" /tmp/add32 --prueba pareja
python3 verificar.py "$motor" /tmp/add32 --prueba tiempos-pareja
```

Para repetir la comparación plana, usar `--grupo 1 --no-plegado`. Para las otras filas se cambia `--grupo` y se conserva el plegado. La siguiente ficha es **07 · CMP**, el comparador de enteros.
