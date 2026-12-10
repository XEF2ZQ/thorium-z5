/* Diagnostic: does a previous arm's run change the speed of the next one (saxpy, random lengths)?
 * Reuses gccbench.c (same arms, buffers, harness). usage: diag <cpu> */
#define main gccbench_main
#include "gccbench.c"
#undef main

static double one(int a, int rot) {
  reset_floats(16 * SLOT);
  RUNV(0, a, rot, 4096);
  int64_t t0 = qpc();
  RUNV(0, a, rot, 4096 * 50);
  int64_t t1 = qpc();
  return (double)(t1 - t0) * 1e9 / qf.QuadPart / (4096 * 50);
}
static int arm(const char *n) { for (int a = 0; a < NARM; a++) if (!strcmp(ARMS[a].name, n)) return a; return 0; }

int main(int argc, char **argv) {
  QueryPerformanceFrequency(&qf);
  FA = _aligned_malloc(REGION + 4096, 4096); FB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  BA = _aligned_malloc(REGION + 4096, 4096); BB = (uint8_t *)_aligned_malloc(REGION + 4096, 4096) + 2112;
  fill_bytes(); reset_floats(REGION);
  rng = 4242; for (int i = 0; i < 4096; i++) LENS[i] = (uint16_t)(1 + rnd() % 128);
  int cpu = argc > 1 ? atoi(argv[1]) : 2;
  SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu);
  SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
  printf("FA=%p FB=%p  FB-FA=%lld (mod 4096: %lld)  mxcsr=%08x\n", (void *)FA, (void *)FB,
         (long long)(FB - FA), (long long)((FB - FA) & 4095), _mm_getcsr());
  const char *seq[] = {"c256", "c256", "c256", "h3_512u", "c256", "c256", "c256", "h3_512", "c256",
                       "g2_256", "c256", "c512", "c256", "c256"};
  for (int rot = 1; rot >= 0; rot--) {
    printf("%s:", rot ? "rotate" : "fixed");
    for (size_t i = 0; i < sizeof seq / sizeof *seq; i++) printf(" %s=%.2f", seq[i], one(arm(seq[i]), rot));
    printf("  mxcsr=%08x\n", _mm_getcsr());
  }
  return 0;
}
