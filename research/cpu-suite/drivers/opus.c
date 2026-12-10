/* fp: Opus audio coding (Chromium's and WebRTC's audio codec), float build without the x86 intrinsics.
 * 40 s of synthetic stereo music at 48 kHz (harmonic notes with envelopes and noise) encoded at 128 kbit/s
 * (CELT, complexity 10) and 40 s of a mono speech-like signal at 24 kbit/s (SILK float path), both decoded.
 * Checksum: packets and decoded samples. */
#include "harness.h"
#include <math.h>
#include "opus.h"

static void music(float *x, int n, h_rng *r) {
  for (int i = 0; i < n; i++) {
    double t = i / 48000.0, v = 0;
    int note = (int)(t * 4) % 12;
    double f0 = 110.0 * pow(2.0, note / 12.0), env = exp(-fmod(t, 0.25) * 6);
    for (int h = 1; h <= 8; h++) v += env * sin(2 * 3.14159265358979 * f0 * h * t) / h;
    v += 0.02 * (h_unit(r) - 0.5);
    x[2 * i] = (float)(0.3 * v);
    x[2 * i + 1] = (float)(0.3 * v * (0.8 + 0.2 * sin(t)));
  }
}
static void speech(float *x, int n, h_rng *r) {
  double ph = 0;
  for (int i = 0; i < n; i++) {
    double t = i / 48000.0, f0 = 120 + 40 * sin(t * 3.1), voiced = sin(t * 2.3) > -0.3;
    ph += 2 * 3.14159265358979 * f0 / 48000.0;
    double v = 0;
    for (int h = 1; h <= 20; h++) v += sin(h * ph) * exp(-h * 0.25) * (1 + 0.5 * sin(t * 7 + h));
    x[i] = (float)(0.25 * (voiced ? v : 0) + 0.05 * (h_unit(r) - 0.5));
  }
}
static uint64_t codec(const float *pcm, int ch, int frames, int app, int bitrate, uint64_t ck, int first) {
  int err;
  OpusEncoder *e = opus_encoder_create(48000, ch, app, &err);
  OpusDecoder *d = opus_decoder_create(48000, ch, &err);
  opus_encoder_ctl(e, OPUS_SET_BITRATE(bitrate));
  opus_encoder_ctl(e, OPUS_SET_COMPLEXITY(10));
  unsigned char pkt[4000];
  float out[960 * 2];
  for (int f = 0; f < frames; f++) {
    int len = opus_encode_float(e, pcm + (size_t)f * 960 * ch, 960, pkt, sizeof pkt);
    if (len < 0) h_fail("encode");
    int n = opus_decode_float(d, pkt, len, out, 960, 0);
    if (n != 960) h_fail("decode");
    if (first) ck = h_fnv(h_fnv(ck, pkt, len), out, sizeof(float) * 960 * ch);
  }
  opus_encoder_destroy(e);
  opus_decoder_destroy(d);
  return ck;
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int frames = 2000;  /* 40 s */
  float *m = malloc(sizeof(float) * 960 * 2 * frames), *s = malloc(sizeof(float) * 960 * frames);
  h_rng r = {29};
  music(m, 960 * frames, &r);
  speech(s, 960 * frames, &r);
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    ck = codec(m, 2, frames, OPUS_APPLICATION_AUDIO, 128000, ck, rep == 0);
    ck = codec(s, 1, frames, OPUS_APPLICATION_VOIP, 24000, ck, rep == 0);
  }
  return ck;
}
H_MAIN("opus")
