from pathlib import Path
import re

root = Path(r"C:\src\chromium\src")
targets = {
    "skia/BUILD.gn": ("skia_opts_ml3", "skia_opts_ml4", "skcms_TransformHsw", "skcms_TransformSkx"),
    "third_party/blink/renderer/platform/BUILD.gn": ("blink_x86_avx",),
    "third_party/libvpx/BUILD.gn": ("libvpx_intrinsics_avx", "libvpx_intrinsics_avx2"),
    "third_party/libaom/BUILD.gn": ("libaom_intrinsics_avx", "libaom_intrinsics_avx2"),
    "third_party/webrtc/common_audio/BUILD.gn": ("common_audio_avx2",),
    "third_party/webrtc/modules/audio_processing/agc2/rnn_vad/BUILD.gn": ("vector_math_avx2",),
    "third_party/webrtc/modules/audio_processing/aec3/BUILD.gn": ("aec3_avx2",),
}
prepared = {}
for relpath, names in targets.items():
    path = root / relpath
    text = path.read_text(encoding="utf-8")
    for name in names:
        candidates = list(re.finditer(
            r'(?m)^(\s*)[a-z_]+\("' + re.escape(name) + r'"\) \{\n', text
        ))
        if len(candidates) > 1 and name.startswith("skcms_"):
            candidates = [
                m for m in candidates
                if re.match(r"\s*sources = " + name + r"\b", text[m.end():])
            ]
        if len(candidates) != 1:
            raise RuntimeError(f"Unable to identify a unique source target {relpath}:{name}")
        where = candidates[0]
        indent = where[1].split("\n")[-1] + "  "
        before = where.end()
        if '    # Keep the runtime-dispatched ISA settings for this target.' in text[before:before+150]:
            continue
        block = (
            indent + "# Keep the runtime-dispatched ISA settings for this target.\n"
            + indent + 'if (is_win && thorium_x86_profile == "znver5") {\n'
            + indent + '  configs -= [ "//build/config/compiler:thorium_x86_isa" ]\n'
            + indent + '}\n'
        )
        text = text[:before] + block + text[before:]
    prepared[path] = text
for path, text in prepared.items():
    path.write_text(text, encoding="utf-8", newline="\n")
print("Kept the original /arch flags for the 12 runtime-dispatched targets.")
