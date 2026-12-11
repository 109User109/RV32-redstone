# Cruces de un bloque de desnivel para EX

En la parcela **(3,0)** se puede probar el cruce simple y, trece bloques al este, dos buses de cuatro bits. En Minecraft Java 1.20.4 entrá a `127.0.0.1:25565`, usá **`/tp 1553 12 30`** y mirá al sur. La palanca del carril verde está en (1552,10,35); la del rojo, en (1555,9,32). Cada lámpara corresponde a la palanca de su color. El esquema antiguo de EX está en (2,0).

La referencia es el diagrama publicado como *Repeater bridge*. A partir de ese diagrama y de la imagen del usuario, el generador escribe esquemas Sponge v2 para el proyecto. [Diagrama de Minecraft Wiki](https://minecraft.wiki/w/Redstone_circuits/Transmission#repeater_bridge)

El repetidor rojo apunta al bloque verde central y lo alimenta. La señal roja sale por la otra cara del bloque. Sobre ese bloque, el repetidor verde lee su entrada desde el oeste y la entrega al este. Los carriles mantienen sus alturas en todo el recorrido. Una vía está en Y=1 y la otra en Y=2. La caja tiene tres bloques de alto contando los soportes en Y=0.

| Esquema integrable | Cruces físicos | Caja X × Y × Z con terminales | Bloques ocupados | Retardo hasta el último repetidor de cada línea |
|---|---:|---|---:|---:|
| [Cruce simple](cruce1.schem) | 1 | 7 × 3 × 7 | 27 | 1 tick |
| [Cuatro líneas contra cuatro](cruce4.schem) | 16 | 13 × 3 × 13 | 192 | 4 ticks |
| [32 líneas contra 32](cruce32.schem) | 1.024 | 69 × 3 × 69 | 7.808 | 32 ticks |

Los cruces consecutivos comparten cable y están separados por **dos bloques entre ejes**. Cada línea de la matriz de 32 atraviesa 32 repetidores. Para rediseñar EX, conviene orientar los chips de modo que las líneas largas compartan dirección, dejar el polvo recto donde los recorridos son paralelos y usar el patrón solo donde se crucen. El tiempo de un recorrido depende de cuántos cruces atraviesa ese bit.

El origen es (0,0,0). Para el bit i, ambos conectores de X están en Z=3+2i, Y=2; el cable entra por el oeste y sale por el este. Ambos conectores de Z están en X=3+2i, Y=1; el cable entra por el norte y sale por el sur. Las entradas y las salidas están en los extremos del esquema. Los archivos con sufijo `_ensayo` incorporan palancas y lámparas. [Coordenadas completas](pines.json)

En MCHPRS 0.5.2 se probaron los motores normal y Redpiler. En el cruce simple se ensayaron los 16 cambios posibles entre los cuatro estados. En la matriz de cuatro se recorrieron las 256 combinaciones de entrada. En la de 32 se probaron los 64 bits individualmente, 128 pares de palabras pseudoaleatorios y seis patrones adicionales. En cada cambio se leyó el último repetidor de todas las vías justo antes y justo después del retardo indicado. También se comprobaron las lámparas tras su asentamiento.

Desde la raíz del proyecto:

```sh
dest=$(mktemp -d)
python3 chips/EX/cruces/generar.py "$dest"
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
python3 chips/EX/cruces/verificar.py "$motor" "$dest"
```
