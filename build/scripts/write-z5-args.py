from pathlib import Path
import re

source = Path(r"C:\src\chromium\src")
out_root = Path(r"C:\z5-artifacts")
thorium_args = Path(r"C:\src\thorium\win_args.gn")
log = (out_root / "gn-args-list.log").read_text(encoding="utf-8-sig")
known = set(re.findall(r"(?m)^([a-z][a-z0-9_]*)\s*=", log))

policy = {
    "is_official_build": "true", "is_debug": "false", "is_component_build": "false",
    "symbol_level": "0", "blink_symbol_level": "0", "v8_symbol_level": "0",
    "use_thin_lto": "true", "thin_lto_enable_optimizations": "true",
    "treat_warnings_as_errors": "false", "enable_resource_allowlist_generation": "false",
    "thorium_x86_profile": '"znver5"',
}
assignment = re.compile(r"^([a-z][a-z0-9_]*)\s*=")
needed = {"chrome_pgo_phase", "pgo_data_path", "thorium_x86_profile"}
if not needed.issubset(known):
    raise RuntimeError(f"GN did not report required arguments: {sorted(needed - known)}")

shared_lines = []
seen = set()
dropped = []
for line in thorium_args.read_text(encoding="utf-8").splitlines():
    match = assignment.match(line)
    if not match:
        shared_lines.append(line)
        continue
    name = match[1]
    if name not in known:
        dropped.append(name)
        continue
    if name in needed - {"thorium_x86_profile"}:
        continue
    seen.add(name)
    shared_lines.append(f"{name} = {policy[name]}" if name in policy else line)
for name, value in policy.items():
    if name in known and name not in seen:
        shared_lines.append(f"{name} = {value}")
    elif name not in known:
        dropped.append(name)

shared = "\n".join(shared_lines).strip() + "\n"
entries = {
    # Chromium defaults use_thin_lto to false while chrome_pgo_phase == 1 (see
    # build/config/compiler/compiler.gni). Profile counters are inserted at
    # compile time before inlining, so the final ThinLTO build can still use them.
    "z5_instr": re.sub(r"(?m)^use_thin_lto = true$", "use_thin_lto = false", shared)
    + "chrome_pgo_phase = 1\n",
    "z5_final": shared + 'chrome_pgo_phase = 2\npgo_data_path = "C:/z5-artifacts/z5.profdata"\n',
}
for name, value in entries.items():
    target = source / "out" / name
    target.mkdir(parents=True, exist_ok=True)
    (target / "args.gn").write_text(value, encoding="utf-8", newline="\n")

print("Dropped arguments absent from the pinned GN declarations:", sorted(set(dropped)))
print("Both args.gn files share every setting except chrome_pgo_phase and the final profile path.")
