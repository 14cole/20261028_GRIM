"""Attest the private DLL used by SciPy's live complex GETRF import on Windows x64."""
import ctypes
import hashlib
from pathlib import Path

import pefile
from scipy.linalg import _flapack


def actual_getrf(expected_hash, version):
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
    base = module(str(ext))
    if not base:
        raise ctypes.WinError(ctypes.get_last_error())
    pe = pefile.PE(str(ext), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
    entry, = [i for i in pe.DIRECTORY_ENTRY_IMPORT if i.dll.startswith(b"libscipy_openblas-")]
    getrf, = [i for i in entry.imports if i.name == b"scipy_zgetrf_"]
    private = module(entry.dll.decode("ascii"))
    if not private:
        raise ctypes.WinError(ctypes.get_last_error())
    iat_address = ctypes.c_void_p.from_address(base + getrf.address - pe.OPTIONAL_HEADER.ImageBase).value
    target = symbol(private, getrf.name)
    if not target or target != iat_address:
        raise RuntimeError("SciPy's live GETRF import does not point to the claimed OpenBLAS DLL")
    buf = ctypes.create_unicode_buffer(32768)
    if not (0 < module_path(private, buf, len(buf)) < len(buf)):
        raise ctypes.WinError(ctypes.get_last_error())
    resolved = Path(buf.value)
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    if digest != expected_hash:
        raise RuntimeError(f"Unexpected live DLL hash {digest}")
    library = ctypes.CDLL(str(resolved), handle=private)
    def read(name, result_type):
        function = getattr(library, "scipy_openblas_get_" + name)
        function.restype = result_type
        value = function()
        return value.decode("ascii") if isinstance(value, bytes) else value
    config = read("config", ctypes.c_char_p)
    tokens = config.split()
    if len(tokens) < 2 or tokens[0] != "OpenBLAS" or not (tokens[1] == version or tokens[1].startswith(version + ".")):
        raise RuntimeError(f"Expected {version}: {config}")
    return {"extension": str(ext), "library": str(resolved), "sha256": digest,
            "live_getrf_matches_dll_export": True, "config": config, "kernel": read("corename", ctypes.c_char_p),
            "threads": read("num_threads", ctypes.c_int)}
