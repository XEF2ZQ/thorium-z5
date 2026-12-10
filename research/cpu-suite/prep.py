"""Prepare the suite's fixed inputs in <OUT>/inputs and record their SHA-256 in inputs.json.

  corpus.bin   compression corpus: every file under third_party/blink/renderer/core/layout (C++ source text),
               then HarfBuzz's benchmark fonts (binary), concatenated in sorted path order
  fonts/, texts/   HarfBuzz's own shaping-benchmark fonts and texts (third_party/harfbuzz/src/perf)
  av1.ivf      the first 90 frames of the browser benchmark's AV1 clip (benchmark/workloads, 3840x2160),
               remuxed without re-encoding (ffmpeg -c copy)
Everything else is generated inside the drivers from fixed seeds.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from build import SRC, TP, OUT

INP = OUT / "inputs"
AV1_SRC = Path(r"C:\z5-artifacts\bench\assets\av1_2160p60.webm")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    INP.mkdir(parents=True, exist_ok=True)
    parts = sorted(p for p in (TP / "blink" / "renderer" / "core" / "layout").rglob("*") if p.is_file())
    parts += sorted(p for p in (TP / "harfbuzz" / "src" / "perf" / "fonts").iterdir() if p.is_file())
    with open(INP / "corpus.bin", "wb") as f:
        for p in parts:
            f.write(p.read_bytes())
    for sub in ("fonts", "texts"):
        shutil.copytree(TP / "harfbuzz" / "src" / "perf" / sub, INP / sub, dirs_exist_ok=True)
    ivf = INP / "av1.ivf"
    if not ivf.exists():
        subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-y", "-i", str(AV1_SRC), "-map", "0:v:0",
                        "-c", "copy", "-frames:v", "90", "-f", "ivf", str(ivf)], check=True)
    files = {str(p.relative_to(INP)).replace("\\", "/"): {"bytes": p.stat().st_size, "sha256": sha(p)}
             for p in sorted(INP.rglob("*")) if p.is_file()}
    info = {"corpus_sources": {"text": "third_party/blink/renderer/core/layout/** (sorted)",
                               "binary": "third_party/harfbuzz/src/perf/fonts/* (sorted)",
                               "files": len(parts)},
            "av1_source": "benchmark/workloads asset av1_2160p60.webm, first 90 frames, stream copy",
            "files": files}
    (OUT / "inputs.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(json.dumps({k: v["bytes"] for k, v in files.items() if "/" not in k}, indent=1))


if __name__ == "__main__":
    main()
