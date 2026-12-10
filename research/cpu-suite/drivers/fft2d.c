/* fp: Ooura's FFT package (double precision): 2-D real FFT and DCT of a 1024x1024 field and 1-D
 * complex FFTs of 2^16 points, forward and inverse. Checksum: the final arrays' bits. */
#include "harness.h"
#include <math.h>
void cdft(int, int, double *, int *, double *);
void rdft2d(int, int, int, double **, double *, int *, double *);
void ddct2d(int, int, int, double **, double *, int *, double *);

static uint64_t run(const char *in, int scale) {
  (void)in;
  enum { N = 1024, M = 1 << 16 };
  h_rng r = {7};
  double **a = malloc(N * sizeof *a), *buf = malloc((size_t)N * N * sizeof(double));
  for (int i = 0; i < N; i++) a[i] = buf + (size_t)i * N;
  for (size_t i = 0; i < (size_t)N * N; i++) buf[i] = h_unit(&r) - 0.5;
  int *ip = calloc(2 + 2048, sizeof(int));
  double *w = malloc(N * 4 * sizeof(double)), *t = malloc(8 * N * sizeof(double));
  for (int it = 0; it < 2 * scale; it++) {
    rdft2d(N, N, 1, a, t, ip, w);
    rdft2d(N, N, -1, a, t, ip, w);
    for (size_t i = 0; i < (size_t)N * N; i++) buf[i] *= 2.0 / ((double)N * N);
    ddct2d(N, N, -1, a, t, ip, w);
    ddct2d(N, N, 1, a, t, ip, w);
    for (size_t i = 0; i < (size_t)N * N; i++) buf[i] *= 4.0 / ((double)N * N);
  }
  double *c = malloc(2 * M * sizeof(double));
  int *ip1 = calloc(2 + 512, sizeof(int));
  double *w1 = malloc(M * sizeof(double));
  for (int i = 0; i < 2 * M; i++) c[i] = sin(i * 0.001) + 0.25 * (h_unit(&r) - 0.5);
  for (int it = 0; it < 40 * scale; it++) {
    cdft(2 * M, 1, c, ip1, w1);
    cdft(2 * M, -1, c, ip1, w1);
    for (int i = 0; i < 2 * M; i++) c[i] *= 1.0 / M;
  }
  return h_fnv(h_fnv(H_FNV0, buf, (size_t)N * N * sizeof(double)), c, 2 * M * sizeof(double));
}
H_MAIN("fft2d")
