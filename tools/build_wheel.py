"""
Build one PyM3DS wheel per platform.

The poetry-core backend (`python -m build`, no Poetry CLI needed) bundles every core found in the gitignored
`PyM3DS/m3ds/lib/vendor/` and tags the wheel `cp3XX-cp3XX-<platform>`. This script keeps only the target platform's
core and retags the wheel `py3-none-<platform>` (pure ctypes, no Python ABI). On Linux, run `auditwheel repair` on
the result to get the `manylinux_2_XX` tag.

    python tools/build_wheel.py --core <SDK>/bin/Sensor3d.dll        # local build with a core of your choice
    python tools/build_wheel.py --core <SDK>/lib/libSensor3D.so
    python tools/build_wheel.py                                      # core already in vendor/ (Deploy.py)
"""
import argparse
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = Path("PyM3DS", "m3ds", "lib", "vendor")
# vendor target -> (wheel platform tag before auditwheel, vendored file name)
TARGETS = {
    "win_amd64": ("win_amd64", "Sensor3d.dll"),
    "manylinux_x86_64": ("linux_x86_64", "libSensor3D.so"),
}


def _host_target() -> str:
    if sys.platform == "win32":
        return "win_amd64"
    if sys.platform.startswith("linux") and platform.machine() == "x86_64":
        return "manylinux_x86_64"
    sys.exit(f"Unsupported build platform: {sys.platform} / {platform.machine()}")


def _core_target(core: Path) -> str:
    return "win_amd64" if core.suffix.lower() == ".dll" else "manylinux_x86_64"


def _run(*args: str) -> None:
    subprocess.run([sys.executable, "-m", *args], check=True)


def vendor_core(core: Path, target: str) -> None:
    if not core.is_file():
        sys.exit(f"Core library not found: {core}")
    destination = ROOT / VENDOR / target / TARGETS[target][1]
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(core, destination)
    print(f"vendored {core} -> {destination.relative_to(ROOT)}")


def build(target: str, out_dir: Path) -> Path:
    platform_tag = TARGETS[target][0]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _run("build", "--wheel", "--outdir", str(tmp), str(ROOT))
        (built,) = tmp.glob("*.whl")

        _run("wheel", "unpack", str(built), "-d", str(tmp / "unpacked"))
        (unpacked,) = (tmp / "unpacked").iterdir()
        vendor = unpacked / VENDOR
        if not (vendor / target).is_dir():
            sys.exit(f"No core for {target} in {VENDOR}: pass one with --core")
        for vendor_dir in vendor.iterdir():
            if vendor_dir.name != target:
                shutil.rmtree(vendor_dir)

        (wheel_file,) = unpacked.glob("*.dist-info/WHEEL")
        lines = [line for line in wheel_file.read_text().splitlines() if not line.startswith("Tag:")]
        lines.append(f"Tag: py3-none-{platform_tag}")
        wheel_file.write_text("\n".join(lines) + "\n")

        out_dir.mkdir(parents=True, exist_ok=True)
        _run("wheel", "pack", str(unpacked), "-d", str(out_dir))
        return out_dir / f"{unpacked.name}-py3-none-{platform_tag}.whl"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--core", type=Path, help="Sensor3d.dll / libSensor3D.so to bundle")
    parser.add_argument("--platform", choices=sorted(TARGETS), help="default: from --core, else this machine")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args()

    target = args.platform or (_core_target(args.core) if args.core else _host_target())
    if args.core:
        vendor_core(args.core, target)
    print(build(target, args.out_dir))


if __name__ == "__main__":
    main()
