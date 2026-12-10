/* int: Brotli, the web's content encoding. Compresses the whole corpus at qualities 5 and 9,
 * its first eighth at 11, and decompresses each result several times, verifying the round trip; scale = repetitions. */
#include "harness.h"
#include <brotli/encode.h>
#include <brotli/decode.h>

static uint64_t run(const char *in, int scale) {
  size_t n;
  unsigned char *src = h_read(in, "corpus.bin", &n);
  size_t len = n;
  size_t cap = BrotliEncoderMaxCompressedSize(len);
  unsigned char *dst = malloc(cap), *out = malloc(len);
  static const int q[] = {5, 9, 11};
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++)
  for (int k = 0; k < 3; k++) {
    size_t l = q[k] == 11 ? len / 8 : len, c = cap;
    if (!BrotliEncoderCompress(q[k], 22, BROTLI_MODE_GENERIC, l, src, &c, dst)) h_fail("compress");
    for (int rep = 0; rep < 6; rep++) {
      size_t d = len;
      if (BrotliDecoderDecompress(c, dst, &d, out) != BROTLI_DECODER_RESULT_SUCCESS || d != l || memcmp(out, src, l))
        h_fail("decompress");
    }
    ck = h_fnv(h_fnv(ck, dst, c), &c, sizeof c);
  }
  return ck;
}
H_MAIN("brotli")
