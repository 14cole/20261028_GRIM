"""Run GHOST's full unittest discovery and record counts in the selected runtime."""
from collections import Counter
import ctypes
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest

from scipy.linalg import _flapack
from threadpoolctl import threadpool_info

class CountSubtests(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.subtest_count = 0
        self.per_module = Counter()

    def startTest(self, test):
        self.per_module[test.__class__.__module__] += 1
        return super().startTest(test)

    def addSubTest(self, test, subtest, outcome):
        self.subtest_count += 1
        return super().addSubTest(test, subtest, outcome)


def main():
    study = Path(__file__).resolve().parent
    root = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2]).resolve()
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        raise ValueError("The desktop test uses Qt's offscreen platform.")
    provider = next(entry for entry in threadpool_info() if entry["internal_api"] == "openblas")
    if (provider["version"], provider["architecture"], provider["num_threads"]) != ("0.3.34", "Haswell", 2):
        raise RuntimeError(f"Unexpected provider settings {provider}")
    library = Path(provider["filepath"]).resolve()
    handle = ctypes.CDLL(_flapack.__file__)
    if ctypes.cast(handle.zgetrf_, ctypes.c_void_p).value != ctypes.cast(ctypes.CDLL(str(library)).zgetrf_, ctypes.c_void_p).value:
        raise ValueError("SciPy zgetrf did not bind to the managed OpenBLAS library")
    digest = hashlib.sha256(library.read_bytes()).hexdigest()
    if digest != "f1424288e9ac125331102c0150b66fbd244560987779552e0e97d5cfd9de572b":
        raise ValueError("The OpenBLAS provider differs from the qualified build")
    sys.path.insert(0, str(root / "tools/GHOST"))
    sys.path.insert(0, str(root))
    suite = unittest.defaultTestLoader.discover(str(root / "tools/GHOST/tests"))
    start = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2, resultclass=CountSubtests).run(suite)
    report = dict(
        ok=result.wasSuccessful(), test_count=result.testsRun,
        successful_subtest_callbacks=result.subtest_count if result.wasSuccessful() else None,
        total_subtest_callbacks=result.subtest_count, skipped=[(str(t), why) for t, why in result.skipped],
        failures=len(result.failures), errors=len(result.errors), expected_failures=len(result.expectedFailures),
        unexpected_successes=len(result.unexpectedSuccesses), test_modules=dict(result.per_module),
        wall_s=time.monotonic()-start, python=sys.version, host=platform.platform(), qt_platform=os.environ["QT_QPA_PLATFORM"],
        provider=provider, provider_sha256=digest, binding=f"{_flapack.__file__}:zgetrf_",
        versions={p:importlib.metadata.version(p) for p in ["numpy","scipy","psutil","mpmath","PySide6","matplotlib","Pillow","imageio-ffmpeg"]},
        lock_sha256=hashlib.sha256((study / "desktop/3.13/pixi.lock").read_bytes()).hexdigest(),
    )
    output.write_text(json.dumps(report, indent=2)+"\n")
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
