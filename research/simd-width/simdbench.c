/* 256-bit vs 512-bit auto-vectorization microbenchmark for Zen 5 / Zen 5c (Strix Point).
 * The same kernels.c is compiled twice (suffix _w256, _w512); this driver runs both
 * on one pinned logical CPU, alternating A/B, and prints one JSON object per run with
 * QPC timestamps so run.py can integrate per-core RAPL energy over each window.
 *
 * usage: simdbench.exe <logical_cpu> <reps> <seconds_per_run>
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <windows.h>

#define DECL(sfx)                                                                         \
  void k_saxpy_##sfx(float *restrict, const float *restrict, float, size_t);              \
  uint32_t k_sum_u32_##sfx(const uint32_t *restrict, size_t);                             \
  uint32_t k_count_u8_##sfx(const uint8_t *restrict, uint8_t, size_t);                    \
  void k_blend_u8_##sfx(uint8_t *restrict, const uint8_t *restrict, uint8_t, size_t);
DECL(w256)
DECL(w512)

static volatile uint64_t sink;
static LARGE_INTEGER qf;
static int64_t qpc(void) { LARGE_INTEGER t; QueryPerformanceCounter(&t); return t.QuadPart; }

/* Core clock estimate: 8 dependent 1-cycle adds per iteration (dec/jnz is independent). */
static double ghz(void) {
  const uint64_t iters = 4000000;
  uint64_t x = 0, n = iters;
  int64_t t0 = qpc();
  __asm__ volatile(
      "1:\n\t"
      "add $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\t"
      "add $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\t"
      "dec %1\n\tjnz 1b\n\t"
      : "+r"(x), "+r"(n));
  int64_t t1 = qpc();
  sink += x;
  return 8.0 * iters / ((double)(t1 - t0) / qf.QuadPart) / 1e9;
}

typedef struct { const char *name; size_t elem_bytes; int arrays; } kinfo;
static const kinfo K[] = {{"saxpy_f32", 4, 2}, {"sum_u32", 4, 1}, {"count_u8", 1, 1}, {"blend_u8", 1, 2}};
static const struct { const char *name; size_t bytes; } SIZES[] = {
    {"L1", 16u << 10}, {"L2", 512u << 10}, {"DRAM", 64u << 20}};

static void *A, *B;

static void call(int k, int w, size_t n) {
  switch (k * 2 + w) {
    case 0: k_saxpy_w256((float *)A, (const float *)B, 1.0001f, n); break;
    case 1: k_saxpy_w512((float *)A, (const float *)B, 1.0001f, n); break;
    case 2: sink += k_sum_u32_w256((const uint32_t *)A, n); break;
    case 3: sink += k_sum_u32_w512((const uint32_t *)A, n); break;
    case 4: sink += k_count_u8_w256((const uint8_t *)A, 7, n); break;
    case 5: sink += k_count_u8_w512((const uint8_t *)A, 7, n); break;
    case 6: k_blend_u8_w256((uint8_t *)A, (const uint8_t *)B, 200, n); break;
    case 7: k_blend_u8_w512((uint8_t *)A, (const uint8_t *)B, 200, n); break;
  }
}

static void fill(size_t bytes) {
  uint32_t s = 12345;
  for (size_t i = 0; i < bytes; i++) {
    s = s * 1103515245u + 12345u;
    ((uint8_t *)A)[i] = (uint8_t)(s >> 16);
    ((uint8_t *)B)[i] = (uint8_t)(s >> 8);
  }
  /* keep floats finite and small */
  for (size_t i = 0; i < bytes / 4; i++) { ((float *)A)[i] = 1.0f; ((float *)B)[i] = 0.5f; }
}

/* One timed run: repeat the kernel until `seconds` elapsed (checked every block). */
static void run(int cpu, int k, int s, int w, int rep, double seconds) {
  size_t n = SIZES[s].bytes / K[k].arrays / K[k].elem_bytes;
  call(k, w, n); /* warm */
  double g0 = ghz();
  int64_t limit = (int64_t)(seconds * qf.QuadPart), t0 = qpc(), t1;
  uint64_t calls = 0;
  size_t block = n >= (1u << 20) ? 1 : (size_t)((4u << 20) / (n * K[k].elem_bytes) + 1);
  do {
    for (size_t i = 0; i < block; i++) call(k, w, n);
    calls += block;
    t1 = qpc();
  } while (t1 - t0 < limit);
  double g1 = ghz();
  double sec = (double)(t1 - t0) / qf.QuadPart;
  printf("{\"type\":\"long\",\"cpu\":%d,\"kernel\":\"%s\",\"size\":\"%s\",\"width\":%d,\"rep\":%d,"
         "\"n\":%zu,\"calls\":%llu,\"q0\":%lld,\"q1\":%lld,\"sec\":%.6f,\"ghz\":%.4f,"
         "\"ns_per_elem\":%.6f}\n",
         cpu, K[k].name, SIZES[s].name, w ? 512 : 256, rep, n, (unsigned long long)calls,
         (long long)t0, (long long)t1, sec, (g0 + g1) / 2,
         sec * 1e9 / ((double)calls * (double)n));
  fflush(stdout);
}

/* Short trip counts: saxpy with n = 1..128, L1-resident, call overhead included. */
static void sweep(int cpu, int rep) {
  const uint64_t calls = 200000;
  for (size_t n = 1; n <= 128; n++) {
    double ns[2];
    for (int j = 0; j < 2; j++) {
      int w = (rep + (int)n + j) & 1; /* alternate which width goes first */
      call(0, w, n);
      int64_t t0 = qpc();
      for (uint64_t i = 0; i < calls; i++) call(0, w, n);
      int64_t t1 = qpc();
      ns[w] = (double)(t1 - t0) * 1e9 / qf.QuadPart / calls;
    }
    printf("{\"type\":\"short\",\"cpu\":%d,\"rep\":%d,\"n\":%zu,\"ns_256\":%.4f,\"ns_512\":%.4f}\n",
           cpu, rep, n, ns[0], ns[1]);
  }
  fflush(stdout);
}

int main(int argc, char **argv) {
  int cpu = argc > 1 ? atoi(argv[1]) : 2;
  int reps = argc > 2 ? atoi(argv[2]) : 5;
  double seconds = argc > 3 ? atof(argv[3]) : 0.5;
  QueryPerformanceFrequency(&qf);
  if (!SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu)) return 2;
  SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
  size_t max = SIZES[2].bytes;
  A = _aligned_malloc(max, 64);
  B = _aligned_malloc(max, 64);
  if (!A || !B) return 3;
  fill(max);
  printf("{\"type\":\"start\",\"cpu\":%d,\"qpc_freq\":%lld,\"ghz_idle\":%.3f}\n", cpu,
         (long long)qf.QuadPart, ghz());
  for (int rep = 0; rep < reps; rep++) {
    for (int k = 0; k < 4; k++)
      for (int s = 0; s < 3; s++) {
        int first = rep & 1; /* ABBA across reps */
        run(cpu, k, s, first, rep, seconds);
        run(cpu, k, s, !first, rep, seconds);
      }
    sweep(cpu, rep);
  }
  printf("{\"type\":\"end\",\"sink\":%llu}\n", (unsigned long long)sink);
  return 0;
}
