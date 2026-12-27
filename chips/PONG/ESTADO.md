# PONG · Parcela 29

En Minecraft Java 1.20.4 entrá a `127.0.0.1:25565`, ejecutá **`/tp 15098 79 9.5`** y mirá hacia el sur (+Z).

[![PONG en el panel de 128 × 64 lámparas](visor.svg)](visor.svg)

## Partida

Hacé clic derecho una vez por movimiento. Cada cambio de palanca cuenta. Esperá a ver la respuesta antes de repetir. Los rombos junto al marcador indican los lados controlados por personas.

| Palancas en Y=79, Z=12 | X | Acción |
|---|---:|---|
| A | 15096 | Reiniciar contra la CPU, controlás la izquierda |
| B | 15095 | Reiniciar con dos jugadores |
| START | 15094 | Demostración automática |
| J1 subir / bajar | 15101 / 15100 | Paleta izquierda |
| J2 subir / bajar | 15099 / 15098 | Paleta derecha |
| RUN | 15106 | Pausar y reanudar el reloj |

El primero que llega a cinco gana. Una línea subraya el resultado ganador. Un golpe de punta convierte la pelota en un cuadrado. Si entra así, vale dos puntos. La zona donde impacta cambia la dirección de salida. Para devolver el primer saque bajá la paleta izquierda dos veces, dejando que la CPU lea cada clic. La máquina decide sus movimientos cuando la pelota llega a las columnas 32 y 40.

## Placa y pruebas

La [ROM](../../software/pong.S) usa 991 bytes. La RV32 mantiene el estado en registros y dibuja sobre 256 bytes de VRAM. [SISTEMA](../SISTEMA/ESTADO.md) conserva el reloj de 864 ticks. El primer cuadro tarda 263 instrucciones y se guarda en FETCH con PC=0x214. La CPU mueve las dos paletas en la demo sin asistencia externa.

La [placa](PONG.schem) mide 455 × 362 × 504 y ocupa 2.209.254 bloques. La huella es de 229.320 y el paso de repetición es (456,363,505). Los [pines](pines.json) parten del origen local (0,0,0) situado en (14852,8,4). Las entradas alimentan hacia +Z y el panel mira al norte.

La [referencia lógica](referencia.py) comprueba el rótulo, los rebotes, las posiciones de ambas paletas, los modos y un gol en 30 cuadros. [verificar.py](verificar.py) compara PC, fase, HALT, causa y las 8.192 lámparas por cuadro con MCHPRS 0.5.2. [partida.py](partida.py) ejecuta pruebas adicionales de la ROM con Unicorn, incluidas una victoria de la CPU y una jugada donde J1 le marca un punto.

Desde la raíz se reproduce en un directorio temporal con los siguientes comandos.

```sh
set -eu
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-pong.sh "$tmp"
python3 chips/PONG/generar.py "$tmp"
python3 chips/PONG/referencia.py "$tmp"
for modo in precarga-rp lectura lectura-rp lectura-io; do
    python3 chips/PONG/verificar.py "$motor" "$modo" "$tmp/p29,0" --directorio "$tmp"
done
uv run --no-project --with unicorn python chips/PONG/partida.py
```

El cliente local RV32Pong mantiene la parcela activa cuando queda vacía. Tras reiniciar la computadora, ejecutá `chips/ROM256/servidor/iniciar.sh` y luego `chips/PONG/activar.sh`. El cliente solicita 200.000 RTPS en modo de entradas y salidas. El ritmo real depende de la carga. Para desconectar sólo al observador, usá `systemctl --user stop rv32-pong.service`.
