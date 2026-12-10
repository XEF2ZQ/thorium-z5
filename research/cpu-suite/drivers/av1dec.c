/* int: AV1 decoding with dav1d (Chromium's AV1 decoder) without assembly, so its C DSP loops (inverse
 * transforms, loop filter, CDEF, loop restoration, motion compensation) are vectorized by the compiler.
 * The first 90 frames of the browser benchmark's 3840x2160 AV1 clip, one thread. Checksum: every pixel. */
#include "harness.h"
#include <errno.h>
#include "dav1d.h"

static uint64_t ck;
static int npics;
static void drain(Dav1dContext *c, int first) {
  Dav1dPicture pic = {0};
  while (dav1d_get_picture(c, &pic) == 0) {
    if (first) {
      int h = pic.p.h, w = pic.p.w, bpc = pic.p.bpc > 8 ? 2 : 1;
      for (int y = 0; y < h; y++) ck = h_fnv(ck, (uint8_t *)pic.data[0] + (ptrdiff_t)y * pic.stride[0], (size_t)w * bpc);
      for (int pl = 1; pl < 3; pl++)
        for (int y = 0; y < (h + 1) / 2; y++)
          ck = h_fnv(ck, (uint8_t *)pic.data[pl] + (ptrdiff_t)y * pic.stride[1], (size_t)((w + 1) / 2) * bpc);
    }
    npics++;
    dav1d_picture_unref(&pic);
  }
}

static uint64_t run(const char *in, int scale) {
  size_t n;
  unsigned char *ivf = h_read(in, "av1.ivf", &n);
  if (n < 32 || memcmp(ivf, "DKIF", 4)) h_fail("not an IVF file");
  ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    Dav1dSettings s;
    dav1d_default_settings(&s);
    s.n_threads = 1;
    s.max_frame_delay = 1;
    Dav1dContext *c;
    if (dav1d_open(&c, &s)) h_fail("open");
    size_t off = 32;
    while (off + 12 <= n) {
      uint32_t sz = ivf[off] | ivf[off + 1] << 8 | ivf[off + 2] << 16 | (uint32_t)ivf[off + 3] << 24;
      off += 12;
      if (off + sz > n) break;
      Dav1dData d = {0};
      uint8_t *buf = dav1d_data_create(&d, sz);
      memcpy(buf, ivf + off, sz);
      off += sz;
      while (d.sz) {
        int r = dav1d_send_data(c, &d);
        if (r < 0 && r != DAV1D_ERR(EAGAIN)) h_fail("send");
        drain(c, rep == 0);
      }
    }
    Dav1dData empty = {0};
    for (int k = 0; k < 4; k++) { dav1d_send_data(c, &empty); drain(c, rep == 0); }
    dav1d_close(&c);
  }
  return h_fnv(ck, &npics, sizeof npics);
}
H_MAIN("av1dec")
