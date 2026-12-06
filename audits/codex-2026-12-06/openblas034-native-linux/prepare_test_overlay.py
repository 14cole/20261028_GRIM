"""Create a private test-only copy of the SciPy wheel with matching LP64 OpenBLAS."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

def digest(path):
    return hashlib.file_digest(path.open("rb"),"sha256").hexdigest()

def unique(paths):
    paths=list(paths)
    if len(paths)!=1:
        raise RuntimeError(f"Expected one file, found {paths}")
    return paths[0]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scipy-root", required=True, type=Path, help="Site directory containing scipy and scipy.libs")
    parser.add_argument("--blas-root", required=True, type=Path, help="Site directory containing scipy_openblas32/lib")
    parser.add_argument("--out", required=True, type=Path, help="New test-only PYTHONPATH directory")
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    scipy_root=args.scipy_root.resolve()
    blas_root=args.blas_root.resolve()/"scipy_openblas32"/"lib"
    libs=out/"scipy.libs"
    for name in ("scipy","scipy.libs"):
        shutil.copytree(scipy_root/name,out/name)
    for path in scipy_root.glob("scipy-*.dist-info"):
        shutil.copytree(path,out/path.name)
    if sys.platform.startswith("linux"):
        target=unique(libs.glob("libscipy_openblas-*.so"))
        candidate=blas_root/"libscipy_openblas.so"
        extras=[p for p in blas_root.iterdir() if ".so." in p.name and p.is_file()]
    elif sys.platform=="win32":
        target=unique(libs.glob("libscipy_openblas-*.dll"))
        candidate=blas_root/"libscipy_openblas.dll"
        extras=[p for p in blas_root.glob("*.dll") if p!=candidate]
    else:
        raise RuntimeError(f"Unsupported test platform {sys.platform}")
    record={"scipy_root":str(scipy_root),"candidate":str(candidate),"replacement":str(target),
            "stock_sha256":digest(target),"candidate_sha256":digest(candidate),"dependencies":{}}
    for p in extras:
        dst=libs/p.name
        record["dependencies"][p.name]=digest(p)
        if dst.exists() and digest(dst)!=digest(p):
            raise RuntimeError(f"Unexpected collision {p.name}")
        shutil.copyfile(p,dst)
    shutil.copyfile(candidate,target)
    (out/"qualification-overlay.json").write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record))

if __name__=="__main__":
    main()
