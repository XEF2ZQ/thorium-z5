from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from packaging.requirements import Requirement
from packaging.tags import Tag, sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename

runtime = Path(r"C:\src\build-runtime")
lock_file = Path(r"C:\src\chromium\src\vpython.toml.uv.lock")
cipd = Path(r"C:\src\depot_tools\.cipd_client.exe")
wheelhouse = runtime / "chromium-wheels"
tags = {tag: index for index, tag in enumerate(sys_tags())}


def locked_wheels():
    lock = lock_file.read_text(encoding="utf-8")
    blocks = re.split(r"(?m)(?=^[A-Za-z0-9][A-Za-z0-9._-]*==)", lock)
    result = {}
    for block in blocks:
        if not block or block.startswith("#"):
            continue
        header = block.splitlines()[0].removesuffix("\\").strip()
        req = Requirement(header)
        if req.marker and not req.marker.evaluate():
            continue
        version = next(iter(req.specifier)).version
        hashes = set(re.findall(r"--hash=sha256:([a-f0-9]{64})", block))
        if not hashes:
            raise RuntimeError(f"No lock hashes found for {req.name}")
        result[canonicalize_name(req.name)] = (version, hashes)
    return result


def candidate_packages():
    names = defaultdict(list)
    index = json.loads((runtime / "cipd-wheel-index.json").read_text(encoding="utf-8"))
    for package in index["result"]:
        tail = package.removeprefix("infra/python/wheels/")
        if "/" in tail:
            name, _, spec = tail.partition("/")
            match = re.fullmatch(r"windows-amd64_([^_]+)_([^_]+)", spec)
            if not match:
                continue
            rank = tags.get(Tag(*match.groups(), "win_amd64"))
            if rank is None:
                continue
        else:
            name = re.sub(r"-py(?:2_py3|3)$", "", tail)
            rank = 10000 if name != tail else 10001
        names[canonicalize_name(name)].append((rank, package))
    return names


def inspect_wheel(filename, bytes_to_check, name, accepted_hashes):
    try:
        wheel_name, _, _, wheel_tags = parse_wheel_filename(filename)
    except ValueError:
        return False
    return (wheel_name == name and not tags.keys().isdisjoint(wheel_tags)
            and sha256(bytes_to_check).hexdigest() in accepted_hashes)


def recover(name, version, hashes, candidates):
    for wheel in wheelhouse.glob("*.whl"):
        if not wheel.name.lower().startswith(name.replace("-", "_") + "-"):
            continue
        if inspect_wheel(wheel.name, wheel.read_bytes(), name, hashes):
            return name, f"VERIFIED cached {wheel.name}", True
    variants = tuple(dict.fromkeys((version, version.replace("+chromium.", ".chromium."))))
    attempts = []
    with TemporaryDirectory(prefix="cipd-wheel-", dir=runtime / "temp") as temp:
        dest = Path(temp) / "package.zip"
        for _, package in sorted(candidates):
            for variant in variants:
                run = subprocess.run(
                    [str(cipd), "pkg-fetch", package, "-version", f"version:{variant}",
                     "-out", str(dest), "-log-level", "error"],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100,
                )
                if run.returncode != 0:
                    attempts.append(f"{package.rsplit('/',1)[-1]}:{variant} unavailable")
                    continue
                with ZipFile(dest) as bundle:
                    for member in bundle.namelist():
                        if not member.endswith(".whl"):
                            continue
                        filename = member.rsplit("/", 1)[-1]
                        data = bundle.read(member)
                        if not inspect_wheel(filename, data, name, hashes):
                            continue
                        fetched = Path(temp) / filename
                        fetched.write_bytes(data)
                        fetched.replace(wheelhouse / filename)
                        return name, f"VERIFIED {filename} from {package}", True
                attempts.append(f"{package.rsplit('/',1)[-1]}:{variant} no compatible locked hash")
    return name, f"MISSING {name}=={version}: {', '.join(attempts)}", False


def main():
    wheelhouse.mkdir(exist_ok=True)
    wheels = locked_wheels()
    candidates = candidate_packages()
    def task(item):
        name, (version, hashes) = item
        try:
            return recover(name, version, hashes, candidates[name])
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            return name, f"MISSING {name}=={version}: {error}", False
    missing = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        for name, message, ok in pool.map(task, wheels.items()):
            print(message, flush=True)
            if not ok:
                missing.append(name)
    print(f"Verified {len(wheels)-len(missing)} of {len(wheels)} locked compatible distributions.", flush=True)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
