/* int: Zstandard. Compresses the whole corpus at levels 1, 3, 9 and 15, and decompresses
 * each result several times, verifying the round trip; scale = repetitions. */
#include "harness.h"
#include "zstd.h"

static uint64_t run(const char *in, int scale) {
  size_t n;
  unsigned char *src = h_read(in, "corpus.bin", &n);
  size_t len = n;
  size_t cap = ZSTD_compressBound(len);
  unsigned char *dst = malloc(cap), *out = malloc(len);
  static const int levels[] = {1, 3, 9, 15};
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++)
  for (int k = 0; k < 4; k++) {
    size_t c = ZSTD_compress(dst, cap, src, len, levels[k]);
    if (ZSTD_isError(c)) h_fail("compress");
    for (int rep = 0; rep < 8; rep++) {
      size_t d = ZSTD_decompress(out, len, dst, c);
      if (ZSTD_isError(d) || d != len || memcmp(out, src, len)) h_fail("decompress");
    }
    ck = h_fnv(h_fnv(ck, dst, c), &c, sizeof c);
  }
  return ck;
}
H_MAIN("zstd")
