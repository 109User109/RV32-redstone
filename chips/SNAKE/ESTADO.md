# Snake en la parcela 25

[![Dos frutas y el siguiente objetivo, leídos de las lámparas](visor.svg)](visor.svg)

## Jugar

1. Entrá con Java 1.20.4 a `127.0.0.1:25565`, usá `/tp 13056 79 9.5` y mirá al sur. Si el servidor está apagado, ejecutá `chips/ROM256/servidor/iniciar.sh` desde la raíz.
2. Si el panel ya indica **Running** e **io only**, seguí al paso 3. Si indica **Stopped**, ejecutá `/rp compile --io-only` y esperá las dos indicaciones. El servidor puede descargar la parcela después de diez minutos vacía.
3. Con **io only** confirmado, usá `/rtps 50000`. Esta opción limita los cambios de bloques enviados al cliente y evita transmitir la actividad de los repetidores internos. Con la compilación normal, el cliente puede trabarse a alta velocidad.
4. Activá **RUN** en (13058,79,12) y acercate a (13052,79,10). Hacé clic derecho sin agacharte. La serpiente empieza hacia la derecha. Dejala comer el primer punto y pulsá Arriba cuando se ilumine la barra. La segunda fruta aparece cinco filas más arriba.

| Mando | X, con Y=79 y Z=12 | Acción |
|---|---:|---|
| RUN | 13058 | Marcha y pausa |
| Izquierda | 13053 | Ir a la izquierda |
| Derecha | 13052 | Ir a la derecha |
| Arriba | 13051 | Subir |
| Abajo | 13050 | Bajar |
| A | 13048 | Reiniciar con RUN activo |

Cada cambio de palanca cuenta una vez. Dejala en su nueva posición. El juego lee el mando una vez por movimiento e ignora la media vuelta. Si alternás dos veces la misma palanca antes de la lectura, se cancelan los dos cambios. Ante varios giros simultáneos toma el primero en el orden de la tabla.

La barra suma una luz por fruta. A las 20 aparece una marca de victoria. Si chocás con el borde o con tu cuerpo, aparece una X. Pulsá A una vez para volver al inicio. Antes de salir, apagá RUN y usá `/rtps 100`. Evitá recompilar durante la partida porque en modo de entradas y salidas el estado interno compilado puede perderse.

## Programa y placa

La [ROM RV32I](../../software/snake.S) usa 940 bytes de los 1.024 disponibles. El programa conserva la cola en un anillo de 64 palabras en RAM y consulta la VRAM para detectar choques y colocar comida. El generador de posiciones usa una semilla fija y rechaza bordes y casillas ocupadas. La serpiente puede pisar la punta de la cola que se libera en el mismo movimiento. La CPU calcula cada paso sin comandos ni asistencia externa durante el juego.

El [montaje](SNAKE.schem) mantiene el cableado de [SISTEMA](../SISTEMA/ESTADO.md) y cambia la ROM y los carteles. Mide 455 × 362 × 504, con huella de 229.320 bloques y 2.209.248 ocupados. Origen local (0,0,0), origen mundial (12804,8,4), paso (456,363,505). Los [pines](pines.json) de PAD y RUN alimentan hacia +Z y la pantalla mira hacia −Z. En los 64 × 32 píxeles contiguos de 2 × 2 lámparas, la mitad izquierda contiene el área jugable de 30 × 30 y su borde. La otra mitad muestra el título, la fruta y la barra.

El primer cuadro se guardó con RUN apagado en PC=0x1D8, fase FETCH, tras 118 instrucciones. Cada instrucción lleva tres períodos de 864 ticks. Un avance recto consume 29 instrucciones, 75.168 ticks o 1,50 s si se sostienen 50.000 RTPS. Los giros y la comida tardan más. El reinicio desde la X tarda 89 instrucciones, unos 4,6 s al mismo ritmo.

## Pruebas y reproducción

La [red lógica](referencia.py) generó una [traza](traza.json) de 33 cuadros. En MCHPRS 0.5.2 se verificó la apertura con el motor normal y la traza completa con Redpiler estándar y con `--io-only`. Se compararon las 8.192 lámparas por cuadro, PC, fase, HALT y causa. La secuencia prueba los cuatro mandos, el rechazo de la media vuelta, dos frutas, choque con el cuerpo, choque con la pared y dos reinicios. El [visor](visor.svg) muestra las lámparas del cuadro 8. En una prueba adicional de instrucciones RV32I se alcanzó la victoria en 329 pasos. Esa partida completa queda pendiente de repetición en bloques.

Desde la raíz, para reproducir en archivos temporales sin afectar al servidor abierto, ejecutá lo siguiente.

```sh
set -eu
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-snake.sh "$tmp"
python3 chips/SNAKE/generar.py "$tmp"
python3 chips/SNAKE/referencia.py "$tmp"
for modo in precarga-rp lectura lectura-rp lectura-io; do
    python3 chips/SNAKE/verificar.py "$motor" "$modo" "$tmp/p25,0" --directorio "$tmp"
done
```

La [parábola](../GRAFICA/ESTADO.md) se conserva en el commit `a89715f`. Para extraerla sin modificar el mundo, usá `git show a89715f:chips/ROM256/servidor/world/plots/p25,0 > "$tmp/parabola"`. Para sustituir la parcela, primero cerrá el servidor con guardado y respaldá el archivo actual.
