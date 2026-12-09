"""Audit sampled compile commands of a Zen 5 build directory (v2).

Usage: python -B audit-z5-objects.py [z5_instr|z5_final]

Gating rules (any violation => exit code 1):
  * exactly one -march=znver5 and -mprefer-vector-width=256, no /arch: flags
  * none of: -funroll-loops, -ffast-math, -Ofast, -inline-threshold, -unroll-threshold
  * -O3 policy = "unchanged from upstream Chromium": a command may carry -O3
    if and only if the owning GN target has //build/config/compiler:optimize_speed
    in its resolved configs (Chromium, V8, zlib and Opus opt in deliberately).
    -O3 anywhere else is a leaked deviation; a missing -O3 on an optimize_speed
    target means the config was modified.
Informational only (never gating): PGO / LTO flags found on the command line.

v1 treated every -O3 as a failure, which contradicted the "leave Chromium's own
optimization configs unchanged" rule.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

SOURCE = Path(r"C:\src\chromium\src")
OUT_ROOT = Path(r"C:\z5-artifacts")
NINJA = SOURCE / "third_party" / "ninja" / "ninja.exe"
GN = SOURCE / "buildtools" / "win" / "gn.exe"
SPEED_CONFIG = "//build/config/compiler:optimize_speed"

SCOPES = (
    "obj/base/", "obj/base/allocator/", "obj/chrome/browser/", "obj/components/",
    "obj/content/", "obj/gpu/", "obj/media/", "obj/net/", "obj/ui/", "obj/services/",
    "obj/third_party/blink/renderer/core/", "obj/v8/v8_compiler/",
    "obj/third_party/zlib/zlib/", "obj/third_party/opus/opus/",
)
PER_SCOPE = 3

_O3 = re.compile(r"(?<!\S)(?:/clang:)?-O3(?!\S)")
_FORBIDDEN = re.compile(
    r"(?<!\S)(?:/clang:)?(?:-funroll-loops|-ffast-math|-Ofast)(?!\S)"
    r"|-(?:inline|unroll)-threshold"
)
_MARCH = re.compile(r"(?<![\w-])-march=([\w+-]+)")
_WIDTH = re.compile(r"(?<![\w-])-mprefer-vector-width=(\d+)")
_ARCH = re.compile(r"/arch:[A-Za-z0-9_]+", re.IGNORECASE)
_FO = re.compile(r'/Fo(?:"([^"]+)"|(\S+))')
_PGO_GEN = re.compile(r"-fprofile-(?:instr-)?generate\b")
_PGO_USE = re.compile(r"-fprofile-(?:instr-)?use=")
_LTO = re.compile(r"(?<!\S)-flto(?:=\w+)?(?!\S)")


def owning_label(obj):
    """obj/<target dir>/<target name>/<stem>.obj  ->  //<target dir>:<target name>.

    The Windows toolchain writes {{target_out_dir}}/{{label_name}}/{{source_name_part}}.obj,
    so the parent folder is the target name and everything before it is the dir.
    """
    parts = obj.split("/")
    if len(parts) < 4 or parts[0] != "obj":
        return None
    return "//" + "/".join(parts[1:-2]) + ":" + parts[-2]


def analyze(obj, command, expected_o3):
    """Return the audit record for one compile command. expected_o3: True/False/None."""
    marches = _MARCH.findall(command)
    widths = _WIDTH.findall(command)
    arch = _ARCH.findall(command)
    forbidden = [m.group(0) for m in _FORBIDDEN.finditer(command)]
    has_o3 = bool(_O3.search(command))
    problems = []
    if marches != ["znver5"]:
        problems.append(f"march={marches}")
    if widths != ["256"]:
        problems.append(f"prefer-vector-width={widths}")
    if arch:
        problems.append(f"arch flags={arch}")
    if forbidden:
        problems.append(f"forbidden={forbidden}")
    if expected_o3 is None:
        if has_o3:
            problems.append("-O3 present but owning target could not be resolved")
    elif has_o3 and not expected_o3:
        problems.append("-O3 on a target WITHOUT optimize_speed (leaked deviation)")
    elif expected_o3 and not has_o3:
        problems.append("optimize_speed target is missing -O3 (config was modified)")
    return {
        "object": obj,
        "owning_label": owning_label(obj),
        "expected_o3_from_optimize_speed": expected_o3,
        "has_o3": has_o3,
        "march": marches,
        "prefer_vector_width": widths,
        "arch_flags": arch,
        "forbidden_flags": forbidden,
        "info": {
            "pgo_generate": bool(_PGO_GEN.search(command)),
            "pgo_use": bool(_PGO_USE.search(command)),
            "lto": bool(_LTO.search(command)),
        },
        "problems": problems,
        "pass": not problems,
    }


def run(args):
    return subprocess.check_output(
        [str(a) for a in args], encoding="utf-8", errors="replace", cwd=str(SOURCE)
    )


def resolve_speed_config(out_dir, label, cache):
    """True/False if gn can tell whether the target has optimize_speed, else None.

    optimize_speed can arrive nested inside another config (zlib's
    zlib_internal_config does `configs = [ optimize_speed ]`), and the flat
    `gn desc ... configs` list does not expand nesting. So each listed config is
    also described and searched for the speed config.
    """
    if label in cache:
        return cache[label]
    result = None
    try:
        data = json.loads(run([GN, "desc", out_dir, label, "configs", "--format=json"]))
        configs = next(iter(data.values())).get("configs", [])
        configs = [c.split("(")[0] for c in configs]
        result = SPEED_CONFIG in configs
        if not result:
            for cfg in configs:
                if cfg.startswith("//build/"):
                    continue  # global build configs; each gn desc costs ~10 s
                if cfg not in _CONFIG_CACHE:
                    found = False
                    for query in ([GN, "desc", out_dir, cfg, "configs", "--format=json"],
                                  [GN, "desc", out_dir, cfg]):
                        try:
                            found = "optimize_speed" in run(query)
                            break
                        except Exception:
                            continue
                    _CONFIG_CACHE[cfg] = found
                if _CONFIG_CACHE[cfg]:
                    result = True
                    break
    except Exception as exc:  # unresolved => treated conservatively by analyze()
        print(f"gn desc failed for {label}: {exc}", file=sys.stderr)
    cache[label] = result
    return result


_CONFIG_CACHE = {}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "z5_instr"
    out = SOURCE / "out" / name
    out_arg = str(out)
    base = [NINJA, "-C", out, "-t"]
    picks = {scope: [] for scope in SCOPES}
    all_targets = run([*base, "targets", "all"])
    for line in all_targets.splitlines():
        match = re.match(r"^(obj/\S+\.obj): (?:cc|cxx)$", line)
        if not match:
            continue
        # most specific scope wins so base/allocator/ is not swallowed by base/
        for scope in sorted(SCOPES, key=len, reverse=True):
            if match[1].startswith(scope):
                if len(picks[scope]) < PER_SCOPE:
                    picks[scope].append(match[1])
                break
    targets = [obj for objs in picks.values() for obj in objs]
    if len(targets) < 20:
        raise RuntimeError(f"Only {len(targets)} qualifying objects were found")

    commands = run([*base, "commands", "-s", *targets])
    cache = {}
    records = []
    for command in commands.splitlines():
        if "clang-cl.exe" not in command:
            continue
        match = _FO.search(command)
        if not match:
            raise RuntimeError("Compile command has no /Fo output")
        obj = (match[1] or match[2]).replace("\\", "/")
        label = owning_label(obj)
        expected = resolve_speed_config(out_arg, label, cache) if label else None
        records.append(analyze(obj, command, expected))
    if len(records) != len(targets):
        raise RuntimeError(f"Expected {len(targets)} compile commands, got {len(records)}")

    summary = Counter("pass" if r["pass"] else "failed" for r in records)
    o3_ok = sum(1 for r in records if r["has_o3"] and r["pass"])
    report = {
        "out_dir": name,
        "policy": "O3 iff target has optimize_speed (upstream Chromium); znver5 x1; width 256; no /arch",
        "summary": dict(summary),
        "o3_on_optimize_speed_targets": o3_ok,
        "commands": records,
    }
    (OUT_ROOT / f"{name}-commands-audit.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[{name}] checked {len(records)} object commands: {dict(summary)}; "
          f"{o3_ok} carry -O3 from optimize_speed (expected)")
    for r in records:
        if not r["pass"]:
            print("FAIL", r["object"], r["owning_label"], "; ".join(r["problems"]))
    return 0 if summary.get("failed", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
