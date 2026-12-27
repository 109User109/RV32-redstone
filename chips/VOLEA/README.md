# Volea

Versión alternativa del juego de paletas para la placa de [Pong](../PONG/ESTADO.md). La ROM de Volea usa 1.023 bytes. La placa contiene 2.209.330 bloques y comparte el tamaño de 455 × 362 × 504 con los demás juegos. A inicia una partida contra la CPU, B habilita dos jugadores y START activa la demostración. Los tiros de punta valen dos puntos.

El mundo del repositorio incluye Pong en la parcela 29. Volea tiene su propio [esquema](VOLEA.schem), [programa](../../software/volea.S) y [mapa de conexiones](pines.json). El observador de Volea espera esa misma ubicación. Para ensayarla sin cambiar la partida de Pong, usá el motor de pruebas en un directorio temporal.

Desde la raíz del repositorio, estas instrucciones compilan el programa, generan la placa y comparan el estado de las 8.192 lámparas con la referencia.

```sh
set -eu
tmp=$(mktemp -d)
motor=$(chips/ROM256/compilar-motor.sh | tail -n 1)
software/compilar-volea.sh "$tmp"
python3 chips/VOLEA/generar.py "$tmp"
python3 chips/VOLEA/referencia.py "$tmp"
for modo in precarga-rp lectura lectura-io; do
    python3 chips/VOLEA/verificar.py "$motor" "$modo" "$tmp/p29,0" --directorio "$tmp"
done
uv run --no-project --with unicorn==2.1.4 python chips/VOLEA/partida.py
```
