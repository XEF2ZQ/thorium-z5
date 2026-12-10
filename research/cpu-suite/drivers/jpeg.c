/* int: JPEG (libjpeg-turbo, Chromium's JPEG codec) without its SIMD code, so the DCT, colour conversion
 * and resampling loops are the compiler's. A synthetic 4096x3072 photo-like RGB image: baseline 4:2:0
 * at quality 90 and progressive at quality 75, each decoded back to RGB. Checksum: all streams and pixels. */
#include "harness.h"
#include <math.h>
#include "jpeglib.h"

static uint64_t ck;
static void encode(const unsigned char *rgb, int w, int h, int q, int prog, unsigned char **out, unsigned long *len) {
  struct jpeg_compress_struct c;
  struct jpeg_error_mgr e;
  c.err = jpeg_std_error(&e);
  jpeg_create_compress(&c);
  *out = NULL; *len = 0;
  jpeg_mem_dest(&c, out, len);
  c.image_width = w; c.image_height = h; c.input_components = 3; c.in_color_space = JCS_RGB;
  jpeg_set_defaults(&c);
  jpeg_set_quality(&c, q, TRUE);
  c.optimize_coding = TRUE;
  if (prog) jpeg_simple_progression(&c);
  jpeg_start_compress(&c, TRUE);
  while (c.next_scanline < c.image_height) {
    JSAMPROW row = (JSAMPROW)(rgb + (size_t)c.next_scanline * w * 3);
    jpeg_write_scanlines(&c, &row, 1);
  }
  jpeg_finish_compress(&c);
  jpeg_destroy_compress(&c);
}
static void decode(const unsigned char *jpg, unsigned long len, unsigned char *rgb, int fast) {
  struct jpeg_decompress_struct d;
  struct jpeg_error_mgr e;
  d.err = jpeg_std_error(&e);
  jpeg_create_decompress(&d);
  jpeg_mem_src(&d, jpg, len);
  jpeg_read_header(&d, TRUE);
  d.out_color_space = JCS_RGB;
  d.dct_method = fast ? JDCT_IFAST : JDCT_ISLOW;
  d.do_fancy_upsampling = !fast;
  jpeg_start_decompress(&d);
  while (d.output_scanline < d.output_height) {
    JSAMPROW row = (JSAMPROW)(rgb + (size_t)d.output_scanline * d.output_width * 3);
    jpeg_read_scanlines(&d, &row, 1);
  }
  jpeg_finish_decompress(&d);
  jpeg_destroy_decompress(&d);
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int W = 4096, H = 3072;
  unsigned char *rgb = malloc((size_t)W * H * 3), *dec = malloc((size_t)W * H * 3);
  h_rng r = {13};
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++) {
      double base = 0.5 + 0.35 * sin(x * 0.004 + y * 0.003) * cos(y * 0.006);
      double tex = 0.08 * sin(x * 0.21) * sin(y * 0.17) + 0.04 * (h_unit(&r) - 0.5);
      int edge = ((x / 512) + (y / 384)) & 1 ? 30 : 0;
      unsigned char *p = rgb + ((size_t)y * W + x) * 3;
      double v = 255 * (base + tex) + edge;
      p[0] = (unsigned char)fmin(255, fmax(0, v));
      p[1] = (unsigned char)fmin(255, fmax(0, v * 0.8 + 20 * sin(x * 0.01)));
      p[2] = (unsigned char)fmin(255, fmax(0, 255 - v * 0.7));
    }
  ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    for (int k = 0; k < 2; k++) {
      unsigned char *jpg; unsigned long len;
      encode(rgb, W, H, k ? 75 : 90, k, &jpg, &len);
      decode(jpg, len, dec, 0);
      if (rep == 0) ck = h_fnv(h_fnv(ck, jpg, len), dec, (size_t)W * H * 3);
      decode(jpg, len, dec, 1);
      if (rep == 0) ck = h_fnv(ck, dec, (size_t)W * H * 3);
      free(jpg);
    }
  }
  return ck;
}
H_MAIN("jpeg")
