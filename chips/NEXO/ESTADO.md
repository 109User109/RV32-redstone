# Nexo · Parcela (26, 0)

Entrá con Minecraft Java 1.20.4 a `127.0.0.1:25565`. Usá **`/tp 13563 79 9.5`** y mirá al sur (+Z). Si falta parte de la pantalla, probá con 16 chunks de renderizado.

[![Cuadro 6 de la placa, leído de las lámparas](visor.svg)](visor.svg)

## Cómo jugar

Hacé clic derecho en **A** para iniciar una partida. Podés dejar que la primera pieza caiga sola para completar dos filas. El recuadro de la derecha anticipa la próxima pieza y la barra cuenta hasta 20 líneas. El tablero es de 10 × 15. Hay esquinas, pares en diagonal, fichas dobles y simples. Cuando ya no hay espacio aparece una X. La demo reparte las piezas entre cinco posiciones y se reinicia sola.

| Palanca | X en Y=79, Z=12 | Efecto |
|---|---:|---|
| Izquierda / derecha | 13565 / 13564 | Mover una columna |
| Arriba | 13563 | Girar |
| Abajo | 13562 | Soltar hasta el fondo |
| A | 13560 | Jugar o reiniciar |
| B | 13559 | Volver a la demo |
| RUN | 13570 | Pausar o reanudar el reloj |

Cada cambio de palanca cuenta una vez. Dejala en su nueva posición y esperá el movimiento antes de volver a tocarla. La placa lee el mando una vez por paso. Dos cambios en la misma palanca entre lecturas se cancelan. Al soltar una pieza, borrar líneas o reiniciar, la CPU puede tardar varios segundos en volver a leer.

## Placa y verificación

La [ROM de RV32I](../../software/nexo.S) ocupa los 1.024 bytes disponibles, incluida la tabla de giros. Usa 68 de los 256 bytes de RAM para 15 filas y dos topes. La pieza activa vive en registros. La pantalla tiene 256 bytes de VRAM y 64 × 32 píxeles de cuatro lámparas cada uno. La CPU calcula movimientos, colisiones, puntuación, generación de piezas y demo.

Se conservan [SISTEMA](../SISTEMA/ESTADO.md), los [pines](pines.json), el reloj de 864 ticks y los cinco ramales de 75 ticks. La placa ocupa 2.209.605 bloques en una caja de 455 × 362 × 504. Huella de 229.320 bloques, origen local (0,0,0), origen mundial (13316,8,4) y paso (456,363,505). Las entradas miran hacia +Z y la pantalla hacia −Z. El [esquema](NEXO.schem) arranca desde cero. La precarga deja el primer cuadro en FETCH con PC=0x258 tras 220 instrucciones.

En MCHPRS 0.5.2 se comprobó la apertura con motor normal. Con Redpiler estándar y con `--io-only` se compararon las 8.192 lámparas, PC, fase, HALT y causa en 25 cuadros por modo contra la [traza lógica](traza.json). Se probaron el borrado doble, ambos sentidos, giro, caída rápida, reinicio y vuelta a la demo. Un paso sin entrada tarda 28 instrucciones o 72.576 ticks. La primera limpieza doble tarda 364 instrucciones. El tiempo real depende de los RTPS efectivos.

### Repetir las pruebas fuera del mundo activo

Desde la raíz del proyecto ejecutá lo siguiente.

```sh
set -eu
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-nexo.sh "$tmp"
python3 chips/NEXO/generar.py "$tmp"
python3 chips/NEXO/referencia.py "$tmp"
for modo in precarga-rp lectura lectura-rp lectura-io; do
    python3 chips/NEXO/verificar.py "$motor" "$modo" "$tmp/p26,0" --directorio "$tmp"
done
```

### Mantener activa la parcela

El servidor pausa las parcelas sin jugadores. [RV32Nexo](cliente.cjs) es un cliente local que entra en la 26, comprueba RUN y activa Redpiler en modo de entradas y salidas. Pide 160.000 RTPS y enciende RUN si estaba apagada. Después permanece conectado sin dar órdenes al juego. Para desconectarlo usá `systemctl --user stop rv32-nexo.service`. El servidor sigue disponible.

Para volver a levantarlo tras reiniciar la máquina, ejecutá `chips/ROM256/servidor/iniciar.sh` y luego `chips/NEXO/activar.sh`. El cliente usa Node y los módulos instalados en `~/.cache/rom256/cliente`. Si se borró esa caché, podés recuperarlos con `npm install --prefix ~/.cache/rom256/cliente --ignore-scripts minecraft-protocol@1.68.0 minecraft-data@3.119.0`. Evitá recompilar durante la partida. El modo de entradas y salidas puede perder el estado interno al apagar el servidor.
