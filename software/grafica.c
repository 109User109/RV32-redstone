#include <stdint.h>

static volatile uint32_t *const pantalla = (volatile uint32_t *)0x20000;
static volatile const uint32_t *const teclas = (volatile const uint32_t *)0x30000;

static void pixel(unsigned x, unsigned y) {
    pantalla[2 * y + (x >> 5)] |= 1u << (x & 31);
}

/* Grafica y = x²/64 con origen visual en la columna 32.
   Acumula cuadrados mediante (n+1)² = n² + 2n + 1. */
int main(void) {
    unsigned anterior = 2;
    for (;;) {
        unsigned desplazar = *teclas & 1u;
        if (anterior == desplazar) continue;
        anterior = desplazar;
        for (unsigned i = 0; i < 64; ++i) pantalla[i] = 0;
        unsigned cuadrado = 0;
        for (unsigned n = 0; n <= 32; ++n) {
            unsigned y = 28 - (cuadrado >> 6) - 4 * desplazar;
            pixel(32 - n, y);
            if (n < 32) pixel(32 + n, y);
            cuadrado += 2 * n + 1;
        }
    }
}
