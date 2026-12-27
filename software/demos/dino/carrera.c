#include "formas.h"
typedef unsigned u32;
static volatile u32 *const video = (volatile u32 *)0x20000;

static __attribute__((noinline)) void pintar(const unsigned *forma, int n,
                                             int x, int y) {
  volatile u32 *p = video + 2 * y;
  while (n--) {
    u32 fila = *forma++;
    if (x < 0)
      p[0] |= fila >> (-x);
    else if (x >= 32)
      p[1] |= fila << (x - 32);
    else {
      p[0] |= fila << x;
      if (x)
        p[1] |= fila >> (32 - x);
    }
    p += 2;
  }
}
static u32 mover(u32 bits, unsigned t) {
  return (bits >> (t & 31)) | (bits << ((-t) & 31));
}
static const unsigned *const cactus[] = {saguaro, par, alto, grupo};

int main(void) {
  int x = 41, tipo = 0, altura = 0, velocidad = 0;
  for (unsigned t = 0;; ++t) {
    for (int i = 0; i < 64; i++)
      video[i] = 0;
    video[54] = video[55] = ~0u;
    video[58] = video[59] = mover(0x06000600u, t);
    video[60] = video[61] = mover(0x40004000u, t);
    pintar(cactus[tipo], 8, x, 19);
    if (x > 50)
      pintar(cactus[(tipo + 3) & 3], 8, x - 60, 19);
    if (x < 4)
      pintar(cactus[(tipo + 1) & 3], 8, x + 60, 19);
    if (x == 29)
      velocidad = 35;
    int h = (altura + 16) >> 5;
    pintar(cuerpo, 12, 6, 12 - h);
    pintar(patas + (h ? 6 : (t & 4) ? 3 : 0), 3, 6, 24 - h);
    __asm__ volatile(".globl listo\nlisto: nop" ::: "memory");
    if (velocidad || altura) {
      altura += velocidad;
      velocidad -= 2;
      if (altura <= 0)
        altura = velocidad = 0;
    }
    if (--x < 0) {
      x = 59;
      tipo = (tipo + 1) & 3;
    }
  }
}
