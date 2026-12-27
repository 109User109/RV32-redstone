# Pulso · Parcela (28, 0)

En Minecraft Java 1.20.4 usá **`/tp 14587 79 9.5`** y mirá hacia el sur. El servidor MCHPRS 0.5.2 escucha en `127.0.0.1:25565`.

[![Título y pieza en caída en el cuarto cuadro de prueba](visor.svg)](visor.svg)

## Cómo jugar

Hacé clic derecho en **A** para empezar. Dejá caer la primera T en el hueco central para ver un pulso. Cuando completás una fila se despeja toda la banda de tres filas que corresponde a la pieza. La barra suma una marca por pulso hasta 20. El recuadro anticipa la próxima de ocho piezas. Una franja horizontal que cruza el recuadro indica el fin de la partida.

| Palanca | X con Y=79 y Z=12 | Acción |
|---|---:|---|
| Izquierda y derecha | 14589 y 14588 | Mover una columna |
| Arriba | 14587 | Girar un cuarto de vuelta |
| Abajo | 14586 | Dejar caer hasta el fondo |
| A | 14584 | Jugar desde el principio |
| B | 14583 | Reiniciar en demostración automática |
| RUN | 14594 | Pausar o reanudar el reloj |

Cada cambio de posición cuenta como una pulsación. Dejá la palanca en su nueva posición hasta ver la respuesta. La CPU lee las entradas una vez por paso. Reiniciar, soltar o despejar una banda puede llevar varios segundos. Cualquier movimiento durante la demostración da control al jugador.

## Construcción

El [programa RV32I](../../software/pulso.S) ocupa 1.024 bytes, incluidos la tipografía de «TETRIS» y los 20 estados de orientación distintos que genera [arte.py](arte.py). Los cinco bits altos de cada máscara indican la siguiente orientación. Las diez filas, los tres renglones de relleno superior y el límite inferior ocupan 56 bytes de RAM. La VRAM tiene 256 bytes. Cada celda abarca 3 × 3 píxeles de 2 × 2 lámparas, con las 36 lámparas en el mismo estado en cada cuadro terminado. La RV32 ejecuta también la demo.

La [placa](PULSO.schem) reutiliza [SISTEMA](../SISTEMA/ESTADO.md) con su reloj de 864 ticks. Un avance libre tarda 38 instrucciones, equivalentes a 98.496 ticks. La precarga deja PC=0x260 en FETCH al cabo de 253 instrucciones. Los [pines](pines.json) parten del origen local (0,0,0), ubicado en (14340,8,4). Los mandos alimentan hacia +Z y el frente mira al norte. La caja es de 455 × 362 × 504, con paso (456,363,505), una huella de 229.320 y 2.209.714 bloques ocupados.

## Pruebas

[referencia.py](referencia.py) comprueba el texto y el relleno de las celdas. [verificar.py](verificar.py) compara PC, fase, HALT, causa y las 8.192 lámparas contra la [traza](traza.json). Se prueba la apertura con el motor normal y los 16 cuadros con Redpiler estándar y en modo de entradas y salidas. La secuencia incluye el primer pulso, desplazamiento en ambos sentidos, rotación, caída rápida, reinicio y vuelta a la demo.

Para reproducir sin modificar el mundo abierto, ejecutá desde la raíz del proyecto lo siguiente.

```sh
set -eu
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-pulso.sh "$tmp"
python3 chips/PULSO/generar.py "$tmp"
python3 chips/PULSO/referencia.py "$tmp"
for modo in precarga-rp lectura lectura-rp lectura-io; do
    python3 chips/PULSO/verificar.py "$motor" "$modo" "$tmp/p28,0" --directorio "$tmp"
done
```

## Servidor

El [cliente local RV32Pulso](cliente.cjs) mantiene cargada la parcela sin jugadores. En el arranque comprueba la palanca, activa Redpiler con `--io-only`, solicita 180.000 RTPS y enciende RUN si está apagada. Después sólo observa. Evitá recompilar en mitad de una partida porque se puede perder el estado interno.

Tras reiniciar la máquina ejecutá `chips/ROM256/servidor/iniciar.sh` y luego `chips/PULSO/activar.sh`. Si falta la caché de Node, recuperala con `npm install --prefix ~/.cache/rom256/cliente --ignore-scripts minecraft-protocol@1.68.0 minecraft-data@3.119.0`. Para desconectar sólo al observador usá `systemctl --user stop rv32-pulso.service`.
