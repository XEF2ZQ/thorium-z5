// int: libyuv (Chromium's video frame scaling and colour conversion), C paths only (LIBYUV_DISABLE_X86).
// A synthetic 3840x2160 I420 frame: box and bilinear down/up-scaling, I420<->ARGB conversion, ARGB scaling
// and 90-degree rotation. Checksum: every output plane.
#include "harness.h"
#include "libyuv.h"
#include <math.h>
#include <vector>

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int W = 3840, H = 2160;
  std::vector<uint8_t> y(W * H), u(W * H / 4), v(W * H / 4);
  h_rng r = {5};
  for (int j = 0; j < H; j++)
    for (int i = 0; i < W; i++)
      y[j * W + i] = (uint8_t)(128 + 60 * sin(i * 0.011 + j * 0.007) + 30 * sin(i * 0.13) * cos(j * 0.09) +
                               (int)(h_next(&r) % 17) - 8);
  for (int j = 0; j < H / 2; j++)
    for (int i = 0; i < W / 2; i++) {
      u[j * W / 2 + i] = (uint8_t)(128 + 50 * sin(i * 0.02 - j * 0.015));
      v[j * W / 2 + i] = (uint8_t)(128 + 50 * cos(i * 0.017 + j * 0.021));
    }
  struct Size { int w, h; libyuv::FilterMode f; } sizes[] = {
      {1920, 1080, libyuv::kFilterBox}, {1280, 720, libyuv::kFilterBilinear}, {640, 360, libyuv::kFilterBox},
      {2560, 1440, libyuv::kFilterBilinear}};
  std::vector<uint8_t> oy(W * H), ou(W * H / 4), ov(W * H / 4), argb(W * H * 4), argb2(W * H * 4),
      ry(W * H), ru(W * H / 4), rv(W * H / 4);
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    for (auto &s : sizes) {
      libyuv::I420Scale(y.data(), W, u.data(), W / 2, v.data(), W / 2, W, H, oy.data(), s.w, ou.data(), s.w / 2,
                        ov.data(), s.w / 2, s.w, s.h, s.f);
      libyuv::I420Scale(oy.data(), s.w, ou.data(), s.w / 2, ov.data(), s.w / 2, s.w, s.h, ry.data(), W, ru.data(),
                        W / 2, rv.data(), W / 2, W, H, libyuv::kFilterBilinear);
      if (rep == 0) ck = h_fnv(h_fnv(ck, oy.data(), s.w * s.h), ry.data(), W * H);
    }
    libyuv::I420ToARGB(y.data(), W, u.data(), W / 2, v.data(), W / 2, argb.data(), W * 4, W, H);
    libyuv::ARGBScale(argb.data(), W * 4, W, H, argb2.data(), 1920 * 4, 1920, 1080, libyuv::kFilterBilinear);
    libyuv::ARGBToI420(argb.data(), W * 4, ry.data(), W, ru.data(), W / 2, rv.data(), W / 2, W, H);
    libyuv::I420Rotate(y.data(), W, u.data(), W / 2, v.data(), W / 2, oy.data(), H, ou.data(), H / 2, ov.data(),
                       H / 2, W, H, libyuv::kRotate90);
    if (rep == 0) {
      ck = h_fnv(ck, argb2.data(), 1920 * 1080 * 4);
      ck = h_fnv(h_fnv(ck, ry.data(), W * H), ru.data(), W * H / 4);
      ck = h_fnv(ck, oy.data(), W * H);
    }
  }
  return ck;
}
H_MAIN("libyuv")
