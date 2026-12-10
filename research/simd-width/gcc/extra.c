/* Two follow-up measurements, reusing gccbench.c (same arms, buffers, harness).
 *
 *   extra random <cpu> <reps>   random length 1..128 on every call, generated on the fly by xorshift64
 *                               (never repeats within a run, so the branch predictor cannot memorize it;
 *                               gccbench's 4096-entry table repeated 50x could be learned). Every arm
 *                               gets the same sequence. Output format = gccbench random.
 *   extra layout <cpu>          long saxpy (L1, n = 2048) vs the distance between y and x: one 8 MB
 *                               block, x placed at 32 distances (all = 2112 mod 4096, as in gccbench).
 */
#define main gccbench_main
#include "gccbench.c"
#undef main

static uint64_t xs;
__declspec(noinline) void run_calls_prng(int k, int a, int rot, uint64_t calls) {
  uint64_t s = 0, x = xs;
#define NEXT (x ^= x << 13, x ^= x >> 7, x ^= x << 17, (size_t)(1 + (x >> 57)))
  switch (k) {
    case 0: { saxpy_t f = ARMS[a].sx;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f((float *)(FA + o), (const float *)(FB + o), 1.0001f, NEXT); } break; }
    case 1: { sum_t f = ARMS[a].su;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f((const uint32_t *)(BA + o), NEXT); } break; }
    case 2: { count_t f = ARMS[a].cn;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f(BA + o, 7, NEXT); } break; }
    default: { blend_t f = ARMS[a].bl;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f(BA + o, BB + o, 200, NEXT); } break; }
  }
#undef NEXT
  xs = x;
  sink += s;
}
static void (*volatile RUNP)(int, int, int, uint64_t) = run_calls_prng;

static void random2(int cpu, int rep) {
  const uint64_t calls = 200000;
  for (int k = 0; k < 4; k++)
    for (int rot = 1; rot >= 0; rot--) {
      if (!rot && (k == 1 || k == 2)) continue;
      double ns[NARM], g0 = ghz();
      for (int j = 0; j < NARM; j++) {
        int a = (j + rep + k) % NARM;
        if (k == 0) reset_floats(16 * SLOT);
        xs = 0xD1B54A32D192ED03ull ^ (uint64_t)(rep + 1); RUNP(k, a, rot, 20000); /* warm, other seed */
        xs = 0x9E3779B97F4A7C15ull + (uint64_t)rep;                            /* same per arm */
        int64_t t0 = qpc();
        RUNP(k, a, rot, calls);
        int64_t t1 = qpc();
        ns[a] = (double)(t1 - t0) * 1e9 / qf.QuadPart / calls;
      }
      double g1 = ghz();
      printf("{\"type\":\"random\",\"cpu\":%d,\"rep\":%d,\"kernel\":\"%s\",\"mode\":\"%s\",\"ghz\":%.4f,\"ns\":{",
             cpu, rep, KN[k], rot ? "rotate" : "fixed", (g0 + g1) / 2);
      for (int a = 0; a < NARM; a++) printf("%s\"%s\":%.4f", a ? "," : "", ARMS[a].name, ns[a]);
      printf("}}\n");
      fflush(stdout);
    }
}

static void layout(int cpu) {
  uint8_t *blk = _aligned_malloc(8u << 20, 2u << 20);
  const size_t n = 2048; /* L1: 16 KB for both arrays */
  rng = 99;
  for (int t = 0; t < 32; t++) {
    size_t d = 2112 + 4096 * (size_t)(1 + rnd() % 1500); /* < 6.2 MB */
    FA = blk; FB = blk + d;
    double ns[NARM];
    for (int j = 0; j < NARM; j++) {
      int a = (j + t) % NARM;
      double best[3];
      for (int r = 0; r < 3; r++) {
        reset_floats(n * 4 + 64);
        for (size_t i = 0; i < n + 16; i++) ((float *)FB)[i] = 0.5f;
        RUN(0, a, n, 0, 64);
        int64_t t0 = qpc();
        RUN(0, a, n, 0, 3000);
        int64_t t1 = qpc();
        best[r] = (double)(t1 - t0) * 1e9 / qf.QuadPart / 3000;
      }
      double m = best[0] < best[1] ? (best[1] < best[2] ? best[1] : (best[0] < best[2] ? best[2] : best[0]))
                                   : (best[0] < best[2] ? best[0] : (best[1] < best[2] ? best[2] : best[1]));
      ns[a] = m; /* median of 3 */
    }
    printf("{\"type\":\"layout\",\"cpu\":%d,\"distance\":%zu,\"ghz\":%.4f,\"ns\":{", cpu, d, ghz());
    for (int a = 0; a < NARM; a++) printf("%s\"%s\":%.3f", a ? "," : "", ARMS[a].name, ns[a]);
    printf("}}\n");
    fflush(stdout);
  }
}

int main(int argc, char **argv) {
  QueryPerformanceFrequency(&qf);
  FA = _aligned_malloc(REGION + 4096, 4096); FB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  BA = _aligned_malloc(REGION + 4096, 4096); BB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  fill_bytes(); reset_floats(REGION);
  const char *mode = argc > 1 ? argv[1] : "random";
  int cpu = argc > 2 ? atoi(argv[2]) : 2, reps = argc > 3 ? atoi(argv[3]) : 9;
  if (!SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu)) return 2;
  SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
  if (!strcmp(mode, "random")) for (int rep = 0; rep < reps; rep++) random2(cpu, rep);
  else if (!strcmp(mode, "layout")) layout(cpu);
  else return 1;
  printf("{\"type\":\"end\",\"sink\":%llu}\n", (unsigned long long)sink);
  return 0;
}
