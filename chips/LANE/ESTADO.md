# 15 · LANE con RAM64

**Revisión 1 probada en Minecraft Java 1.20.4 con MCHPRS 0.5.2, normal y Redpiler.** La pieza [LANE.schem](LANE.schem) adapta cargas y escrituras de 8, 16 y 32 bits en orden little-endian. Cada uno de los cuatro pisos de 16 bloques procesa un byte. Sus ocho bits comparten la selección de byte y de mitad. Para extender el signo, cada piso toma el bit superior del byte anterior ya seleccionado.

## Probar en el mundo

Entrá en `127.0.0.1:25565` y usá `/tp 6165 21 8`. Mirá al sur y un poco hacia abajo. La parcela (12,0) abre con la dirección de palabra A=0, OFF=3 y F3=0. Las dos primeras palabras de la RAM contienen `0x80FEFE81` y `0x01237F00`.

- Con **F3[2] apagada**, LB extiende el signo del byte alto. El panel muestra `0xFFFFFF80`. Las tres filas superiores están encendidas y la inferior tiene una luz a la derecha.
- Activá **F3[2]** junto al cartel «Sin signo», en (6166,21,11). Esperá unos tres segundos. LBU devuelve `0x00000080`. Solo queda encendida LD[7].
- Las filas representan los bytes 0 a 3 desde abajo. El bit de menor peso de cada fila está a la izquierda. OFF[0] y OFF[1] eligen el byte. Para volver al inicio, dejá ambas OFF encendidas y las tres F3 apagadas.

El [laboratorio](laboratorio.schem) mide 189 × 66 × 125 y ocupa 235.886 bloques. Su origen mundial es (6148,8,4). El esquema arranca con RAM en cero. Para crear la parcela, el ensayo acciona SD, WE y CLK, comprueba las dos escrituras y deja WE y CLK apagadas. El motor guarda entonces el circuito estable. Se volvió a leer la parcela guardada para comprobar los datos y las lámparas.

## Conectores y montaje

El origen local es (0,0,0). [pines.json](pines.json) contiene XYZ por bit en orden creciente, con las caras y el sentido lógico. El paso para repetir el chip con un bloque de aire es 76 × 65 × 106 en X, Y, Z.

| Cara | Entrada | Salida |
|---|---|---|
| Norte (−Z) | OFF[1:0] y F3[2:0] | |
| Oeste (−X) | SD[31:0] | LD[31:0] |
| Este (+X) | RWORD[31:0] | WD[31:0] y BE[3:0] |

En [integracion.schem](integracion.schem) LANE empieza en (2,0,1) y RAM64 en (78,0,1). Los pines coinciden en Y y Z. **68 repetidores rectos con sus soportes** unen WD, BE y el retorno de Q. Los enlaces ocupan 136 bloques y las cargas de ensayo otros 186. El montaje ocupa 229.505 bloques en 167 × 66 × 106. El de paso 12 ocupa 232.513 en 183 × 66 × 106.

Este montaje prueba un único banco. En la placa, MAP deberá seleccionar la fuente de RWORD en lugar del retorno directo de RAM64. CTRL y la selección de región deben habilitar WE. BE por sí sola indica qué bytes se escribirían.

## Elección y tiempos

El paso interno de 8 ahorra 3.008 bloques y un 17,6 % de superficie frente al de 12. El ancho baja 16 bloques sin cambiar la altura ni el paso de siete bloques entre bits de RAM64.

| Paso | Caja X × Y × Z con soportes | Huella | Ocupados |
|---|---|---|---|
| 8, elegido | 75 × 64 × 105 | 7.875 | 22.623 |
| 12 | 91 × 64 × 105 | 9.555 | 25.631 |

Máximos observados de subida / bajada en ticks de redstone, de palanca a pin de salida. Los dos motores coincidieron. Se muestreó cada tick durante 150 ticks en la pieza y 170 con RAM64.

| Camino | Paso 8 | Paso 12 |
|---|---|---|
| RWORD → LD | 87 / 87 | 88 / 88 |
| SD → WD | 36 / 36 | 37 / 37 |
| OFF → LD | 91 / 91 | 91 / 91 |
| F3 → LD | 84 / 65 | 86 / 67 |
| F3 → BE | 40 / 39 | 41 / 39 |
| F3 → WD | 51 / 51 | 50 / 50 |
| A de RAM64 → LD | 123 / 122 | 124 / 123 |

El recorrido de lectura ensayado entra en el período de 768 ticks de COMMIT. Falta medir el camino completo con MAP, la selección de escritura y RF.

Cada variante pasó en cada motor 480 casos contra `pack` y `unpack` y 112 transiciones cronometradas. Con RAM64 se verificaron 198 escrituras, seis flancos con WE inhibida, 498 lecturas y 26 cambios entre A=0 y A=63. Se leyó la palabra completa antes y después de cada escritura, con barrido de las 64 direcciones. Cinco flancos inhibidos corresponden a accesos desalineados. En estos casos el ensayo fija WE=0.

[Mediciones directas](tiempos_normal.json) · [Redpiler](tiempos_redpiler.json) · [RAM64](ram_normal.json) · [RAM64 con Redpiler](ram_redpiler.json)

## Reproducción desde la raíz

```sh
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
dir=chips/LANE
tmp=$(mktemp -d)
python3 "$dir/generar.py"
python3 "$dir/montar.py"
python3 "$dir/laboratorio.py"
python3 "$dir/generar.py" --paso 12 --destino "$tmp/ancha"
python3 "$dir/montar.py" "$tmp/ancha"
for modo in normal redpiler; do
  for carpeta in "$dir" "$tmp/ancha"; do
    python3 "$dir/verificar.py" "$motor" "$modo" "$carpeta"
    python3 "$dir/probar_ram.py" "$motor" "$modo" "$carpeta"
  done
  python3 "$dir/probar_panel.py" "$motor" "$modo"
done
python3 "$dir/probar_panel.py" "$motor" normal "$tmp/p12,0"
```

Sigue [16 · MAP](../../fichas/16-MAP.md). Comenzar con cuatro fuentes de lectura distinguibles y comprobar los límites instalados antes de conectar un banco.
