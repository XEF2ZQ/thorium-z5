/* fp: PFFFT (single precision; WebRTC and Chromium audio), built with PFFFT_SIMD_DISABLE so the
 * compiler vectorizes it. Real and complex transforms of 256..16384 points plus fast convolution. */
#include "harness.h"
#include "pffft.h"

static uint64_t run(const char *in, int scale) {
  (void)in;
  h_rng r = {11};
  uint64_t ck = H_FNV0;
  for (int lg = 8; lg <= 14; lg++) {
    int n = 1 << lg;
    for (int kind = 0; kind < 2; kind++) {
      PFFFT_Setup *s = pffft_new_setup(n, kind ? PFFFT_COMPLEX : PFFFT_REAL);
      int len = kind ? 2 * n : n;
      float *x = pffft_aligned_malloc(len * sizeof(float)), *y = pffft_aligned_malloc(len * sizeof(float)),
            *z = pffft_aligned_malloc(len * sizeof(float)), *wk = pffft_aligned_malloc(len * sizeof(float));
      for (int i = 0; i < len; i++) { x[i] = (float)(h_unit(&r) - 0.5); z[i] = 0; }
      int reps = scale * (1 << 22) / n / (lg + 1);
      for (int it = 0; it < reps; it++) {
        pffft_transform(s, x, y, wk, PFFFT_FORWARD);
        pffft_zconvolve_accumulate(s, y, y, z, 1.0f / n);
        pffft_transform(s, y, x, wk, PFFFT_BACKWARD);
        for (int i = 0; i < len; i++) x[i] *= 1.0f / n;
      }
      ck = h_fnv(h_fnv(ck, x, len * sizeof(float)), z, len * sizeof(float));
      pffft_aligned_free(x); pffft_aligned_free(y); pffft_aligned_free(z); pffft_aligned_free(wk);
      pffft_destroy_setup(s);
    }
  }
  return ck;
}
H_MAIN("pffft")
