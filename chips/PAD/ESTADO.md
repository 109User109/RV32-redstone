# 21 · PAD de ocho entradas

**En Java 1.20.4, entrá a `127.0.0.1:25565` y usá `/tp 9861.5 68 10.5`.** Mirá al sur y hacia abajo. Activá **Izquierda**, la primera palanca de la izquierda. Levantá la vista hacia el recuadro bajo RV32. El punto avanza hacia la derecha y vuelve al inicio después de 32 posiciones. Desactivá la palanca para detenerlo. El paso en curso puede terminar. Usá 16 chunks de distancia de renderizado para ver el panel completo.

![Las 8.192 lámparas leídas al abrir la parcela 19](visor.svg)

El laboratorio usa VIDEO revisión 2 con 64 × 32 píxeles de 2 × 2 lámparas contiguas. La interfaz de PAD se conserva.

## Dos montajes con el mismo mando

- La [parcela (19,0)](../ROM256/servidor/world/plots/p19,0) conecta el bit 0 de PAD a RUN de un [CLOCK](../CLOCK/ESTADO.md) de demostración. Cada pulso guarda en [VIDEO](../VIDEO/ESTADO.md) una rotación de la palabra 30, en 0x20078. El bit 31 vuelve al 0. Las otras siete palancas tienen testigos independientes. La imagen está cargada por las entradas físicas. El cursor funciona con redstone y su período nominal es de 320 ticks, unos 3,2 segundos a 100 ticks/s.
- El [montaje de bus](integracion.schem) conecta los ocho bits de PAD directamente a [MAP](../MAP/ESTADO.md). En COMMIT de LW, dirección 0x30000, RWORD entrega el mando en los ocho bits bajos y ceros en los otros 24. Este banco permite verificar la lectura antes de conectar el resto de la CPU. La ejecución de `cursor.bin` todavía se prueba en el modelo lógico.

## Interfaz física · revisión 1

[PAD.schem](PAD.schem) tiene origen local en la esquina mínima (0,0,0). Las palancas BOTONES miran al norte, en Y=1 y Z=0. De izquierda a derecha mirando al sur queda el orden de bits de la tabla. Los repetidores KEYS salen al sur (+Z), en Y=1 y Z=8, con X=14−2i. Los soportes y carteles están incluidos. El paso con un bloque de aire es 16 en X, 4 en Y y 10 en Z. [Coordenadas completas](pines.json)

| Bit | Entrada | Máscara | X local de la palanca | X mundial en la parcela 19 |
|---:|---|---|---:|---:|
| 0 | Izquierda | 0x01 | 11 | 9865 |
| 1 | Derecha | 0x02 | 10 | 9864 |
| 2 | Arriba | 0x04 | 9 | 9863 |
| 3 | Abajo | 0x08 | 8 | 9862 |
| 4 | A | 0x10 | 6 | 9860 |
| 5 | B | 0x20 | 5 | 9859 |
| 6 | Start | 0x40 | 4 | 9858 |
| 7 | Select | 0x80 | 3 | 9857 |

Todas las palancas del balcón están en Y=67 y Z=11. Los testigos están en (9868−2i,67,20). El [laboratorio](laboratorio.schem) mide 260 × 146 × 380, ocupa 985.646 bloques y comienza en (9732,8,4). PAD se ubica en (122,58,7), VIDEO en (2,8,90) y CLOCK en (112,2,368). Las bajadas del retorno quedan detrás de la pantalla. El esquema suelto arranca vacío. La parcela se guarda con las ocho palancas del jugador apagadas y el punto en la columna 0 de la fila 15.

## Comparación y verificación

Ambas variantes se probaron con ocho lámparas y luego con la misma carga de MAP. La fila de paso 2 ocupa menos planta y responde antes. Elegí el paso 1 porque reduce la distancia entre las palancas extremas de 14 a 8 bloques y deja los ocho controles al alcance desde el centro en creativo. El hueco central separa direcciones y acciones. Las pistas se abren en espejo hasta el paso de MAP sin subir de nivel.

| Paso entre mandos | Caja de PAD | Huella | Bloques | PAD con banco de MAP | Huella | Bloques | KEYS ↑ / ↓ | RWORD ↑ / ↓ |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 2 | 15 × 3 × 3 | 45 | 40 | 211 × 64 × 187 | 39.457 | 29.179 | 1 / 1 | 23 / 23 |
| **1** | **15 × 3 × 9** | **135** | **160** | **211 × 64 × 193** | **40.723** | **29.299** | **6 / 6** | **28 / 28** |

Tiempos máximos observados en ticks de redstone desde la palanca, con dirección y permisos estables. En el [ensayo](ensayo.schem) de 15 × 3 × 10, los ocho testigos añaden ocho bloques y tardan 6 / 8 ticks en encenderse y apagarse. La integración reemplaza ocho palancas y sus soportes por PAD, con un aumento neto de 144 bloques. Se giró el mando 180° sobre Y. Su caja empieza en (144,8,184). Los repetidores de salida en (144+2i,9,184) alimentan los pines de MAP en Z=183 del banco. El MAP sin cargas empieza dos bloques antes en Z local.

En MCHPRS 0.5.2 [normal](tiempos_normal.json) y [Redpiler](tiempos_redpiler.json) se verificaron 269 vectores por montaje, variante y motor. Incluyen los 256 valores, bit caminante, Izquierda+A = 0x11 y Start+Select = 0xC0. También se probaron LB, LH, LBU, LHU, SW, desalineación, dirección vecina y recuperación con LW. En el visor se comprobaron 32 avances, tres pausas, vuelta al inicio y conservación de los demás píxeles en ambos motores y al releer la parcela.

## Duración de la entrada

PAD entrega niveles. Conviene dejar la palanca activa hasta observar la respuesta. [cursor.py](cursor.py) toma 37 lecturas físicas de RWORD y las reproduce en el modelo con [cursor.bin](../../software/cursor.bin). El programa lee una vez cada siete instrucciones, 21 microciclos, y avanza una posición por lectura con el bit 0 activo.

Con el período previsto de 768 ticks, la separación entre lecturas es **16.128 ticks**. Para garantizar que una lectura encuentre un pulso de fase desconocida, sostenerlo más de un intervalo de sondeo más el margen de captura. Como referencia, con 24 ticks a cada lado serían más de 16.176 ticks, unos 162 segundos a 100 ticks/s. Es una estimación para la CPU en marcha continua. Hay que medir el margen final con el cableado y el reloj instalados. En modo paso se debe mantener el nivel hasta el COMMIT de la carga.

## Reproducción

Desde la raíz se regeneran las variantes, se prueba el perfil elegido y se guarda una parcela temporal.

```sh
set -eu
motor=$(bash chips/ROM256/compilar-motor.sh)
dir=chips/PAD
tmp=$(mktemp -d)
python3 "$dir/generar.py" --paso 2 --destino "$tmp/ancho"
python3 "$dir/generar.py"
python3 "$dir/laboratorio.py"
for modo in normal redpiler; do
  python3 "$dir/verificar.py" "$motor" "$modo" --directorio "$tmp/ancho"
  python3 "$dir/verificar.py" "$motor" "$modo"
  python3 "$dir/cursor.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" redpiler
python3 "$dir/probar_panel.py" "$motor" normal --guardar "$tmp/p19,0"
python3 "$dir/probar_panel.py" "$motor" normal --leer "$tmp/p19,0"
```

Sigue [22 · DEBUG](../../fichas/22-DEBUG.md). Empezar por STEP, RUN y RESET sobre la placa de [CTRL](../CTRL/ESTADO.md). Verificar el arranque y la parada con la ROM de diagnóstico.
