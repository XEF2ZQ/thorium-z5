/* GCC vs Clang, 256- vs 512-bit, with and without masked epilogues, on the same four kernels
 * (../kernels.c). build.py compiles kernels.c 14 times with a different SUFFIX per arm and links
 * every arm into this one driver, so all arms share the harness, the buffers and the clock.
 *
 *   gccbench check                      outputs of every arm == the shipping arm (c256), n = 0..300 + long
 *   gccbench trace                      exact dynamic instruction histogram per (arm, kernel, n),
 *                                       by single-stepping (trap flag + vectored exception handler)
 *   gccbench time <cpu> <reps> <sec>    timing: short sweep n = 1..256 (rotating and fixed buffers)
 *                                       and long loops (L1, L2), arms in rotated order, core clock
 *                                       from a dependent-add chain, QPC windows for RAPL energy
 *   gccbench random <cpu> <reps>        SUPERSEDED, do not use: random lengths from a 4096-entry table
 *                                       replayed 50x. Zen 5's branch predictor memorizes the replayed
 *                                       sequence, so the arm that runs first in a block looks fast.
 *                                       Use `extra random` (extra.c: xorshift64 lengths, never repeated).
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <intrin.h>
#include <windows.h>

#define DECL(s)                                                                       \
  void k_saxpy_##s(float *restrict, const float *restrict, float, size_t);            \
  uint32_t k_sum_u32_##s(const uint32_t *restrict, size_t);                           \
  uint32_t k_count_u8_##s(const uint8_t *restrict, uint8_t, size_t);                  \
  void k_blend_u8_##s(uint8_t *restrict, const uint8_t *restrict, uint8_t, size_t);
DECL(c256) DECL(c512) DECL(g2_256) DECL(g2_512) DECL(g3_256) DECL(g3_256m) DECL(g3_512) DECL(g3_512m)
DECL(h2_256) DECL(h2_512) DECL(h3_256) DECL(h3_256u) DECL(h3_512) DECL(h3_512u)

typedef void (*saxpy_t)(float *restrict, const float *restrict, float, size_t);
typedef uint32_t (*sum_t)(const uint32_t *restrict, size_t);
typedef uint32_t (*count_t)(const uint8_t *restrict, uint8_t, size_t);
typedef void (*blend_t)(uint8_t *restrict, const uint8_t *restrict, uint8_t, size_t);
typedef struct { const char *name; saxpy_t sx; sum_t su; count_t cn; blend_t bl; } arm_t;
#define ARM(s) {#s, k_saxpy_##s, k_sum_u32_##s, k_count_u8_##s, k_blend_u8_##s}
static const arm_t ARMS[] = {ARM(c256), ARM(c512), ARM(g2_256), ARM(g2_512),
                             ARM(g3_256), ARM(g3_256m), ARM(g3_512), ARM(g3_512m),
                             ARM(h2_256), ARM(h2_512), ARM(h3_256), ARM(h3_256u), ARM(h3_512), ARM(h3_512u)};
#define NARM ((int)(sizeof ARMS / sizeof ARMS[0]))

static const char *KN[4] = {"saxpy_f32", "sum_u32", "count_u8", "blend_u8"};
static const size_t KES[4] = {4, 4, 1, 1}; /* element bytes */
static const int KARR[4] = {2, 1, 1, 2};   /* arrays touched */
static const struct { const char *name; size_t bytes; } SIZES[2] = {{"L1", 16u << 10}, {"L2", 512u << 10}};

#define REGION (2u << 20)
#define SLOT 1088 /* bytes per rotating slot: 256 floats + 64 B; 16 slots = 17 KB per array, L1-resident */
#define SHORT_MAX 256
static uint8_t *FA, *FB, *BA, *BB; /* float pair, byte pair; B = A-region + 2112 B: no 4K aliasing */
static volatile uint64_t sink;
static LARGE_INTEGER qf;
static int64_t qpc(void) { LARGE_INTEGER t; QueryPerformanceCounter(&t); return t.QuadPart; }

static void *kfn(int k, int a) {
  switch (k) {
    case 0: return (void *)ARMS[a].sx;
    case 1: return (void *)ARMS[a].su;
    case 2: return (void *)ARMS[a].cn;
    default: return (void *)ARMS[a].bl;
  }
}

/* The measured loop. Identical for every arm: only the function pointer differs. */
__declspec(noinline) void run_calls(int k, int a, size_t n, int rot, uint64_t calls) {
  uint64_t s = 0;
  switch (k) {
    case 0: { saxpy_t f = ARMS[a].sx;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f((float *)(FA + o), (const float *)(FB + o), 1.0001f, n); } break; }
    case 1: { sum_t f = ARMS[a].su;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f((const uint32_t *)(BA + o), n); } break; }
    case 2: { count_t f = ARMS[a].cn;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f(BA + o, 7, n); } break; }
    default: { blend_t f = ARMS[a].bl;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f(BA + o, BB + o, 200, n); } break; }
  }
  sink += s;
}
static void (*volatile RUN)(int, int, size_t, int, uint64_t) = run_calls;

/* Same loop, but every call takes its length from LENS: the tail branches cannot be learned. */
static uint16_t LENS[4096];
__declspec(noinline) void run_calls_var(int k, int a, int rot, uint64_t calls) {
  uint64_t s = 0;
  switch (k) {
    case 0: { saxpy_t f = ARMS[a].sx;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f((float *)(FA + o), (const float *)(FB + o), 1.0001f, LENS[i & 4095]); } break; }
    case 1: { sum_t f = ARMS[a].su;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f((const uint32_t *)(BA + o), LENS[i & 4095]); } break; }
    case 2: { count_t f = ARMS[a].cn;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        s += f(BA + o, 7, LENS[i & 4095]); } break; }
    default: { blend_t f = ARMS[a].bl;
      for (uint64_t i = 0; i < calls; i++) { size_t o = rot ? (size_t)(i & 15) * SLOT : 0;
        f(BA + o, BB + o, 200, LENS[i & 4095]); } break; }
  }
  sink += s;
}
static void (*volatile RUNV)(int, int, int, uint64_t) = run_calls_var;

static uint32_t rng = 12345;
static uint32_t rnd(void) { rng = rng * 1103515245u + 12345u; return rng >> 8; }
static void fill_bytes(void) { for (size_t i = 0; i < REGION; i++) { BA[i] = (uint8_t)rnd(); BB[i] = (uint8_t)rnd(); } }
static void reset_floats(size_t bytes) {
  for (size_t i = 0; i < bytes / 4; i++) { ((float *)FA)[i] = 1.0f; ((float *)FB)[i] = 0.5f; }
}

/* Core clock: 8 dependent 1-cycle adds per iteration (dec/jnz is independent). */
static double ghz(void) {
  const uint64_t iters = 4000000;
  uint64_t x = 0, n = iters;
  int64_t t0 = qpc();
  __asm__ volatile("1:\n\tadd $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\t"
                   "add $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\tadd $1, %0\n\tdec %1\n\tjnz 1b\n\t"
                   : "+r"(x), "+r"(n));
  int64_t t1 = qpc();
  sink += x;
  return 8.0 * iters / ((double)(t1 - t0) / qf.QuadPart) / 1e9;
}

/* ---------------------------------------------------------------- check */
static int check(void) {
  static const size_t extra[] = {511, 512, 513, 1000, 1023, 1024, 1025, 2048, 4099, 8192, 16384, 65536};
  uint8_t *ref = _aligned_malloc(REGION, 64), *in0 = _aligned_malloc(REGION, 64);
  int bad = 0, tested = 0;
  for (int k = 0; k < 4; k++) {
    for (int t = 0; t < 301 + (int)(sizeof extra / sizeof extra[0]); t++) {
      size_t n = t <= 300 ? (size_t)t : extra[t - 301];
      uint64_t r0 = 0;
      for (int a = 0; a < NARM; a++) {
        rng = 777 + (uint32_t)(n * 31 + k);
        uint8_t *dst = k == 0 ? FA : BA, *src = k == 0 ? FB : BB;
        size_t bytes = n * KES[k] + 64;
        if (k == 0) for (size_t i = 0; i < n + 16; i++) {
          ((float *)FA)[i] = (float)(rnd() & 0xffff) / 65536.0f; ((float *)FB)[i] = (float)(rnd() & 0xffff) / 4096.0f; }
        else for (size_t i = 0; i < bytes; i++) { BA[i] = (uint8_t)rnd(); BB[i] = (uint8_t)rnd(); }
        uint64_t r = 0;
        switch (k) {
          case 0: ARMS[a].sx((float *)FA, (const float *)FB, 1.0001f, n); break;
          case 1: r = ARMS[a].su((const uint32_t *)BA, n); break;
          case 2: r = ARMS[a].cn(BA, 7, n); break;
          default: ARMS[a].bl(BA, BB, 200, n); break;
        }
        (void)src;
        if (a == 0) { memcpy(ref, dst, bytes); r0 = r; }
        else if (r != r0 || memcmp(ref, dst, bytes) != 0) {
          if (bad < 20) printf("{\"type\":\"mismatch\",\"kernel\":\"%s\",\"arm\":\"%s\",\"n\":%zu}\n", KN[k], ARMS[a].name, n);
          bad++;
        }
        tested++;
      }
    }
  }
  printf("{\"type\":\"check\",\"tested\":%d,\"mismatches\":%d}\n", tested, bad);
  _aligned_free(ref); _aligned_free(in0);
  return bad ? 1 : 0;
}

/* ---------------------------------------------------------------- trace (single-step) */
enum { T_IDLE, T_ARMED, T_OUTER, T_KERNEL };
static volatile int tstate = T_IDLE;
static uintptr_t t_outer, t_outer_ret, t_kentry, t_kret;
static uint64_t t_harness, t_kins;
#define HSZ 4096
static uintptr_t hkey[HSZ];
static uint64_t hval[HSZ];
static void hrec(uintptr_t rip) {
  size_t i = (size_t)((rip * 0x9E3779B97F4A7C15ull) >> 52) & (HSZ - 1);
  while (hkey[i] && hkey[i] != rip) i = (i + 1) & (HSZ - 1);
  hkey[i] = rip; hval[i]++;
}
static LONG CALLBACK veh(PEXCEPTION_POINTERS ep) {
  if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_SINGLE_STEP || tstate == T_IDLE)
    return EXCEPTION_CONTINUE_SEARCH;
  CONTEXT *c = ep->ContextRecord;
  uintptr_t rip = (uintptr_t)c->Rip;
  switch (tstate) {
    case T_ARMED:
      if (rip == t_outer) { t_outer_ret = *(uintptr_t *)c->Rsp; tstate = T_OUTER; t_harness++; }
      break;
    case T_OUTER:
      if (rip == t_outer_ret) { tstate = T_IDLE; c->EFlags &= ~0x100u; return EXCEPTION_CONTINUE_EXECUTION; }
      if (rip == t_kentry) { t_kret = *(uintptr_t *)c->Rsp; tstate = T_KERNEL; hrec(rip); t_kins++; }
      else t_harness++;
      break;
    case T_KERNEL:
      if (rip == t_kret) { tstate = T_OUTER; t_harness++; }
      else { hrec(rip); t_kins++; }
      break;
  }
  c->EFlags |= 0x100u;
  return EXCEPTION_CONTINUE_EXECUTION;
}
static void trace_one(int k, int a, size_t n, int rot, uint64_t calls) {
  memset(hkey, 0, sizeof hkey); memset(hval, 0, sizeof hval);
  t_harness = t_kins = 0;
  t_outer = (uintptr_t)run_calls;
  t_kentry = (uintptr_t)kfn(k, a);
  tstate = T_ARMED;
  __writeeflags(__readeflags() | 0x100u);
  RUN(k, a, n, rot, calls);
  __writeeflags(__readeflags() & ~(uint64_t)0x100u);
  tstate = T_IDLE;
}
static void trace(void) {
  uintptr_t base = (uintptr_t)GetModuleHandleW(NULL);
  AddVectoredExceptionHandler(1, veh);
  reset_floats(REGION);
  /* harness cost per call: instructions of run_calls(.., 2) minus run_calls(.., 1), kernel excluded */
  for (int k = 0; k < 4; k++)
    for (int rot = 0; rot < 2; rot++) {
      trace_one(k, 0, 1, rot, 1); uint64_t h1 = t_harness;
      trace_one(k, 0, 1, rot, 2); uint64_t h2 = t_harness;
      printf("{\"type\":\"harness\",\"kernel\":\"%s\",\"rot\":%d,\"per_call\":%llu}\n", KN[k], rot,
             (unsigned long long)(h2 - h1));
    }
  for (int a = 0; a < NARM; a++)
    for (int k = 0; k < 4; k++) {
      printf("{\"type\":\"fn\",\"arm\":\"%s\",\"kernel\":\"%s\",\"rva\":%llu}\n", ARMS[a].name, KN[k],
             (unsigned long long)((uintptr_t)kfn(k, a) - base));
      for (int t = 1; t <= SHORT_MAX + 2; t++) {
        size_t n = t <= SHORT_MAX ? (size_t)t : SIZES[t - SHORT_MAX - 1].bytes / KARR[k] / KES[k];
        trace_one(k, a, n, 0, 1);
        printf("{\"type\":\"trace\",\"arm\":\"%s\",\"kernel\":\"%s\",\"n\":%zu,\"ins\":%llu,\"h\":[",
               ARMS[a].name, KN[k], n, (unsigned long long)t_kins);
        int first = 1;
        for (int i = 0; i < HSZ; i++)
          if (hkey[i]) { printf("%s[%llu,%llu]", first ? "" : ",", (unsigned long long)(hkey[i] - base),
                                (unsigned long long)hval[i]); first = 0; }
        printf("]}\n");
      }
      fflush(stdout);
    }
}

/* ---------------------------------------------------------------- time */
static void time_long(int cpu, int rep, double seconds) {
  for (int k = 0; k < 4; k++)
    for (int s = 0; s < 2; s++)
      for (int j = 0; j < NARM; j++) {
        int a = (j + rep + k + s) % NARM; /* rotated order */
        size_t n = SIZES[s].bytes / KARR[k] / KES[k];
        if (k == 0) reset_floats(SIZES[s].bytes);
        RUN(k, a, n, 0, 2); /* warm */
        double g0 = ghz();
        int64_t limit = (int64_t)(seconds * qf.QuadPart), t0 = qpc(), t1;
        uint64_t calls = 0, block = (uint64_t)((4u << 20) / (n * KES[k]) + 1);
        do { RUN(k, a, n, 0, block); calls += block; t1 = qpc(); } while (t1 - t0 < limit);
        double g1 = ghz();
        double sec = (double)(t1 - t0) / qf.QuadPart;
        printf("{\"type\":\"long\",\"cpu\":%d,\"rep\":%d,\"kernel\":\"%s\",\"size\":\"%s\",\"arm\":\"%s\","
               "\"n\":%zu,\"calls\":%llu,\"q0\":%lld,\"q1\":%lld,\"sec\":%.6f,\"ghz\":%.4f,\"ns_per_call\":%.4f}\n",
               cpu, rep, KN[k], SIZES[s].name, ARMS[a].name, n, (unsigned long long)calls, (long long)t0,
               (long long)t1, sec, (g0 + g1) / 2, sec * 1e9 / (double)calls);
        fflush(stdout);
      }
}
static void time_short(int cpu, int rep) {
  const uint64_t calls = 50000;
  for (int k = 0; k < 4; k++)
    for (int rot = 1; rot >= 0; rot--) {
      if (!rot && (k == 1 || k == 2)) continue; /* no stores: fixed == rotating */
      double g0 = ghz();
      for (size_t n = 1; n <= SHORT_MAX; n++) {
        double ns[NARM];
        if (k == 0) reset_floats(16 * SLOT);
        for (int j = 0; j < NARM; j++) {
          int a = (int)((j + n + (size_t)rep) % NARM);
          RUN(k, a, n, rot, 16); /* warm */
          int64_t t0 = qpc();
          RUN(k, a, n, rot, calls);
          int64_t t1 = qpc();
          ns[a] = (double)(t1 - t0) * 1e9 / qf.QuadPart / calls;
        }
        printf("{\"type\":\"short\",\"cpu\":%d,\"rep\":%d,\"kernel\":\"%s\",\"mode\":\"%s\",\"n\":%zu,\"ns\":{",
               cpu, rep, KN[k], rot ? "rotate" : "fixed", n);
        for (int a = 0; a < NARM; a++) printf("%s\"%s\":%.4f", a ? "," : "", ARMS[a].name, ns[a]);
        printf("}}\n");
      }
      double g1 = ghz();
      printf("{\"type\":\"clock\",\"cpu\":%d,\"rep\":%d,\"kernel\":\"%s\",\"mode\":\"%s\",\"ghz\":%.4f}\n",
             cpu, rep, KN[k], rot ? "rotate" : "fixed", (g0 + g1) / 2);
      fflush(stdout);
    }
}

static void time_random(int cpu, int rep) {
  const uint64_t calls = 4096 * 50;
  for (int k = 0; k < 4; k++)
    for (int rot = 1; rot >= 0; rot--) {
      if (!rot && (k == 1 || k == 2)) continue;
      double ns[NARM], g0 = ghz();
      for (int j = 0; j < NARM; j++) {
        int a = (j + rep + k) % NARM;
        if (k == 0) reset_floats(16 * SLOT);
        RUNV(k, a, rot, 4096); /* warm: one pass over the length sequence */
        int64_t t0 = qpc();
        RUNV(k, a, rot, calls);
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

int main(int argc, char **argv) {
  QueryPerformanceFrequency(&qf);
  FA = _aligned_malloc(REGION + 4096, 4096); FB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  BA = _aligned_malloc(REGION + 4096, 4096); BB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  if (!FA || !FB || !BA || !BB) return 3;
  fill_bytes();
  reset_floats(REGION);
  rng = 4242;
  for (int i = 0; i < 4096; i++) LENS[i] = (uint16_t)(1 + rnd() % 128);
  const char *mode = argc > 1 ? argv[1] : "check";
  if (!strcmp(mode, "check")) return check();
  if (!strcmp(mode, "trace")) { trace(); return 0; }
  if (!strcmp(mode, "time")) {
    int cpu = argc > 2 ? atoi(argv[2]) : 2, reps = argc > 3 ? atoi(argv[3]) : 5;
    double seconds = argc > 4 ? atof(argv[4]) : 0.4;
    if (!SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu)) return 2;
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
    printf("{\"type\":\"start\",\"cpu\":%d,\"qpc_freq\":%lld,\"arms\":%d,\"ghz_idle\":%.3f}\n", cpu,
           (long long)qf.QuadPart, NARM, ghz());
    for (int rep = 0; rep < reps; rep++) { time_long(cpu, rep, seconds); time_short(cpu, rep); }
    printf("{\"type\":\"end\",\"sink\":%llu}\n", (unsigned long long)sink);
    return 0;
  }
  if (!strcmp(mode, "random")) {
    int cpu = argc > 2 ? atoi(argv[2]) : 2, reps = argc > 3 ? atoi(argv[3]) : 9;
    if (!SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu)) return 2;
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
    for (int rep = 0; rep < reps; rep++) time_random(cpu, rep);
    printf("{\"type\":\"end\",\"sink\":%llu}\n", (unsigned long long)sink);
    return 0;
  }
  return 1;
}
