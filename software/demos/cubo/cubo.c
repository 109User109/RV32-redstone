// Cubo de aristas en RV32I. Sólo usa sumas, restas, desplazamientos y
// comparaciones.
typedef unsigned int u32;
static volatile u32 *const pantalla = (volatile u32 *)0x20000;
typedef struct {
  int x, y, z;
} Vector;
typedef struct {
  int x, y;
} Punto;

static int proyectar(int v, int profundidad) {
  // Distancia focal de 32 píxeles. Redondeo al entero más cercano.
  int resto = (v < 0 ? -v : v) * 32 + (profundidad >> 1);
  int n = 0;
  while (resto >= profundidad) {
    resto -= profundidad;
    ++n;
  }
  return v < 0 ? -n : n;
}

static void trazar(Punto a, Punto b) {
  int sx = a.x < b.x ? 1 : -1, sy = a.y < b.y ? 1 : -1;
  int dx = a.x < b.x ? b.x - a.x : a.x - b.x;
  int dy = a.y < b.y ? a.y - b.y : b.y - a.y;
  int error = dx + dy;
  for (;;) {
    pantalla[2 * a.y + (a.x >> 5)] |= 1u << (a.x & 31);
    if (a.x == b.x && a.y == b.y)
      break;
    int doble = error + error;
    if (doble >= dy) {
      error += dy;
      a.x += sx;
    }
    if (doble <= dx) {
      error += dx;
      a.y += sy;
    }
  }
}

int main(void) {
  enum { U = 1 << 16 };
  Vector ejes[3];
  Punto p[8];
  for (;;) {
    for (int i = 0; i < 3; i++)
      ejes[i] =
          (Vector){i == 0 ? 7 * U : 0, i == 1 ? 7 * U : 0, i == 2 ? 7 * U : 0};
    // Una vuelta aproximada en 45 pasos. Reiniciar la base evita deriva.
    for (int f = 0; f < 45; f++) {
      for (int i = 0; i < 3; i++) {
        int x = ejes[i].x, y = ejes[i].y, z = ejes[i].z;
        // Giro en Y y luego en X por tres cizallas cada uno.
        // tan(a/2)=1/16, sen(a) ≈ 1/8 - 1/2048.
        x += z >> 4;
        z -= (x >> 3) - (x >> 11);
        x += z >> 4;
        // tan(b/2)=1/32, sen(b) ≈ 1/16 - 1/16384.
        y -= z >> 5;
        z += (y >> 4) - (y >> 14);
        y -= z >> 5;
        ejes[i] = (Vector){x, y, z};
      }
      for (int i = 0; i < 8; i++) {
        int x = 0, y = 0, z = 32 * U;
        for (int j = 0; j < 3; j++) {
          Vector v = ejes[j];
          if (i & (1 << j)) {
            x += v.x;
            y += v.y;
            z += v.z;
          } else {
            x -= v.x;
            y -= v.y;
            z -= v.z;
          }
        }
        p[i] = (Punto){32 + proyectar(x, z), 16 + proyectar(y, z)};
      }
      for (int i = 0; i < 64; i++)
        pantalla[i] = 0;
      for (int i = 0; i < 8; i++)
        for (int mask = 1; mask <= 4; mask <<= 1)
          if (i & mask)
            trazar(p[i], p[i ^ mask]);
      __asm__ volatile(".globl listo\nlisto: nop" ::: "memory");
    }
  }
}
