#include "logo.h"
static volatile unsigned *const video = (volatile unsigned *)0x20000;
static void pintar(int x, int y, unsigned visible) {
  volatile unsigned *dst = video + 2 * y;
  for (int i = 0; i < 11; ++i) {
    unsigned fila = logo[i] & visible;
    *dst++ = x < 32 ? fila << x : 0;
    *dst++ = x >= 32 ? fila << (x - 32) : x ? fila >> (32 - x) : 0;
  }
}

int main(void) {
  for (int i = 0; i < 64; ++i)
    video[i] = 0;
  int x = 16, y = 17, dx = 1, dy = -1;
  for (;;) {
    pintar(x, y, ~0u);
    __asm__ volatile(".globl listo\nlisto: nop" ::: "memory");
    if (x == 0 || x == 39)
      dx = -dx;
    if (y == 0 || y == 21)
      dy = -dy;
    // Solo se borra la fila que queda libre tras el desplazamiento.
    int fila = y + (dy > 0 ? 0 : 10);
    video[2 * fila] = 0;
    video[2 * fila + 1] = 0;
    x += dx;
    y += dy;
  }
}
