"""Check SciPy's complete named, private BLAS import set against the candidate DLL."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pefile


def image(data, directory):
    pe = pefile.PE(data=data, fast_load=True, max_symbol_exports=12000)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[directory]])
    return pe


def report(scipy_wheel, dependency_wheel):
    needed = set()
    extensions = []
    with ZipFile(scipy_wheel) as wheel:
        for filename in wheel.namelist():
            if not filename.endswith((".pyd", ".dll")):
                continue
            pe = image(wheel.read(filename), "IMAGE_DIRECTORY_ENTRY_IMPORT")
            for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
                if entry.dll.startswith(b"libscipy_openblas-"):
                    extensions.append(filename)
                    needed.update(symbol.name for symbol in entry.imports)
        stock_name, = [n for n in wheel.namelist() if n.startswith("scipy.libs/libscipy_openblas-") and n.endswith(".dll")]
        stock = wheel.read(stock_name)
    with ZipFile(dependency_wheel) as wheel:
        candidate = wheel.read("scipy_openblas32/lib/libscipy_openblas.dll")
    exports = image(candidate, "IMAGE_DIRECTORY_ENTRY_EXPORT")
    available = {symbol.name for symbol in exports.DIRECTORY_ENTRY_EXPORT.symbols}
    missing = needed - available
    def imports(dll):
        return sorted(e.dll.decode() for e in image(dll, "IMAGE_DIRECTORY_ENTRY_IMPORT").DIRECTORY_ENTRY_IMPORT)
    if not needed or missing or b"scipy_zgetrf_" not in needed:
        raise RuntimeError(f"Invalid candidate import coverage: {len(needed)} named imports, missing {missing}")
    return {
        "wheel": scipy_wheel.name, "wheel_sha256": hashlib.sha256(scipy_wheel.read_bytes()).hexdigest(),
        "private_dll": stock_name, "stock_dll_sha256": hashlib.sha256(stock).hexdigest(),
        "candidate_wheel": dependency_wheel.name, "candidate_wheel_sha256": hashlib.sha256(dependency_wheel.read_bytes()).hexdigest(),
        "candidate_dll_sha256": hashlib.sha256(candidate).hexdigest(),
        "extensions_using_private_blas": sorted(extensions), "distinct_imports":len(needed), "missing_imports":[],
        "stock_imported_dlls": imports(stock), "candidate_imported_dlls": imports(candidate),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scipy_wheel", type=Path)
    parser.add_argument("openblas_wheel", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    result = report(args.scipy_wheel, args.openblas_wheel)
    args.result.write_text(json.dumps(result, indent=2)+"\n")
    print(result["distinct_imports"], "distinct imports from", len(result["extensions_using_private_blas"]), "extensions")
