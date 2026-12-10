/* PGO trainer: short saxpy calls (n uniform in 4..40), like a browser's small per-row/per-glyph loops. */
#include <stddef.h>
#include <stdint.h>
#include <malloc.h>
void k_saxpy_w512(float *restrict, const float *restrict, float, size_t);
uint32_t k_sum_u32_w512(const uint32_t *restrict, size_t);
uint32_t k_count_u8_w512(const uint8_t *restrict, uint8_t, size_t);
void k_blend_u8_w512(uint8_t *restrict, const uint8_t *restrict, uint8_t, size_t);
int main(void) {
  float *a = _aligned_malloc(4096, 64), *b = _aligned_malloc(4096, 64);
  for (int i = 0; i < 1024; i++) { a[i] = 1; b[i] = 0.5f; }
  uint32_t s = 1, k = 0;
  for (int i = 0; i < 2000000; i++) {
    s = s * 1103515245u + 12345u; size_t n = 4 + (s >> 16) % 37;
    k_saxpy_w512(a, b, 1.0001f, n);
    k += k_sum_u32_w512((uint32_t *)b, n) + k_count_u8_w512((uint8_t *)b, 7, n * 4);
    k_blend_u8_w512((uint8_t *)a, (uint8_t *)b, 200, n * 4);
  }
  return (int)(k & 1);
}
