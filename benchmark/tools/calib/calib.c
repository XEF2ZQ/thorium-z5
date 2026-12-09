/* Counter calibration program for z5-bench.
 *
 * Runs one of three single-threaded loops with an exactly known instruction / branch count and
 * prints the expected values as JSON. The harness compares them with the ETW PMC counts that it
 * attributes to this process.
 *
 *   calib loop   N   : N x { dec rcx; jnz }                    -> 2N instructions, N branches,
 *                                                               ~0 mispredicts
 *   calib random N   : N x { xorshift64 (9); test; jz; [add]; dec; jnz }
 *                                                             -> 13N + adds instructions, 2N branches,
 *                                                               ~N/2 mispredicts (jz is random)
 *   calib icache N   : N passes over 2048 distinct 128-byte functions via a call table
 *                      (256 KiB of code > 32 KiB L1I): a large, known I-cache footprint.
 *
 * Build: clang -O2 calib.c -o calib.exe   (no CRT features beyond printf)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned long long loop_mode(unsigned long long n) {
  __asm__ volatile(
      "mov %0, %%rcx\n\t"
      ".p2align 6\n\t"
      "1:\n\t"
      "dec %%rcx\n\t"
      "jnz 1b\n\t"
      :
      : "r"(n)
      : "rcx", "cc");
  return 2ULL * n;
}

static unsigned long long random_mode(unsigned long long n, unsigned long long *adds_out) {
  unsigned long long adds = 0;
  __asm__ volatile(
      "mov %1, %%rcx\n\t"
      "mov $0x9E3779B97F4A7C15, %%rax\n\t"
      "xor %%r8, %%r8\n\t"
      ".p2align 6\n\t"
      "1:\n\t"
      "mov %%rax, %%rdx\n\t"
      "shl $13, %%rdx\n\t"
      "xor %%rdx, %%rax\n\t"
      "mov %%rax, %%rdx\n\t"
      "shr $7, %%rdx\n\t"
      "xor %%rdx, %%rax\n\t"
      "mov %%rax, %%rdx\n\t"
      "shl $17, %%rdx\n\t"
      "xor %%rdx, %%rax\n\t"
      "test $1, %%al\n\t"
      "jz 2f\n\t"
      "add $1, %%r8\n\t"
      "2:\n\t"
      "dec %%rcx\n\t"
      "jnz 1b\n\t"
      "mov %%r8, %0\n\t"
      : "=r"(adds)
      : "r"(n)
      : "rax", "rcx", "rdx", "r8", "cc");
  *adds_out = adds;
  return 13ULL * n + adds;
}

/* 2048 functions, each padded to 128 bytes with nops so the code footprint is 256 KiB. */
#define PAD __asm__ volatile(".rept 100\n\tnop\n\t.endr")
#define F(i) __attribute__((noinline, aligned(128))) static unsigned f##i(unsigned x) { PAD; return x * 2654435761u + i; }
#define F8(i) F(i##0) F(i##1) F(i##2) F(i##3) F(i##4) F(i##5) F(i##6) F(i##7)
#define F64(i) F8(i##0) F8(i##1) F8(i##2) F8(i##3) F8(i##4) F8(i##5) F8(i##6) F8(i##7)
F64(1) F64(2) F64(3) F64(4) F64(5) F64(6) F64(7) F64(10)
F64(11) F64(12) F64(13) F64(14) F64(15) F64(16) F64(17) F64(20)
F64(21) F64(22) F64(23) F64(24) F64(25) F64(26) F64(27) F64(30)
F64(31) F64(32) F64(33) F64(34) F64(35) F64(36) F64(37) F64(40)
#define R(i) f##i,
#define R8(i) R(i##0) R(i##1) R(i##2) R(i##3) R(i##4) R(i##5) R(i##6) R(i##7)
#define R64(i) R8(i##0) R8(i##1) R8(i##2) R8(i##3) R8(i##4) R8(i##5) R8(i##6) R8(i##7)
typedef unsigned (*fn)(unsigned);
static fn table[] = {R64(1) R64(2) R64(3) R64(4) R64(5) R64(6) R64(7) R64(10)
                     R64(11) R64(12) R64(13) R64(14) R64(15) R64(16) R64(17) R64(20)
                     R64(21) R64(22) R64(23) R64(24) R64(25) R64(26) R64(27) R64(30)
                     R64(31) R64(32) R64(33) R64(34) R64(35) R64(36) R64(37) R64(40)};

static unsigned icache_mode(unsigned long long n) {
  unsigned x = 1;
  size_t count = sizeof(table) / sizeof(table[0]);
  for (unsigned long long p = 0; p < n; p++)
    for (size_t i = 0; i < count; i++) x = table[i](x);
  return x;
}

int main(int argc, char **argv) {
  if (argc < 3) {
    fprintf(stderr, "usage: calib loop|random|icache N\n");
    return 2;
  }
  unsigned long long n = strtoull(argv[2], NULL, 10);
  if (!strcmp(argv[1], "loop")) {
    unsigned long long ins = loop_mode(n);
    printf("{\"mode\":\"loop\",\"n\":%llu,\"loop_instructions\":%llu,\"loop_branches\":%llu}\n", n, ins, n);
  } else if (!strcmp(argv[1], "random")) {
    unsigned long long adds = 0;
    unsigned long long ins = random_mode(n, &adds);
    printf("{\"mode\":\"random\",\"n\":%llu,\"adds\":%llu,\"loop_instructions\":%llu,\"loop_branches\":%llu}\n",
           n, adds, ins, 2ULL * n);
  } else if (!strcmp(argv[1], "icache")) {
    unsigned r = icache_mode(n);
    printf("{\"mode\":\"icache\",\"n\":%llu,\"functions\":%zu,\"result\":%u}\n", n,
           sizeof(table) / sizeof(table[0]), r);
  } else {
    return 2;
  }
  return 0;
}
