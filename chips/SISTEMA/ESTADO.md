# Sistema de inicio · CPU con pantalla y mando

**En la parcela 24 la CPU ejecuta [cursor.bin](../../software/cursor.bin) desde su ROM.** El programa lee ocho entradas del mando con LW y escribe una palabra con SW. Los 2.048 píxeles son cuadrados contiguos de 2 × 2 lámparas. La partida guardada comienza con el primer píxel encendido, a la espera de leer las teclas.

## Probarlo en Minecraft Java 1.20.4

1. Ejecutá `chips/ROM256/servidor/iniciar.sh` desde la raíz y entrá a `127.0.0.1:25565`. El servidor es MCHPRS 0.5.2.
2. Usá **`/tp 12544 79 9.5`** y mirá al sur. Buscá el punto arriba a la izquierda. Si falta parte de la pantalla, subí la distancia de renderizado a 16 chunks.
3. Activá **Izquierda** en (12541,79,12) y **RUN** en (12546,79,12). El bit 0 de PAD habilita el avance hacia la derecha. Al bajar Izquierda, el programa conserva la posición a partir de la próxima lectura. Apagá RUN para pausar el reloj.
4. Con 100 ticks por segundo, un avance cada 21 pulsos tarda unos **181 segundos** en régimen. Para verlo más rápido usá `/rtps 1000` dentro de esta parcela y después `/rtps 100`. A 1.000 ticks efectivos por segundo el avance tardaría 18 segundos. Los tiempos de pared son estimaciones y dependen de la carga del servidor.

El cursor recorre las primeras 32 columnas y vuelve al principio. La [parcela guardada](../ROM256/servidor/world/plots/p24,0) quedó tras 18 flancos, con PC=0x18, PH=0 y RUN apagada. [SISTEMA.schem](SISTEMA.schem) inicia con la pantalla vacía y PC=0. El [laboratorio](laboratorio.schem) contiene la ROM de diagnóstico [bordes.bin](bordes.bin) y se detiene en EBREAK.

Para depurar, apagá RUN y dejá que termine el pulso antes de usar `/tp 12587 297 6.5`. Mirá al sur y abajo. STEP está en (12586,297,9) y RESET en (12590,297,9). A 100 ticks por segundo dejá nueve segundos entre pasos. RESET requiere un flanco y conserva la RAM y la imagen.

## Montaje

El [generador](generar.py) reutiliza [CPU](../CPU/ESTADO.md), [PAD](../PAD/ESTADO.md) y [VIDEO](../VIDEO/ESTADO.md). Instala una ROM de 1 KiB, 256 bytes de RAM y 256 bytes de VRAM. La caja mide **455 × 362 × 504** con soportes y adaptadores. Conserva la planta de la CPU de la parcela 23, de 229.320 bloques. La altura aumenta 184 bloques al alojar la pantalla por debajo. La máquina ocupa 2.206.810 bloques, 1.034.741 más que el laboratorio de CPU con otra ROM. Con el programa de bordes ocupa 2.206.914.

El origen mundial es (12292,8,4), en la esquina mínima local (0,0,0). El paso con aire es (456,363,505). Las tres instancias se trasladan sin giro. [pines.json](pines.json) enumera entradas y sondas en orden desde el bit menos significativo.

| Pieza | Origen local | Interfaz |
|---|---|---|
| CPU | (0,184,0) | RUN en el balcón, STEP y RESET en DEBUG. Se retiran las 40 entradas de prueba de MAP. |
| PAD compacto | (238,70,8) | Palancas al norte, KEYS sale hacia +Z y entra por el sur de MAP. |
| VIDEO | (117,10,84) | Frente hacia −Z. El píxel (c,r) empieza en (307−2c,113−2r,84) y se extiende un bloque en +X y +Y. |

| Señal | Recorrido físico |
|---|---|
| Dirección | Las seis derivaciones de MAP.ADDR[7:2] hacia RAM alimentan VIDEO.AW[5:0]. Los codos siguen el orden X de los pines para evitar cruces en la misma capa. |
| Escritura | LANE.WD[31:0] y BE[3:0] se bifurcan hacia RAM y vídeo. Cuatro repetidores consecutivos en cada línea de control aíslan las bajadas de WD. El tercer byte baja por X=309 para evitar KEYS[3] y KEYS[4]. |
| Permiso | Un comparador recibe STORE y la inversa de VID_SEL en el lateral. VIDEO.WE requiere ambas señales activas. RAM conserva su propio selector. |
| Lectura | VIDEO.Q sale hacia +Z. Cada byte cruza en dos niveles con un par de inversiones y sube a MAP.VID_Q por +Z. MAP dirige RWORD a LANE y la CPU escribe el resultado en RF. |
| Reloj | Una derivación del ramal de RAM baja en escalera hasta VIDEO.CLK. Se compensan las demás ramas con repetidores. Los cinco receptores reciben el flanco 75 ticks después de CLOCK.CLK. |

## Pruebas y tiempos

[verificar.py](verificar.py) usa exclusivamente las entradas físicas. Se probó el cursor con dos lecturas sucesivas de PAD, 1 y 2. La primera movió el punto, la segunda conservó su posición. Se guardó la parcela con el motor normal y se repitió el ensayo al reabrirla. En el laboratorio se comprobó aparte que RESET antes del noveno flanco cancela SW sin encender ninguna lámpara.

El [programa de bordes](programas.py) se ejecutó en MCHPRS normal y Redpiler. Se midieron los 62 pulsos en CTRL, RF, STATE, RAM64 y VIDEO, con 432 ticks en alto y 432 en bajo. Se comprobó la ventana de 24 ticks a ambos lados de cada captura de datos. El ensayo compara las 8.192 lámparas al arrancar, tras las cinco escrituras de vídeo, tras la escritura en RAM y al detenerse.

- SW en 0x200FC enciende la última media fila. SB en 0x200FF apaga los ocho últimos píxeles y LW devuelve 0x00FFFFFF.
- LW en 0x30000 recupera 0xA5. Escribir 0xFFFFFFFF en 0x100FC no altera el vídeo.
- Los patrones 0x80018000, 1 y 0x80018000 en las palabras 14, 15 y 16 cruzan las columnas 15/16 y 31/32 y las filas 7/8. Se leen los tres valores de vuelta.

[medir.py](medir.py) compara el mismo cableado y ROM de bordes con dos longitudes de reloj. Los tiempos cuentan desde la llegada del flanco a los cinco receptores. Se observó una lámpara del último píxel y el retorno RF.WD de las tres lecturas finales. Los márgenes son los observados en esta prueba.

| Período | Bloques de laboratorio | Luz ↑ / ↓ | Último cambio de RF.WD en cada lectura | Margen mínimo |
|---|---:|---:|---:|---:|
| 768 | 2.206.890 | 91 / 93 | 758, 706, 759 | 9 |
| **864** | **2.206.914** | **91 / 93** | **758, 706, 759** | **105** |

La primera distribución de AW, con un desvío al oeste, dejaba el bit 31 de la última carga 16 ticks tarde a período 768. El trazado directo permitió recuperar ese bit. Elegí la opción de 864 porque cubre la ventana probada de 24 ticks y cuesta 24 bloques más.

## Reproducir desde la raíz

Los comandos generan copias temporales. La ejecución del programa dentro de la placa solo requiere redstone.

```sh
set -eu
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/SISTEMA
tmp=$(mktemp -d)
python3 "$dir/generar.py" --destino "$tmp/final"
python3 "$dir/generar.py" --destino "$tmp/corto" --periodo 768
for f in SISTEMA.schem laboratorio.schem pines.json bordes.bin; do
    cmp "$dir/$f" "$tmp/final/$f"
done
for modo in normal redpiler; do
    python3 "$dir/verificar.py" "$motor" "$modo"
    python3 "$dir/verificar.py" "$motor" "$modo" --bordes
    python3 "$dir/verificar.py" "$motor" "$modo" --reset
    python3 "$dir/medir.py" "$motor" "$modo"
    python3 "$dir/medir.py" "$motor" "$modo" --directorio "$tmp/corto"
done
python3 "$dir/verificar.py" "$motor" precarga "$tmp/p24,0"
python3 "$dir/verificar.py" "$motor" lectura "$tmp/p24,0"
python3 pruebas/logica.py
```

El siguiente paso es compilar [grafica.c](../../software/grafica.c), validar el cuadro en la referencia y planificar el encaje de los bancos del perfil juegos. La parcela 24 usa el perfil inicio.
