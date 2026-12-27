#include "formas.h"
typedef unsigned u32;
static volatile u32 *const video = (volatile u32 *)0x20000;

static __attribute__((noinline)) void pintar(const u32 *forma, int n, int x,
                                             int y) {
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
int main(void) {
  int x = 53, tipo = 0;
  int altura = 0, velocidad = 0;
  for (unsigned t = 0;; ++t) {
    for (int i = 0; i < 64; i++)
      video[i] = 0;
    pintar(luna, 7, 50, 2);
    video[3] |= 1u << 7;
    video[6] |= 1u << 15;
    video[11] |= 1u << 28;
    video[16] |= 1u << 3;
    video[8] |= 1u << 28;
    video[10] |= 7u << 27;
    video[12] |= 1u << 28;
    video[54] = video[55] = ~0u;
    video[58] = video[59] = mover(0x300120u, t);
    video[62] = video[63] = mover(0x4008001u, t);
    pintar(tipo == 0 ? roca : (tipo == 1 ? agujas : cresta), 7, x, 20);
    if (x == 29)
      velocidad = 33;
    int h = (altura + 12) >> 5;
    pintar(cuerpo, 9, 6, 16 - h);
    pintar(patas + (h ? 4 : t & 2), 2, 6, 25 - h);
    __asm__ volatile(".globl listo\nlisto: nop" ::: "memory");
    if (velocidad || altura) {
      altura += velocidad;
      velocidad -= 2;
      if (altura <= 0)
        altura = velocidad = 0;
    }
    if (--x < -9) {
      x = 63;
      if (++tipo == 3)
        tipo = 0;
    }
  }
}
