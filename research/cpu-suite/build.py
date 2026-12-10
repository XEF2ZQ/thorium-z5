"""Build the Z5 CPU suite twice: identical except for -mprefer-vector-width (256 vs 512).

Sources come from Chromium's own third_party/ tree at the commit this browser was built from; nothing is
downloaded. Like SPEC CPU builds, every program is built portable: hand-written SIMD and assembly are switched
off (by the library's own option), so loop vectorization is the compiler's decision and the only thing the two
builds differ in.

  python build.py [bench ...]        build all (or the named) benchmarks at both widths
Outputs: <OUT>/w256/<bench>.exe, <OUT>/w512/<bench>.exe, build.json (flags, sources, hashes).
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(os.environ.get("CHROMIUM_SRC", r"C:\src\chromium\src"))
TP = SRC / "third_party"
BIN = SRC / "third_party" / "llvm-build" / "Release+Asserts" / "bin"
CLANG = BIN / "clang-cl.exe"
OUT = Path(os.environ.get("Z5_SUITE_OUT", r"C:\z5-artifacts\cpu-suite"))
WIDTHS = (256, 512)
COMMON = ["/nologo", "/O2", "/GS-", "/MT", "/DNDEBUG", "-march=znver5", "-w", "/Zc:inline",
          "-D_CRT_SECURE_NO_WARNINGS", "-DWIN32_LEAN_AND_MEAN", "-DNOMINMAX", "/utf-8"]
CXX = ["/std:c++20", "/EHsc"]


def tp(*parts):
    return str(TP.joinpath(*parts))


def g(*patterns, exclude=()):
    out = []
    for p in patterns:
        out += sorted(glob.glob(tp(p)))
    return [f for f in out if not any(Path(f).name == e or e in f.replace("\\", "/") for e in exclude)]

def gni(path, var, ext=(".c", ".cc", ".cpp")):
    """A list from a Chromium .gni file, as absolute paths ('//x' = SRC/x); only sources with these extensions
    (or every entry when ext is None)."""
    import re
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(rf"^{var}\s*=\s*\[(.*?)\]", text, re.S | re.M)
    items = re.findall(r'"([^"]+)"', m.group(1))
    items = [str(SRC / i[2:]) if i.startswith("//") else str(Path(path).parent / i) for i in items]
    return [i for i in items if ext is None or i.endswith(ext)]


def h264():
    f = tp("openh264", "openh264_sources.gni")
    srcs = gni(f, "openh264_common_sources") + gni(f, "openh264_processing_sources") + gni(f, "openh264_encoder_sources")
    inc = sorted(set(gni(f, "openh264_encoder_include_dirs", None) + gni(f, "openh264_processing_include_dirs", None)))
    return srcs, [i for i in inc if "arm" not in i.replace("\\", "/").split("/")[-1]]


def dav1d():
    """dav1d without assembly: Chromium's Windows x64 config.h with HAVE_ASM 0 (generated, not copied)."""
    gen = OUT / "gen" / "dav1d"
    gen.mkdir(parents=True, exist_ok=True)
    cfg = (TP / "dav1d" / "config" / "win" / "x64" / "config.h").read_text(encoding="utf-8")
    cfg = cfg.replace("#define HAVE_ASM 1", "#define HAVE_ASM 0")
    if not (gen / "config.h").exists() or (gen / "config.h").read_text(encoding="utf-8") != cfg:
        (gen / "config.h").write_text(cfg, encoding="utf-8")
    f = tp("dav1d", "dav1d_generated.gni")
    rel = lambda xs: [tp("dav1d", x) if not Path(x).is_absolute() else x for x in xs]
    tmpl = rel([x for x in gni(f, "template_sources") if x.endswith(".c")])
    srcs = rel(gni(f, "c_sources")) + [tp("dav1d", "libdav1d", "src", "win32", "thread.c")]
    srcs += [(t, ["BITDEPTH=8"]) for t in tmpl] + [(t, ["BITDEPTH=16"]) for t in tmpl]
    inc = [tp("dav1d", "libdav1d"), tp("dav1d", "libdav1d", "include"), tp("dav1d", "libdav1d", "include", "dav1d"),
           tp("dav1d", "version"), str(gen)]
    return srcs, inc


def gn_sources(build_gn, target_marker):
    """Uncommented "*.c" entries of the first `sources = [...]` after target_marker in a BUILD.gn."""
    import re
    text = Path(build_gn).read_text(encoding="utf-8")
    body = text[text.index(target_marker):]
    m = re.search(r"sources\s*=\s*\[(.*?)\]", body, re.S)
    lines = [l.strip() for l in m.group(1).splitlines()]
    return [str(Path(build_gn).parent / l.strip('",')) for l in lines if l.startswith('"') and l.rstrip(",").endswith('.c"')]


def xml():
    """libxml2 + libxslt as Chromium builds them on Windows, with ICU switched off in xmlversion.h (generated)."""
    gen = OUT / "gen" / "libxml" / "libxml"
    gen.mkdir(parents=True, exist_ok=True)
    v = (TP / "libxml" / "win32" / "include" / "libxml" / "xmlversion.h").read_text(encoding="utf-8")
    v = v.replace("#if 1\n#define LIBXML_ICU_ENABLED", "#if 0\n#define LIBXML_ICU_ENABLED")
    if not (gen / "xmlversion.h").exists() or (gen / "xmlversion.h").read_text(encoding="utf-8") != v:
        (gen / "xmlversion.h").write_text(v, encoding="utf-8")
    srcs = gn_sources(tp("libxml", "BUILD.gn"), 'static_library("libxml")')
    srcs += gn_sources(tp("libxslt", "BUILD.gn"), 'static_library("libxslt")')
    inc = [str(gen.parent), tp("libxml", "src", "include"), tp("libxml", "win32"), tp("libxml", "src"),
           tp("libxslt", "src"), tp("libxslt", "src", "libxslt"), tp("libxslt", "win32")]
    return srcs, inc


def opus():
    """Opus as Chromium builds it (float), without the x86 RTCD/SSE/AVX2 intrinsics: the generic C sources
    plus the SILK floating-point sources."""
    import re
    gn = tp("opus", "BUILD.gn")
    text = Path(gn).read_text(encoding="utf-8")
    body = text[text.index('static_library("opus")'):]
    blocks = re.findall(r"sources\s*\+?=\s*\[(.*?)\]", body, re.S)[:2]   # generic list, then SILK float list
    srcs = []
    for b in blocks:
        srcs += [str(Path(gn).parent / l.strip().strip('",')) for l in b.splitlines()
                 if l.strip().startswith('"') and l.strip().rstrip(",").endswith('.c"')]
    inc = [tp("opus", "src", d) for d in ("include", "", "celt", "silk", "silk/fixed", "silk/float")]
    return srcs, inc


J16 = ["jcapistd", "jccolor", "jcdiffct", "jclossls", "jcmainct", "jcprepct", "jcsample", "jdapistd", "jdcolor",
       "jddiffct", "jdlossls", "jdmainct", "jdpostct", "jdsample", "jutils"]
J12 = J16 + ["jccoefct", "jcdctmgr", "jdcoefct", "jddctmgr", "jdmerge", "jfdctfst", "jfdctint", "jidctflt", "jidctfst",
             "jidctint", "jidctred", "jquant1", "jquant2"]
J8 = J12 + ["jcapimin", "jchuff", "jcicc", "jcinit", "jclhuff", "jcmarker", "jcmaster", "jcomapi", "jcparam", "jcphuff",
            "jctrans", "jdapimin", "jdatadst", "jdatasrc", "jdhuff", "jdicc", "jdinput", "jdlhuff", "jdmarker",
            "jdmaster", "jdphuff", "jdtrans", "jerror", "jfdctflt", "jmemmgr", "jmemnobs", "jpeg_nbits"]


def jpeg_sources():
    j = lambda n: tp("libjpeg_turbo", "src", n + ".c")
    return ([(j(n), ["BITS_IN_JSAMPLE=16"]) for n in J16] + [(j(n), ["BITS_IN_JSAMPLE=12"]) for n in J12] +
            [j(n) for n in J8])


# group: SPEC-style suite (int / fp); like: closest SPEC CPU 2017 benchmark or domain.
BENCH = {
    "sqlite": dict(group="int", like="database engine (no SPEC counterpart)",
                   srcs=[tp("sqlite", "src", "amalgamation", "sqlite3.c")],
                   inc=[tp("sqlite", "src", "amalgamation")],
                   # Chromium's own configuration (sqlite_*_configuration_flags.gni), which the amalgamation was
                   # generated for, without SQLITE_ENABLE_ICU.
                   defs=["SQLITE_DISABLE_FTS4_DEFERRED", "SQLITE_SECURE_DELETE", "SQLITE_THREADSAFE=1",
                         "SQLITE_MAX_WORKER_THREADS=0", "SQLITE_MAX_MMAP_SIZE=268435456", "SQLITE_DEFAULT_LOCKING_MODE=1",
                         "SQLITE_DEFAULT_MEMSTATUS=1", "SQLITE_DEFAULT_PAGE_SIZE=4096", "SQLITE_DEFAULT_PCACHE_INITSZ=0",
                         "SQLITE_LIKE_DOESNT_MATCH_BLOBS", "SQLITE_OMIT_DEPRECATED", "SQLITE_OMIT_PROGRESS_CALLBACK",
                         "SQLITE_OMIT_SHARED_CACHE", "SQLITE_USE_ALLOCA", "SQLITE_OMIT_DECLTYPE", "SQLITE_OMIT_JSON",
                         "SQLITE_OMIT_LOAD_EXTENSION", "SQLITE_HAVE_ISNAN", "SQLITE_ENABLE_DBPAGE_VTAB", "SQLITE_DQS=0",
                         "SQLITE_OMIT_ANALYZE", "SQLITE_OMIT_AUTOINIT", "SQLITE_OMIT_AUTOMATIC_INDEX",
                         "SQLITE_OMIT_COMPILEOPTION_DIAGS", "SQLITE_OMIT_EXPLAIN", "SQLITE_OMIT_GET_TABLE",
                         "SQLITE_OMIT_INTROSPECTION_PRAGMAS", "SQLITE_OMIT_LOOKASIDE", "SQLITE_OMIT_TCL_VARIABLE",
                         "SQLITE_OMIT_REINDEX", "SQLITE_OMIT_UPSERT", "SQLITE_OMIT_WINDOWFUNC"]),
    "lzma": dict(group="int", like="557.xz (LZMA)",
                 srcs=[tp("lzma_sdk", "src", "C", f) for f in
                       ("LzmaEnc.c", "LzmaDec.c", "LzFind.c", "LzFindOpt.c", "Alloc.c", "CpuArch.c")],
                 inc=[tp("lzma_sdk", "src", "C")],
                 defs=["Z7_ST", "Z7_LZMA_PROB32", "_LZMA_PROB32", "Z7_NO_METHODS_FILTERS"]),
    "zstd": dict(group="int", like="compression (557.xz domain)",
                 srcs=g("zstd/src/lib/common/*.c", "zstd/src/lib/compress/*.c", "zstd/src/lib/decompress/*.c"),
                 inc=[tp("zstd", "src", "lib"), tp("zstd", "src", "lib", "common")],
                 defs=["ZSTD_DISABLE_ASM", "ZSTD_MULTITHREAD=0", "ZSTD_NO_INTRINSICS"]),
    "brotli": dict(group="int", like="compression (557.xz domain)",
                   srcs=g("brotli/common/*.c", "brotli/dec/*.c", "brotli/enc/*.c"),
                   inc=[tp("brotli", "include")], defs=["BROTLI_BUILD_PORTABLE"]),
    "zlib": dict(group="int", like="compression (557.xz domain)",
                 srcs=[tp("zlib", f) for f in ("adler32.c", "compress.c", "crc32.c", "deflate.c", "inffast.c",
                                               "inflate.c", "inftrees.c", "trees.c", "uncompr.c", "zutil.c",
                                               "cpu_features.c")],
                 inc=[tp("zlib")], defs=["ZLIB_IMPLEMENTATION", "X86_WINDOWS"]),
    "harfbuzz": dict(group="int", like="text shaping (no SPEC counterpart)",
                     srcs=[tp("harfbuzz", "src", "src", "harfbuzz.cc")], inc=[tp("harfbuzz", "src", "src")],
                     defs=["HAVE_OT"], driver="harfbuzz.cc"),
    "xslt": dict(group="int", like="523.xalancbmk (XSLT transformation)", srcs=xml()[0], inc=xml()[1],
                 defs=["LIBXML_STATIC=", "LIBXSLT_STATIC"], libs=["ws2_32.lib"]),
    "av1dec": dict(group="int", like="video decode (525.x264 domain)", srcs=dav1d()[0], inc=dav1d()[1],
                   defs=["CONFIG_LOG=0", "DAV1D_API="]),
    "h264enc": dict(group="int", like="525.x264 (H.264 video encode)",
                    srcs=h264()[0], inc=h264()[1], defs=[], driver="h264enc.cc"),
    "jpeg": dict(group="int", like="image codec (525.x264 / 538.imagick domain)",
                 srcs=jpeg_sources(), inc=[tp("libjpeg_turbo", "src")],
                 defs=["NO_GETENV", "NO_PUTENV", "USE_CLZ_INTRINSIC"]),
    "libyuv": dict(group="int", like="image processing (538.imagick domain)",
                   srcs=g("libyuv/source/*.cc", exclude=("_neon", "_neon64", "_sve", "_sme", "_rvv", "_lsx", "_lasx",
                                                         "_wasm", "_msa", "_mmi")),
                   inc=[tp("libyuv", "include")], defs=["LIBYUV_DISABLE_X86", "LIBYUV_DISABLE_NEON"],
                   driver="libyuv.cc"),
    "eigen_cg": dict(group="fp", like="510.parest (finite-element sparse solve)",
                     srcs=[], inc=[tp("eigen3", "src")], defs=["EIGEN_DONT_VECTORIZE", "EIGEN_MPL2_ONLY"],
                     driver="eigen_cg.cc"),
    "eigen_dense": dict(group="fp", like="dense linear algebra (508.namd / 544.nab domain)",
                        srcs=[], inc=[tp("eigen3", "src")], defs=["EIGEN_DONT_VECTORIZE", "EIGEN_MPL2_ONLY"],
                        driver="eigen_dense.cc"),
    "opus": dict(group="fp", like="audio codec (no SPEC counterpart)", srcs=opus()[0], inc=opus()[1],
                 defs=["OPUS_BUILD", "OPUS_EXPORT=", "ENABLE_HARDENING", "USE_ALLOCA", "inline=__inline",
                       "CHROMIUM_NO_LOGGING"]),
    "skcms": dict(group="fp", like="colour management (538.imagick domain)",
                  srcs=[tp("skia", "modules", "skcms", f) for f in
                        ("skcms.cc", "src/skcms_TransformBaseline.cc", "src/skcms_TransformHsw.cc",
                         "src/skcms_TransformSkx.cc")],
                  inc=[tp("skia", "modules", "skcms")], defs=["SKCMS_PORTABLE"], driver="skcms.cc"),
    "fft2d": dict(group="fp", like="spectral methods (fotonik3d / roms domain)",
                  srcs=[tp("fft2d", "src", "fftsg.c"), tp("fft2d", "src", "fftsg2d.c")], inc=[], defs=[]),
    "pffft": dict(group="fp", like="audio DSP (no SPEC counterpart)",
                  srcs=[tp("pffft", "src", "pffft.c")], inc=[tp("pffft", "src")],
                  defs=["PFFFT_SIMD_DISABLE", "_USE_MATH_DEFINES"]),
}


def is_cxx(f):
    return f.endswith((".cc", ".cpp", ".cxx"))


def compile_one(src, obj, flags):
    src, extra = (src, []) if isinstance(src, str) else (src[0], [f"-D{d}" for d in src[1]])
    obj.parent.mkdir(parents=True, exist_ok=True)
    if obj.exists() and obj.stat().st_mtime > max(Path(src).stat().st_mtime, (HERE / "build.py").stat().st_mtime,
                                                  (HERE / "harness.h").stat().st_mtime):
        return None
    cmd = [str(CLANG), "/c", *flags, *extra, *(CXX if is_cxx(src) else []), src, f"/Fo{obj}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return None if r.returncode == 0 else f"{src}\n{r.stdout[-3000:]}{r.stderr[-3000:]}"


def build(name, width, pool):
    b = BENCH[name]
    flags = COMMON + [f"-mprefer-vector-width={width}"] + [f"/I{i}" for i in b["inc"] + [str(HERE)]] + \
        [f"-D{d}" for d in b["defs"]] + b.get("cflags", [])
    od = OUT / f"w{width}" / "obj" / name
    drv = str(HERE / "drivers" / b.get("driver", f"{name}.c"))
    if not Path(drv).exists():
        drv = drv[:-2] + ".cc"
    srcs = b["srcs"] + [drv]
    objs = [od / (f"{i:03d}_" + Path(s if isinstance(s, str) else s[0]).stem + ".obj") for i, s in enumerate(srcs)]
    errs = [e for e in pool.map(lambda so: compile_one(so[0], so[1], flags), zip(srcs, objs)) if e]
    if errs:
        return f"{name}/w{width}: {len(errs)} compile errors\n" + "\n".join(errs[:3])
    exe = OUT / f"w{width}" / f"{name}.exe"
    r = subprocess.run([str(CLANG), "/nologo", "-fuse-ld=lld", *[str(o) for o in objs], f"/Fe{exe}",
                        "/link", "/STACK:16777216"] + b.get("libs", []), capture_output=True, text=True)
    if r.returncode:
        return f"{name}/w{width}: link failed\n{r.stdout[-3000:]}{r.stderr[-2000:]}"
    return None


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(names):
    names = names or list(BENCH)
    failed = []
    with ThreadPoolExecutor(os.cpu_count() or 8) as pool:
        for n in names:
            for w in WIDTHS:
                e = build(n, w, pool)
                print(f"{n:10s} w{w}: {'ok' if not e else 'FAILED'}", flush=True)
                if e:
                    failed.append(e)
    manifest = {"compiler": subprocess.run([str(CLANG), "--version"], capture_output=True, text=True).stdout.splitlines()[0],
                "common_flags": COMMON, "width_flag": "-mprefer-vector-width={256|512}",
                "benchmarks": {n: {"group": b["group"], "like": b["like"], "defines": b["defs"],
                                   "sources": [os.path.relpath(s if isinstance(s, str) else s[0], SRC).replace("\\", "/")
                                               + ("" if isinstance(s, str) else " " + " ".join("-D" + d for d in s[1]))
                                               for s in b["srcs"]],
                                   "exe_sha256": {f"w{w}": sha(OUT / f"w{w}" / f"{n}.exe")
                                                  for w in WIDTHS if (OUT / f"w{w}" / f"{n}.exe").exists()}}
                               for n, b in BENCH.items()}}
    (OUT / "build.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    for e in failed:
        print(e)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
