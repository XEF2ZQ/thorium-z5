// int: H.264 encoding with openh264 (Chromium's WebRTC encoder), C++ paths only (no X86_ASM), the role
// x264 plays in 525.x264. 1280x720 synthetic camera-like video (panning texture, moving objects, noise),
// high-complexity mode, one thread, 2.5 Mbit/s. Checksum: the bitstream.
#include "harness.h"
#include "codec_api.h"
#include <math.h>
#include <vector>

static void frame(int t, int W, int H, uint8_t *y, uint8_t *u, uint8_t *v, h_rng *r) {
  for (int j = 0; j < H; j++)
    for (int i = 0; i < W; i++) {
      double bx = i + 3.0 * t, by = j + 1.2 * t;
      double val = 120 + 50 * sin(bx * 0.031) * cos(by * 0.027) + 25 * sin((bx + by) * 0.11);
      for (int k = 0; k < 4; k++) {  // moving objects with their own texture
        double cx = fmod(200 + k * 270 + t * (4 + k * 2.5), W + 200) - 100, cy = 150 + k * 130 + 40 * sin(t * 0.07 + k);
        double dx = i - cx, dy = j - cy;
        if (dx * dx + dy * dy < 90.0 * 90.0) val = 60 + k * 40 + 35 * sin(dx * 0.3 + t * 0.2) * sin(dy * 0.25);
      }
      val += (double)(h_next(r) % 9) - 4;
      y[j * W + i] = (uint8_t)(val < 0 ? 0 : val > 255 ? 255 : val);
    }
  for (int j = 0; j < H / 2; j++)
    for (int i = 0; i < W / 2; i++) {
      u[j * W / 2 + i] = (uint8_t)(128 + 40 * sin((i + 1.5 * t) * 0.02));
      v[j * W / 2 + i] = (uint8_t)(128 + 40 * cos((j + 0.6 * t) * 0.025));
    }
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int W = 1280, H = 720, N = 30 * scale;
  ISVCEncoder *enc = nullptr;
  if (WelsCreateSVCEncoder(&enc) || !enc) h_fail("create");
  SEncParamExt p;
  enc->GetDefaultParams(&p);
  p.iUsageType = CAMERA_VIDEO_REAL_TIME;
  p.fMaxFrameRate = 30;
  p.iPicWidth = W; p.iPicHeight = H;
  p.iTargetBitrate = 2500000;
  p.iRCMode = RC_BITRATE_MODE;
  p.iComplexityMode = HIGH_COMPLEXITY;
  p.iMultipleThreadIdc = 1;
  p.iSpatialLayerNum = 1;
  p.iTemporalLayerNum = 1;
  p.uiIntraPeriod = 60;
  p.bEnableDenoise = true;
  p.bEnableBackgroundDetection = true;
  p.bEnableAdaptiveQuant = true;
  p.sSpatialLayers[0].iVideoWidth = W;
  p.sSpatialLayers[0].iVideoHeight = H;
  p.sSpatialLayers[0].fFrameRate = 30;
  p.sSpatialLayers[0].iSpatialBitrate = 2500000;
  p.sSpatialLayers[0].sSliceArgument.uiSliceMode = SM_SINGLE_SLICE;
  if (enc->InitializeExt(&p)) h_fail("init");
  std::vector<uint8_t> y(W * H), u(W * H / 4), v(W * H / 4);
  h_rng r = {17};
  uint64_t ck = H_FNV0;
  size_t total = 0;
  for (int t = 0; t < N; t++) {
    frame(t, W, H, y.data(), u.data(), v.data(), &r);
    SSourcePicture pic = {};
    pic.iColorFormat = videoFormatI420;
    pic.iPicWidth = W; pic.iPicHeight = H;
    pic.iStride[0] = W; pic.iStride[1] = pic.iStride[2] = W / 2;
    pic.pData[0] = y.data(); pic.pData[1] = u.data(); pic.pData[2] = v.data();
    pic.uiTimeStamp = t * 33;
    SFrameBSInfo info = {};
    if (enc->EncodeFrame(&pic, &info) != cmResultSuccess) h_fail("encode");
    for (int l = 0; l < info.iLayerNum; l++) {
      SLayerBSInfo &L = info.sLayerInfo[l];
      int sz = 0;
      for (int k = 0; k < L.iNalCount; k++) sz += L.pNalLengthInByte[k];
      ck = h_fnv(ck, L.pBsBuf, sz);
      total += sz;
    }
  }
  enc->Uninitialize();
  WelsDestroySVCEncoder(enc);
  return h_fnv(ck, &total, sizeof total);
}
H_MAIN("h264enc")
