/* Ceiling test for "vector main loop + one masked epilogue" (what LLVM PR #208764 / GCC's
 * avx512_masked_epilogues generate): the compiler's 512-bit kernels, with saxpy replaced by an
 * intrinsic version: 4x zmm main loop, 1x zmm loop, then ONE masked zmm iteration (bzhi mask). */
#include <immintrin.h>
#define SUFFIX _w512
#define k_saxpy k_saxpy_compiler
#include "../kernels.c"
#undef k_saxpy
__declspec(noinline) void k_saxpy_w512(float *restrict y, const float *restrict x, float a, size_t n) {
  __m512 va = _mm512_set1_ps(a);
  size_t i = 0;
  for (; i + 64 <= n; i += 64) {
    __m512 y0 = _mm512_fmadd_ps(va, _mm512_loadu_ps(x + i), _mm512_loadu_ps(y + i));
    __m512 y1 = _mm512_fmadd_ps(va, _mm512_loadu_ps(x + i + 16), _mm512_loadu_ps(y + i + 16));
    __m512 y2 = _mm512_fmadd_ps(va, _mm512_loadu_ps(x + i + 32), _mm512_loadu_ps(y + i + 32));
    __m512 y3 = _mm512_fmadd_ps(va, _mm512_loadu_ps(x + i + 48), _mm512_loadu_ps(y + i + 48));
    _mm512_storeu_ps(y + i, y0); _mm512_storeu_ps(y + i + 16, y1);
    _mm512_storeu_ps(y + i + 32, y2); _mm512_storeu_ps(y + i + 48, y3);
  }
  for (; i + 16 <= n; i += 16)
    _mm512_storeu_ps(y + i, _mm512_fmadd_ps(va, _mm512_loadu_ps(x + i), _mm512_loadu_ps(y + i)));
  if (i < n) {
    __mmask16 m = (__mmask16)_bzhi_u32(0xFFFFu, (unsigned)(n - i));
    __m512 v = _mm512_fmadd_ps(va, _mm512_maskz_loadu_ps(m, x + i), _mm512_maskz_loadu_ps(m, y + i));
    _mm512_mask_storeu_ps(y + i, m, v);
  }
}
