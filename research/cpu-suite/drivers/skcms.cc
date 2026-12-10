// fp: colour management with skcms (Skia's ICC engine, used for every image and canvas in Chromium), in
// SKCMS_PORTABLE mode: its hand-written 8- and 16-lane pipelines are off and the per-pixel float pipeline
// is left to the compiler. A 2048x2048 image through sRGB -> Display P3, Rec.2020 PQ -> sRGB (float out),
// P3 half-float premultiplied -> sRGB, and Rec.2020 HLG -> sRGB. Checksum: every output pixel.
#include "harness.h"
#include "skcms.h"
#include <math.h>
#include <vector>

template <typename... A> static bool tr(int id, A... a) {
  bool ok = skcms_Transform(a...);
  if (!ok) fprintf(stderr, "transform %d refused\n", id);
  return ok;
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int W = 2048, H = 2048, n = W * H;
  std::vector<uint8_t> rgba(n * 4), out8(n * 4);
  std::vector<float> outf(n * 4);
  std::vector<uint16_t> half(n * 4);
  h_rng r = {31};
  for (int i = 0; i < n; i++) {
    int x = i % W, y = i / W;
    rgba[4 * i + 0] = (uint8_t)(127 + 127 * sin(x * 0.01));
    rgba[4 * i + 1] = (uint8_t)(127 + 127 * cos(y * 0.013));
    rgba[4 * i + 2] = (uint8_t)(h_next(&r) & 255);
    rgba[4 * i + 3] = (uint8_t)(128 + (x ^ y) % 128);
  }
  skcms_Matrix3x3 p3, rec2020;
  skcms_PrimariesToXYZD50(0.680f, 0.320f, 0.265f, 0.690f, 0.150f, 0.060f, 0.3127f, 0.3290f, &p3);
  skcms_PrimariesToXYZD50(0.708f, 0.292f, 0.170f, 0.797f, 0.131f, 0.046f, 0.3127f, 0.3290f, &rec2020);
  skcms_TransferFunction pq, hlg;
  skcms_TransferFunction_makePQ(&pq, 203.0f);
  skcms_TransferFunction_makeHLG(&hlg, 203.0f, 1000.0f, 1.2f);
  const skcms_ICCProfile *srgb = skcms_sRGB_profile();
  skcms_ICCProfile P3, PQ, HLG;
  skcms_Init(&P3); skcms_SetTransferFunction(&P3, &srgb->trc[0].parametric); skcms_SetXYZD50(&P3, &p3);
  skcms_Init(&PQ); skcms_SetTransferFunction(&PQ, &pq); skcms_SetXYZD50(&PQ, &rec2020);
  skcms_Init(&HLG); skcms_SetTransferFunction(&HLG, &hlg); skcms_SetXYZD50(&HLG, &rec2020);
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    bool ok = tr(1, rgba.data(), skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Unpremul, srgb, out8.data(),
                              skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Unpremul, &P3, n);
    if (rep == 0) ck = h_fnv(ck, out8.data(), out8.size());
    ok &= tr(2, rgba.data(), skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Unpremul, &PQ, outf.data(),
                          skcms_PixelFormat_RGBA_ffff, skcms_AlphaFormat_Unpremul, srgb, n);
    if (rep == 0) ck = h_fnv(ck, outf.data(), outf.size() * 4);
    ok &= tr(3, rgba.data(), skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Unpremul, &P3, half.data(),
                          skcms_PixelFormat_RGBA_hhhh, skcms_AlphaFormat_PremulAsEncoded, &P3, n);
    ok &= tr(4, half.data(), skcms_PixelFormat_RGBA_hhhh, skcms_AlphaFormat_PremulAsEncoded, &P3, out8.data(),
                          skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Unpremul, srgb, n);
    if (rep == 0) ck = h_fnv(h_fnv(ck, half.data(), half.size() * 2), out8.data(), out8.size());
    ok &= tr(5, rgba.data(), skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Opaque, &HLG, out8.data(),
                          skcms_PixelFormat_RGBA_8888, skcms_AlphaFormat_Opaque, srgb, n);
    if (rep == 0) ck = h_fnv(ck, out8.data(), out8.size());
    if (!ok) h_fail("transform");
  }
  return ck;
}
H_MAIN("skcms")
