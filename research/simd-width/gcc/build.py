"""Build the 14 arms of ../kernels.c and link them into gccbench.exe, extra.exe and diag.exe.

Arms (suffix: compiler and options; all -march=znver5):
  c256     Chromium's clang 24, /O2 -mprefer-vector-width=256      (Thorium Z5 as shipped)
  c512     Chromium's clang 24, /O2 -mprefer-vector-width=512
  g2_256   GCC -O2 -mprefer-vector-width=256                        (Chromium's optimization level)
  g2_512   GCC -O2 -mprefer-vector-width=512
  g3_256   GCC -O3 -mprefer-vector-width=256
  g3_256m  GCC -O3 -mprefer-vector-width=256 --param vect-partial-vector-usage=1  (masked ymm epilogue)
  g3_512   GCC -O3 -mprefer-vector-width=512
  g3_512m  GCC -O3 -mprefer-vector-width=512 --param vect-partial-vector-usage=1  (masked zmm epilogue)
  (g* = GCC 15.2, MSYS2. h* = GCC 16.2.0, winlibs r3: masked epilogues are its znver5 default at -O3)
  h2_256   GCC 16 -O2 -mprefer-vector-width=256
  h2_512   GCC 16 -O2 -mprefer-vector-width=512
  h3_256   GCC 16 -O3 -mprefer-vector-width=256                    (default tuning: masked ymm epilogue)
  h3_256u  GCC 16 -O3 -mprefer-vector-width=256 -mtune-ctrl=^avx512_masked_epilogues
  h3_512   GCC 16 -O3 -mprefer-vector-width=512                    (default tuning: masked zmm epilogue;
                                                                    identical to -O3 with no width flag)
  h3_512u  GCC 16 -O3 -mprefer-vector-width=512 -mtune-ctrl=^avx512_masked_epilogues

usage: python build.py [path-to-clang-cl] [path-to-gcc15] [path-to-gcc16]
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "kernels.c"
CLANG = Path(sys.argv[1] if len(sys.argv) > 1 else
             r"C:\src\chromium\src\third_party\llvm-build\Release+Asserts\bin\clang-cl.exe")
GCC = Path(sys.argv[2] if len(sys.argv) > 2 else r"C:\msys64\mingw64\bin\gcc.exe")
GCC16 = Path(sys.argv[3] if len(sys.argv) > 3 else r"C:\z5-artifacts\toolchains\gcc-16.2.0\mingw64\bin\gcc.exe")
OUT = HERE / "build"

CLANG_ARMS = {"c256": ["-mprefer-vector-width=256"], "c512": ["-mprefer-vector-width=512"]}
MASK = ["--param", "vect-partial-vector-usage=1"]
GCC_ARMS = {
    "g2_256": ["-O2", "-mprefer-vector-width=256"],
    "g2_512": ["-O2", "-mprefer-vector-width=512"],
    "g3_256": ["-O3", "-mprefer-vector-width=256"],
    "g3_256m": ["-O3", "-mprefer-vector-width=256", *MASK],
    "g3_512": ["-O3", "-mprefer-vector-width=512"],
    "g3_512m": ["-O3", "-mprefer-vector-width=512", *MASK],
}
NOMASK = ["-mtune-ctrl=^avx512_masked_epilogues"]
GCC16_ARMS = {
    "h2_256": ["-O2", "-mprefer-vector-width=256"],
    "h2_512": ["-O2", "-mprefer-vector-width=512"],
    "h3_256": ["-O3", "-mprefer-vector-width=256"],
    "h3_256u": ["-O3", "-mprefer-vector-width=256", *NOMASK],
    "h3_512": ["-O3", "-mprefer-vector-width=512"],
    "h3_512u": ["-O3", "-mprefer-vector-width=512", *NOMASK],
}


def run(cmd, env=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, cwd=OUT)
    if p.returncode:
        sys.exit(f"failed: {' '.join(map(str, cmd))}\n{p.stdout}\n{p.stderr}")
    return p.stdout + p.stderr


def main():
    OUT.mkdir(exist_ok=True)
    genv = dict(os.environ, PATH=str(GCC.parent) + os.pathsep + os.environ["PATH"])
    henv = dict(os.environ, PATH=str(GCC16.parent) + os.pathsep + os.environ["PATH"])
    objs = []
    for arm, opts in CLANG_ARMS.items():
        run([CLANG, "/nologo", "/O2", "/c", "-march=znver5", *opts, f"-DSUFFIX=_{arm}",
             "/FAs", f"/Fa{arm}.asm", f"/Fo{arm}.obj", SRC])
        objs.append(f"{arm}.obj")
    for cc, env, arms in ((GCC, genv, GCC_ARMS), (GCC16, henv, GCC16_ARMS)):
        for arm, opts in arms.items():
            base = ["-march=znver5", *opts, f"-DSUFFIX=_{arm}"]
            run([cc, "-c", *base, "-o", f"{arm}.o", SRC], env)
            run([cc, "-S", *base, "-masm=intel", "-fno-asynchronous-unwind-tables", "-o", f"{arm}.s", SRC], env)
            objs.append(f"{arm}.o")
    for drv in ("gccbench", "extra", "diag"):  # extra.c and diag.c #include gccbench.c
        run([CLANG, "/nologo", "/O2", "/c", "-march=znver5", f"/Fo{drv}.obj", HERE / f"{drv}.c"])
        run([CLANG, "/nologo", "-fuse-ld=lld", f"{drv}.obj", *objs, f"/Fe{drv}.exe"])
    ver = {"clang": run([CLANG, "--version"]).splitlines()[0],
           "gcc": run([GCC, "--version"], genv).splitlines()[0],
           "gcc16": run([GCC16, "--version"], henv).splitlines()[0]}
    (OUT / "compilers.txt").write_text("\n".join(f"{k}: {v}" for k, v in ver.items()) + "\n", encoding="utf-8")
    print(OUT / "gccbench.exe", ver)


if __name__ == "__main__":
    main()
