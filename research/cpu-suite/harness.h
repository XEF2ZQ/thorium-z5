/* Common driver harness for the Z5 CPU suite.
 *
 * A driver includes this header, defines
 *     static uint64_t run(const char *inputs, int scale)   the work; returns a checksum of all outputs
 * and ends with H_MAIN("name"). Usage: <bench>.exe <cpu|-1> <scale> <inputs dir>
 * Prints one JSON line: {"bench", "seconds" (run() only), "checksum", "scale", "cpu"}.
 */
#ifndef Z5_HARNESS_H
#define Z5_HARNESS_H
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef __cplusplus
#define H_EXTERN extern "C"
#else
#define H_EXTERN
#endif

/* FNV-1a, 64-bit */
static inline uint64_t h_fnv(uint64_t h, const void *p, size_t n) {
  const unsigned char *c = (const unsigned char *)p;
  for (size_t i = 0; i < n; i++) h = (h ^ c[i]) * 0x100000001b3ULL;
  return h;
}
#define H_FNV0 0xcbf29ce484222325ULL

/* splitmix64: deterministic input generation */
typedef struct { uint64_t s; } h_rng;
static inline uint64_t h_next(h_rng *r) {
  uint64_t z = (r->s += 0x9e3779b97f4a7c15ULL);
  z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
  z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
  return z ^ (z >> 31);
}
static inline double h_unit(h_rng *r) { return (double)(h_next(r) >> 11) * (1.0 / 9007199254740992.0); }

/* Read a whole file; exits on failure. */
static unsigned char *h_read(const char *dir, const char *name, size_t *len) {
  char path[1024];
  snprintf(path, sizeof path, "%s\\%s", dir, name);
  FILE *f = fopen(path, "rb");
  if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(3); }
  fseek(f, 0, SEEK_END);
  long n = ftell(f);
  fseek(f, 0, SEEK_SET);
  unsigned char *b = (unsigned char *)malloc((size_t)n + 1);
  if (fread(b, 1, (size_t)n, f) != (size_t)n) { fprintf(stderr, "short read %s\n", path); exit(3); }
  fclose(f);
  b[n] = 0;
  *len = (size_t)n;
  return b;
}

static void h_fail(const char *what) { fprintf(stderr, "FAILED: %s\n", what); exit(4); }

#define H_MAIN(NAME)                                                                                     \
  int main(int argc, char **argv) {                                                                      \
    int cpu = argc > 1 ? atoi(argv[1]) : -1;                                                             \
    int scale = argc > 2 ? atoi(argv[2]) : 1;                                                            \
    const char *inputs = argc > 3 ? argv[3] : ".";                                                       \
    if (cpu >= 0) SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu);                        \
    LARGE_INTEGER f, t0, t1;                                                                             \
    QueryPerformanceFrequency(&f);                                                                       \
    QueryPerformanceCounter(&t0);                                                                        \
    uint64_t ck = run(inputs, scale);                                                                    \
    QueryPerformanceCounter(&t1);                                                                        \
    printf("{\"bench\":\"%s\",\"seconds\":%.6f,\"checksum\":\"%016llx\",\"scale\":%d,\"cpu\":%d}\n", NAME, \
           (double)(t1.QuadPart - t0.QuadPart) / f.QuadPart, (unsigned long long)ck, scale, cpu);        \
    return 0;                                                                                            \
  }
#endif
