/* int: zlib deflate/inflate (PNG, gzip, HTTP). Compresses the whole corpus at levels 1, 6 and 9
 * and inflates each result several times, verifying the round trip; scale = repetitions. */
#include "harness.h"
#include "zlib.h"

static uint64_t run(const char *in, int scale) {
  size_t n;
  unsigned char *src = h_read(in, "corpus.bin", &n);
  uLong len = (uLong)n;
  uLong cap = compressBound(len);
  unsigned char *dst = malloc(cap), *out = malloc(len);
  static const int levels[] = {1, 6, 9};
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++)
  for (int k = 0; k < 3; k++) {
    uLongf c = cap;
    if (compress2(dst, &c, src, len, levels[k]) != Z_OK) h_fail("compress");
    for (int rep = 0; rep < 6; rep++) {
      uLongf d = len;
      if (uncompress(out, &d, dst, c) != Z_OK || d != len || memcmp(out, src, len)) h_fail("uncompress");
    }
    ck = h_fnv(h_fnv(ck, dst, c), &c, sizeof c);
  }
  return ck;
}
H_MAIN("zlib")
