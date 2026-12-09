/* Loop kernels typical of browser code, compiled twice by build.ps1:
 * once with -mprefer-vector-width=256 (as Thorium Z5 ships) and once with 512.
 * SUFFIX renames every function so both variants link into one executable.
 * No -ffast-math: like Chromium, floating-point reductions stay scalar. */
#include <stddef.h>
#include <stdint.h>

#define CAT2(a, b) a##b
#define CAT(a, b) CAT2(a, b)
#define FN(name) CAT(name, SUFFIX)

/* Streaming FMA (y += a*x): float math in Skia / layout geometry. */
__declspec(noinline) void FN(k_saxpy)(float *restrict y, const float *restrict x, float a, size_t n) {
  for (size_t i = 0; i < n; i++) y[i] += a * x[i];
}

/* Integer reduction: checksums, counters, hash mixing. */
__declspec(noinline) uint32_t FN(k_sum_u32)(const uint32_t *restrict x, size_t n) {
  uint32_t s = 0;
  for (size_t i = 0; i < n; i++) s += x[i] ^ (x[i] >> 3);
  return s;
}

/* Byte scan: count a character (string processing, tokenizers, UTF-8 checks). */
__declspec(noinline) uint32_t FN(k_count_u8)(const uint8_t *restrict p, uint8_t c, size_t n) {
  uint32_t k = 0;
  for (size_t i = 0; i < n; i++) k += (p[i] == c);
  return k;
}

/* RGBA alpha blend with widening u8 -> u16 -> u8 (compositing, image processing). */
__declspec(noinline) void FN(k_blend_u8)(uint8_t *restrict d, const uint8_t *restrict s,
                                         uint8_t a, size_t n) {
  unsigned ia = 255u - a;
  for (size_t i = 0; i < n; i++) d[i] = (uint8_t)((s[i] * a + d[i] * ia + 128u) >> 8);
}
