"""Build the library of the full-wave solver for Windows and Linux. Either computer builds both.

    python -m pip install ziglang==0.13.0
    python GRIM_Backend/po/calculation/native/build.py
"""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCES = "full_wave.c", "even_mesh.c"
TARGETS = {
    "full_wave.linux-x86_64.so": ("x86_64-linux-gnu.2.28", "-fPIC"),
    "full_wave.windows-amd64.dll": ("x86_64-windows-gnu",),
}


def digest():
    """Of the sources, whatever their line ends. The library knows it, so that a test can tell whether
    it was built from them."""
    return sha256(b"".join((HERE / name).read_bytes().replace(b"\r\n", b"\n") for name in SOURCES)).hexdigest()


def main():
    for name, target in TARGETS.items():
        subprocess.run([
            sys.executable, "-m", "ziglang", "cc", "-target", *target, "-march=x86_64", "-O3", "-std=gnu99",
            "-fno-math-errno", "-Wall", "-Wextra", "-Werror", "-shared", "-s", f'-DDIGEST="{digest()}"',
            *(str(HERE / source) for source in SOURCES), "-o", str(HERE / name), "-lm"], check=True)
        if name.endswith(".dll"):
            library = bytearray((HERE / name).read_bytes())
            header = int.from_bytes(library[60:64], "little")
            library[header + 8:header + 12] = bytes(4)      # the time of the build
            (HERE / name).write_bytes(library)
            (HERE / "full_wave.lib").unlink(missing_ok=True)
        print("Built", name)


if __name__ == "__main__":
    main()
