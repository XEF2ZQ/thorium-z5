/* Short-trip sweep, two modes: fixed buffer (back-to-back calls reuse y: store->load forwarding
 * between calls) vs rotating buffers (16 slots x 576 B, L1-resident, x offset 528 floats so x and y
 * never 4K-alias; the previous call's stores have retired before a slot is read again). */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <malloc.h>
#include <windows.h>
void k_saxpy_w256(float *restrict, const float *restrict, float, size_t);
void k_saxpy_w512(float *restrict, const float *restrict, float, size_t);
typedef void (*fn)(float *restrict, const float *restrict, float, size_t);
int main(int argc, char **argv) {
  int cpu = atoi(argv[1]), reps = atoi(argv[2]);
  SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu);
  SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
  LARGE_INTEGER f; QueryPerformanceFrequency(&f);
  float *y = _aligned_malloc(1 << 20, 64), *x = _aligned_malloc(1 << 20, 64);
  for (int i = 0; i < (1 << 18); i++) { y[i] = 1; x[i] = 0.5f; }
  fn F[2] = {k_saxpy_w256, k_saxpy_w512};
  const int calls = 200000;
  for (int rep = 0; rep < reps; rep++)
    for (int mode = 0; mode < 2; mode++)
      for (size_t n = 1; n <= 128; n++) {
        double ns[2];
        for (int j = 0; j < 2; j++) {
          int w = (rep + (int)n + j) & 1;
          LARGE_INTEGER t0, t1;
          QueryPerformanceCounter(&t0);
          for (int i = 0; i < calls; i++) {
            size_t off = mode ? (size_t)(i & 15) * 144 : 0; /* 16 slots x 576 B: L1-resident, no 4K aliasing */
            F[w](y + off, x + 528 + off, 1.0001f, n);
          }
          QueryPerformanceCounter(&t1);
          ns[w] = (double)(t1.QuadPart - t0.QuadPart) * 1e9 / f.QuadPart / calls;
        }
        printf("{\"rep\":%d,\"mode\":\"%s\",\"n\":%zu,\"ns_256\":%.4f,\"ns_512\":%.4f}\n", rep,
               mode ? "rotate" : "fixed", n, ns[0], ns[1]);
      }
  return 0;
}
