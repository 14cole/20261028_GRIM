"""Build and self-test a private Windows-only allocator for the optional dense audit."""

import gc
import hashlib
import msvcrt
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from common import OUT, ROOT, sha, write
from mapped import library


def build():
    assert sys.platform == "win32" and sys.maxsize > 2**32 and sys.version_info >= (3, 12)
    path = OUT / "storage"
    path.mkdir(parents=True, exist_ok=True)
    vswhere = (
        Path(os.environ["ProgramFiles(x86)"])
        / "Microsoft Visual Studio"
        / "Installer"
        / "vswhere.exe"
    )
    vs = Path(
        subprocess.check_output(
            [
                vswhere,
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                "-property",
                "installationPath",
                "-utf8",
            ],
            encoding="utf8",
        ).strip()
    )
    setup = vs / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
    assert setup.is_file()
    # Activate the MSVC toolchain only in the compiler's child environment.
    lines = subprocess.check_output(
        f'cmd.exe /d /s /c "call "{setup}" >nul && set"', encoding="mbcs"
    ).splitlines()
    env = {k: v for line in lines if "=" in line for k, v in [line.split("=", 1)] if k}
    tool = Path(env["VCToolsInstallDir"]) / "bin" / "Hostx64" / "x64" / "cl.exe"
    source = ROOT / "owned_storage.c"
    exe = path / "owned_storage.pyd"
    python = Path(sys.base_prefix)
    subprocess.run(
        [
            tool,
            "/nologo",
            "/O2",
            "/LD",
            "/MD",
            "/W3",
            "/I" + np.get_include(),
            "/I" + str(python / "Include"),
            source,
            "/link",
            "/LIBPATH:" + str(python / "libs"),
            "/OUT:" + exe.name,
        ],
        check=True,
        env=env,
        cwd=path,
    )
    return dict(
        numpy=np.__version__,
        python=platform.python_version(),
        msvc=env["VCToolsVersion"].rstrip("\\"),
        source_lf_sha256=hashlib.sha256(source.read_text(encoding="utf8").encode()).hexdigest(),
        binary_sha256=sha(exe),
    )


def self_test():
    lib = library()
    handler = np._core.multiarray.get_handler_name
    before = handler()
    assert lib.live() == 0
    with tempfile.TemporaryFile(dir=OUT) as file:
        handle = msvcrt.get_osfhandle(file.fileno())
        n = 128
        file.truncate(n * n * 16)
        for wrong in (-1, 0, 1, n + 1, sys.maxsize):
            try:
                lib.empty(handle, wrong)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid scratch accepted")
            assert lib.live() == 0 and handler() == before
        for index in range(3):
            a = lib.empty(handle, n)
            assert a.shape == (n, n) and a.dtype == np.complex128
            assert a.flags.owndata and a.flags.f_contiguous and a.flags.writeable and a.base is None
            assert handler(a) == "ghost_reference_file" and handler() == before
            assert handler(np.empty(3)) == before and lib.live() == 1
            if index:
                np.testing.assert_array_equal(a, complex(index - 1, 8))
            a.fill(complex(index, 8))
            view = a[:, 5]
            del a
            gc.collect()
            assert lib.live() == 1
            np.testing.assert_array_equal(view, complex(index, 8))
            del view
            gc.collect()
            assert lib.live() == 0 and handler() == before
    return dict(invalid_sizes_rejected=5, owned_allocations_released=3, restored_handler=True)


if __name__ == "__main__":
    result = build()
    result.update(self_test())
    write(OUT / "storage" / "build.json", result)
    print(result)
