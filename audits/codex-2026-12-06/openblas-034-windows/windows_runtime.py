"""Attest the private DLL used by SciPy's live complex GETRF import on Windows x64."""
import ctypes
import hashlib
import json
import os
from pathlib import Path

import pefile
from scipy.linalg import _flapack


def actual_getrf(expected_hash, version):
    managed = os.environ.get("GHOST_QUAL_PROVIDER") == "managed"
    metadata = json.loads((Path(__file__).parent/"managed"/"managed-win-pe.json").read_text())["files"] if managed else {}
    if managed:
        if version != "0.3.34":
            raise RuntimeError("Managed qualification only accepts the separately locked candidate")
        expected_hash = metadata["Library/bin/openblas.dll"]["sha256"]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    module = kernel32.GetModuleHandleW
    module.argtypes = [ctypes.c_wchar_p]
    module.restype = ctypes.c_void_p
    symbol = kernel32.GetProcAddress
    symbol.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    symbol.restype = ctypes.c_void_p
    module_path = kernel32.GetModuleFileNameW
    module_path.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32]
    module_path.restype = ctypes.c_uint32
    ext = Path(_flapack.__file__).resolve()
    if managed and hashlib.sha256(ext.read_bytes()).hexdigest() != metadata["lib/site-packages/scipy/linalg/_flapack.cp311-win_amd64.pyd"]["sha256"]:
        raise RuntimeError("SciPy extension differs from the Windows conda-forge lock")
    base = module(str(ext))
    if not base:
        raise ctypes.WinError(ctypes.get_last_error())
    pe = pefile.PE(str(ext), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
    if managed:
        entry, = [i for i in pe.DIRECTORY_ENTRY_IMPORT if i.dll.lower() == b"liblapack.dll"]
        target_name = b"zgetrf_"
    else:
        entry, = [i for i in pe.DIRECTORY_ENTRY_IMPORT if i.dll.startswith(b"libscipy_openblas-")]
        target_name = b"scipy_zgetrf_"
    getrf, = [i for i in entry.imports if i.name == target_name]
    private = module(entry.dll.decode("ascii"))
    if not private:
        raise ctypes.WinError(ctypes.get_last_error())
    iat_address = ctypes.c_void_p.from_address(base + getrf.address - pe.OPTIONAL_HEADER.ImageBase).value
    target = symbol(private, getrf.name)
    if not target or target != iat_address:
        raise RuntimeError("SciPy's live GETRF import does not point to the claimed OpenBLAS DLL")
    def path_for(handle):
        buf = ctypes.create_unicode_buffer(32768)
        if not handle or not (0 < module_path(handle, buf, len(buf)) < len(buf)):
            raise ctypes.WinError(ctypes.get_last_error())
        return Path(buf.value)
    importer = path_for(private)
    if managed:
        if hashlib.sha256(importer.read_bytes()).hexdigest() != metadata["Library/bin/liblapack.dll"]["sha256"]:
            raise RuntimeError("Runtime LAPACK forwarder differs from lock")
        private = module("openblas.dll")
        if not private or iat_address != symbol(private, getrf.name):
            raise RuntimeError("Live LAPACK forwarder did not resolve to the managed OpenBLAS export")
    resolved = path_for(private)
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    if digest != expected_hash:
        raise RuntimeError(f"Unexpected live DLL hash {digest}")
    library = ctypes.CDLL(str(resolved), handle=private)
    def read(name, result_type):
        function = getattr(library, ("openblas_get_" if managed else "scipy_openblas_get_") + name)
        function.restype = result_type
        value = function()
        return value.decode("ascii") if isinstance(value, bytes) else value
    config = read("config", ctypes.c_char_p)
    tokens = config.split()
    if len(tokens) < 2 or tokens[0] != "OpenBLAS" or not (tokens[1] == version or tokens[1].startswith(version + ".")):
        raise RuntimeError(f"Expected {version}: {config}")
    return {"extension": str(ext), "import_dll": str(importer), "import_symbol": getrf.name.decode(), "library": str(resolved), "sha256": digest,
            "live_getrf_matches_dll_export": True, "config": config, "kernel": read("corename", ctypes.c_char_p),
            "threads": read("num_threads", ctypes.c_int)}
