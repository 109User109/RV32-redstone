#include <stdint.h>

static volatile uint32_t *const pantalla = (volatile uint32_t *)0x20000;
static volatile const uint32_t *const teclas = (volatile const uint32_t *)0x30000;

/* Las dos vistas de grafica.c solo difieren en la fila de inicio.
   El compilador puede resolver las máscaras de 32 columnas antes de grabar la ROM. */
static inline uint32_t mitad(int x0, int fila) {
    uint32_t bits = 0;
#pragma clang loop unroll(full)
    for (int i = 0; i < 32; ++i) {
        int x = x0 + i - 32;
        if (28 - x * x / 64 == fila)
            bits |= 1u << i;
    }
    return bits;
}

int main(void) {
    unsigned anterior = 2;
    /* Las filas fuera del intervalo 8 a 28 siempre quedan vacías. */
#pragma clang loop unroll(full)
    for (int i = 0; i < 16; ++i) pantalla[i] = 0;
#pragma clang loop unroll(full)
    for (int i = 58; i < 64; ++i) pantalla[i] = 0;
    for (;;) {
        unsigned subir = *teclas & 1u;
        if (subir == anterior) continue;
        anterior = subir;
        volatile uint32_t *destino = pantalla + 24 - 8 * subir;
#pragma clang loop unroll(full)
        for (int y = 12; y <= 28; ++y) {
            destino[2 * (y - 12)] = mitad(0, y);
            destino[2 * (y - 12) + 1] = mitad(32, y);
        }
        /* Limpiar las cuatro filas que acaba de abandonar la curva. */
        volatile uint32_t *borde = pantalla + (subir ? 50 : 16);
#pragma clang loop unroll(full)
        for (int i = 0; i < 8; ++i) borde[i] = 0;
    }
}
