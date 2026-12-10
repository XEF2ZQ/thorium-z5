# Superseded: first run (8 arms, GCC 15.2 only)

Kept for the record. The final study is in the parent folder ([`../README.md`](../README.md)).

- `time.jsonl.gz`, `run.log`: the first `gccbench time` run with the 8 arms `c256`, `c512`, `g2_*`, `g3_*`,
  `g3_*m` (GCC 15.2, MSYS2). Its instruction traces are not kept: the same compilers and options give the same
  code, so they are a subset of the final `trace.jsonl.gz`. Its long-loop and predictable-length results
  agree with the final 14-arm run, except long saxpy in L1, which depends on the memory layout of each process
  (see "Measurement traps" in the parent README).
- `random_table_learnable*.jsonl`: **invalid.** Random lengths came from a 4,096-entry table replayed 50 times.
  Zen 5's branch predictor memorizes the replayed sequence, so whichever arm ran first in a block looked up to 3×
  faster. Replaced by `extra random` (xorshift64 lengths, never repeated within a run).
