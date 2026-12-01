"""Check the shipped GHOST libraries with the Python interpreter used by GRIM."""
import argparse
import ctypes
import hashlib
import json
import os
import platform
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


def check_libraries():
    from ghost_backend.bor import streaming
    from ghost_backend.bor.native.build_kernel import REQUIRED_SYMBOLS as bor_symbols
    from ghost_backend.twod.assembly.native import far, library_path, near, table
    from ghost_backend.twod.assembly.native.build import REQUIRED_SYMBOLS as twod_symbols

    system = platform.system()
    machine = platform.machine().lower()
    if system == "Darwin":
        manifest = ROOT / "NATIVE_LIBRARIES_MACOS.json"
        entries = [row for row in json.loads(manifest.read_text())["libraries"]
                   if row["architecture"] == machine]
        bor_name = f"bor_stream_kernel.darwin-{machine}.dylib"
    elif system == "Linux" and machine == "x86_64":
        entries = json.loads((ROOT / "NATIVE_LIBRARIES_LINUX.json").read_text())["libraries"]
        bor_name = "bor_stream_kernel.linux-x86_64.so"
    else:
        raise RuntimeError(f"No release manifest for {system} {machine}.")

    bor_path = ROOT / "ghost_backend" / "bor" / "native" / bor_name
    expected = {library_path(name): symbols for name, symbols in twod_symbols.items()}
    expected[bor_path] = bor_symbols
    if len(entries) != 4 or {ROOT / row["path"] for row in entries} != expected.keys():
        raise RuntimeError(f"The native library manifest is incomplete for {system} {machine}.")
    for row in entries:
        path = ROOT / row["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise RuntimeError(f"Native library checksum mismatch: {path}")
        library = ctypes.CDLL(str(path))
        for symbol in expected[path]:
            getattr(library, symbol)
        print(f"Verified {path.name}")

    if not (far.library() and far.tile_library() and table.library() and near.available()):
        raise RuntimeError("GHOST cannot use one or more native 2-D kernels with this Python/NumPy.")
    if (streaming._NATIVE is None or Path(streaming._NATIVE._name).resolve() != bor_path
            or streaming.sampling_backend_name() != "banded_native_pairs"):
        raise RuntimeError("GHOST could not select its native BoR sampler.")


def check_numerics():
    import numpy as np
    from ghost_backend.bor import kernels
    from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.assembly.native import far, near, table
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d

    # Exercise BoR moments and the 2-D thin-gap contraction independently of the
    # fixture below, which has no thin gaps and takes the monostatic 2-D path.
    weights = np.array([[[1.0, 2.0], [3.0, 4.0]]])
    xi = np.array([[0.1, 0.9]])
    if kernels._native_entry("parity_moments") is None:
        raise RuntimeError("The native BoR angular moments are unavailable.")
    cosine, sine = kernels._parity_moments(weights, weights, xi, 3)
    arguments = xi[:, :, None] * np.arange(3)
    np.testing.assert_allclose(cosine, weights @ np.cos(arguments), atol=1e-13)
    np.testing.assert_allclose(sine, weights @ np.sin(arguments), atol=1e-13)
    values = weights * (1.0 + 2.0j)
    np.testing.assert_allclose(near.thin_contract(weights, values), weights.swapaxes(1, 2) @ values)

    fixture = ROOT / "ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo"
    geometry = build_geometry_snapshot(*parse_geometry(fixture.read_text()))
    calls = Counter()

    def count_successes(function):
        def counted(*args, **kwargs):
            value = function(*args, **kwargs)
            if value is not None:
                calls[function.__name__] += 1
            return value
        return counted

    with ExitStack() as stack, cpu_allocation_scope(1):
        for module, name in ((far, "far_block"), (table, "evaluate")):
            stack.enter_context(patch.object(module, name, count_successes(getattr(module, name))))
        result = solve_monostatic_rcs_2d(
            geometry, [1.0], [-30.0, 0.0, 30.0], geometry_units="meters",
            strict_quality_gate=True, execution_options=dict(efficient_defaults(), basis_order=1,
                mesh_strategy="global", factorization="dense", assembly_threads=1, blas_threads=1))
    if not calls["far_block"] or not calls["evaluate"]:
        raise RuntimeError(f"The dielectric solve did not exercise both native far and table kernels: {calls}")

    # Same-mesh baseline from the released Linux x86-64 solver at 3087561.
    references = {"VV": 0.6398805124 + 1.1008502187j, "HH": 0.9983388279 - 2.8059547903j}
    for pol, reference in references.items():
        rows = result["co_solved_samples"][pol]
        np.testing.assert_array_equal([row["theta_inc_deg"] for row in rows], [-30.0, 0.0, 30.0])
        fields = np.array([complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in rows])
        if not np.isfinite(fields).all():
            raise RuntimeError(f"The 2-D smoke solve returned a non-finite {pol} field.")
        np.testing.assert_allclose(fields[1], reference, rtol=1e-7)
    print(f"BoR and 2-D checks passed. Both polarizations solved, with {calls['far_block']} native far "
          f"and {calls['evaluate']} native table calls.")


def check_gui(platform_name="offscreen"):
    os.environ["QT_QPA_PLATFORM"] = platform_name
    sys.path.insert(0, str(ROOT.parents[1]))
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from GRIM_Backend.ui.app import GrimCutWindow

    with TemporaryDirectory() as directory:
        app = QApplication([])
        if app.platformName() != platform_name:
            raise RuntimeError(f"Expected Qt platform {platform_name}, got {app.platformName()}")
        settings = QSettings(str(Path(directory) / "verify.ini"), QSettings.Format.IniFormat)
        window = GrimCutWindow(settings=settings)
        window.show()
        window.main_tabs.setCurrentWidget(window.ghost_integration)
        app.processEvents()
        if not window.ghost_integration.ensure_loaded():
            raise RuntimeError(f"The embedded GHOST workspace failed to start: {window.ghost_integration.load_error}")
        window.close()
        app.processEvents()
    print(f"GRIM and the embedded GHOST workspace started using {platform_name}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--load-only", action="store_true", help="verify binaries, exports and backend selection")
    mode.add_argument("--gui-smoke", action="store_true", help="also open and close the GRIM/GHOST GUI offscreen")
    args = parser.parse_args()
    check_libraries()
    if not args.load_only:
        check_numerics()
    if args.gui_smoke:
        check_gui()


if __name__ == "__main__":
    main()
