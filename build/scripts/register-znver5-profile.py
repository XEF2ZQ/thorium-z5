from pathlib import Path
import sys

source = Path(r"C:\src\chromium\src")
thorium = Path(r"C:\src\thorium")
gn_setup = source / "build/config/compiler_opt.gni"
cpu_check = thorium / "check_simd.py"


def replace_once(text, old, new, description):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{description}: expected one occurrence, found {count}")
    return text.replace(old, new)


def main():
    gn = gn_setup.read_text(encoding="utf-8")
    check = cpu_check.read_text(encoding="utf-8")
    if 'thorium_x86_profile == "znver5"' in gn:
        if 'PROFILE_REQUIREMENTS["znver5"]' not in check:
            raise RuntimeError("The Zen 5 GN profile and check_simd.py are out of sync")
        print("Zen 5 profile already registered.")
        return
    gn = replace_once(
        gn,
        '    thorium_x86_profile == "avx2_fma" || thorium_x86_profile == "avx512_skx"',
        '    thorium_x86_profile == "avx2_fma" || thorium_x86_profile == "avx512_skx" ||\n'
        '    thorium_x86_profile == "znver5"',
        "GN profile validation",
    )
    site = '    "thorium_x86_profile requires an x86 or x64 target")\n'
    gn = replace_once(
        gn, site,
        site + 'assert(thorium_x86_profile != "znver5" ||\n'
        '           (target_os == "win" && target_cpu == "x64"),\n'
        '       "znver5 is a Windows x64 profile")\n',
        "GN architecture constraint",
    )
    site = 'if (_thorium_x86_apply_profile) {\n  if (thorium_x86_profile == "sse2") {\n    thorium_windows_installer_label'
    gn = replace_once(
        gn, site,
        '# Apply the Windows x64 baseline to native host tools as well.\n'
        'if (thorium_x86_profile == "znver5" && is_win && current_cpu == "x64") {\n'
        '  thorium_x86_isa_cflags = [\n'
        '    "-march=znver5",\n'
        '    "-mprefer-vector-width=256",\n'
        '  ]\n'
        '  if (_thorium_x86_apply_profile) {\n'
        '    thorium_x86_required_cpu_features = 16354\n'
        '  }\n'
        '}\n\n' + site,
        "Windows x64 CPU policy location",
    )

    check = replace_once(
        check, 'FEATURE_NAMES = {\n',
        'FEATURE_NAMES = {\n    "amd_family_1a": "AMD CPUID family 0x1A",\n',
        "CPU feature description",
    )
    point = '}\n\n\nclass CpuDetectionError'
    check = replace_once(
        check, point,
        '}\nPROFILE_REQUIREMENTS["znver5"] = (\n'
        '    "amd_family_1a", *PROFILE_REQUIREMENTS["avx512_skx"],\n'
        ')\n\n\nclass CpuDetectionError',
        "CPU requirements table",
    )
    check = replace_once(
        check, '        maximum_leaf = cpuid(0)[0]\n',
        '        maximum_leaf, vendor_ebx, vendor_ecx, vendor_edx = cpuid(0)\n',
        "CPUID vendor",
    )
    check = replace_once(
        check, '        _, _, leaf1_ecx, leaf1_edx = cpuid(1)\n        features: set[str] = set()\n',
        '        leaf1_eax, _, leaf1_ecx, leaf1_edx = cpuid(1)\n'
        '        features: set[str] = set()\n'
        '        family = (leaf1_eax >> 8) & 0xF\n'
        '        if family == 0xF:\n'
        '            family += (leaf1_eax >> 20) & 0xFF\n'
        '        amd_vendor = (0x68747541, 0x444D4163, 0x69746E65)\n'
        '        if (vendor_ebx, vendor_ecx, vendor_edx) == amd_vendor and family == 0x1A:\n'
        '            features.add("amd_family_1a")\n',
        "CPUID family requirement",
    )
    gn_setup.write_text(gn, encoding="utf-8", newline="\n")
    cpu_check.write_text(check, encoding="utf-8", newline="\n")
    print("Registered the Windows x64 Znver5 ISA profile and AMD family check.")


if __name__ == "__main__":
    sys.exit(main())
