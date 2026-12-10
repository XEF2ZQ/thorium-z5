/* int: LZMA compression (the algorithm of 557.xz). Compresses the whole corpus at the 7-Zip
 * "normal" setting (16 MiB dictionary, binary-tree match finder), decompresses and verifies; scale = repetitions. */
#include "harness.h"
#include "LzmaEnc.h"
#include "LzmaDec.h"
#include "Alloc.h"

static uint64_t run(const char *in, int scale) {
  size_t n;
  unsigned char *src = h_read(in, "corpus.bin", &n);
  size_t len = n;
  CLzmaEncProps p;
  LzmaEncProps_Init(&p);
  p.level = 6;
  p.dictSize = 1 << 24;
  p.numThreads = 1;
  LzmaEncProps_Normalize(&p);
  size_t cap = len + len / 3 + 4096, clen = cap, plen = LZMA_PROPS_SIZE;
  unsigned char *dst = malloc(cap), props[LZMA_PROPS_SIZE];
  unsigned char *out = malloc(len);
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
  clen = cap; plen = LZMA_PROPS_SIZE;
  if (LzmaEncode(dst, &clen, src, len, &p, props, &plen, 0, NULL, &g_Alloc, &g_Alloc) != SZ_OK) h_fail("encode");
  SizeT dlen = len, slen = clen;
  ELzmaStatus status;
  if (LzmaDecode(out, &dlen, dst, &slen, props, plen, LZMA_FINISH_END, &status, &g_Alloc) != SZ_OK || dlen != len ||
      memcmp(out, src, len))
    h_fail("decode");
  ck = h_fnv(h_fnv(ck, dst, clen), &clen, sizeof clen);
  }
  return ck;
}
H_MAIN("lzma")
