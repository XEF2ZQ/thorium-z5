/* Where does 512-bit lose in pffft? Times one forward + backward transform per size, at 256 and 512 bits, using the
 * suite's own pffft objects (w256/obj/pffft/000_pffft.obj, w512/...). Links twice (pffft_sizes_w256.exe,
 * pffft_sizes_w512.exe); run.py-style ABBA alternation is done by investigate.py. Prints ns per transform pair. */
#include <stdio.h>
#include <stdlib.h>
#include <windows.h>
#include "pffft.h"

int main(int argc, char **argv) {
  int cpu = atoi(argv[1]);
  SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu);
  LARGE_INTEGER f, t0, t1;
  QueryPerformanceFrequency(&f);
  for (int lg = 5; lg <= 14; lg++) {
    for (int kind = 0; kind < 2; kind++) {
      int n = 1 << lg;
      if (kind == 0 && n < 32) continue;
      PFFFT_Setup *s = pffft_new_setup(n, kind ? PFFFT_COMPLEX : PFFFT_REAL);
      if (!s) continue;
      int len = kind ? 2 * n : n;
      float *x = pffft_aligned_malloc(len * 4), *y = pffft_aligned_malloc(len * 4), *w = pffft_aligned_malloc(len * 4);
      for (int i = 0; i < len; i++) x[i] = (float)((i * 7919) % 1000) / 1000.0f - 0.5f;
      long reps = (1L << 24) / n / (lg + 1);
      for (long it = 0; it < reps / 8; it++) { pffft_transform(s, x, y, w, PFFFT_FORWARD); pffft_transform(s, y, x, w, PFFFT_BACKWARD); }
      double best = 1e30;
      for (int trial = 0; trial < 5; trial++) {
        QueryPerformanceCounter(&t0);
        for (long it = 0; it < reps; it++) {
          pffft_transform(s, x, y, w, PFFFT_FORWARD);
          pffft_transform(s, y, x, w, PFFFT_BACKWARD);
          if ((it & 63) == 0) for (int i = 0; i < len; i++) x[i] *= 1.0f / n;
        }
        QueryPerformanceCounter(&t1);
        double ns = (t1.QuadPart - t0.QuadPart) * 1e9 / f.QuadPart / reps;
        if (ns < best) best = ns;
      }
      printf("{\"n\":%d,\"kind\":\"%s\",\"ns\":%.2f}\n", n, kind ? "complex" : "real", best);
      pffft_aligned_free(x); pffft_aligned_free(y); pffft_aligned_free(w);
      pffft_destroy_setup(s);
    }
  }
  return 0;
}
