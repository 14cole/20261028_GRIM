"""Locate and verify the Windows DLLs specified by a Pixi lock, without installation."""
import io
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import sys
import urllib.request
from zipfile import ZipFile
import pefile
import yaml

lock = yaml.safe_load(Path(sys.argv[1]).read_text())
out = Path(sys.argv[2])
sources = {}
bindings = {}
for pkg in lock["packages"]:
    url = pkg.get("conda","")
    filename = url.rsplit("/", 1)[-1]
    if "/win-64/" not in url or not filename.startswith(("scipy-", "liblapack-", "libblas-", "libopenblas-")):
        continue
    path = out / filename
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != pkg["sha256"]:
        raise RuntimeError(f"Bad download {filename}")
    sources[filename] = {"url":url,"sha256":pkg["sha256"]}
    with ZipFile(path) as archive:
        compressed, = [n for n in archive.namelist() if n.startswith('pkg-') and n.endswith('.tar.zst')]
        package = subprocess.run(["zstd", "-d","-q","-c"], input=archive.read(compressed), capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(package.stdout)) as archive:
        for item in archive:
            name = Path(item.name).name
            if not (name.lower().endswith(".dll") or name.startswith("_flapack.") and name.endswith(".pyd")):
                continue
            if not item.isfile():
                bindings[item.name] = {"link":item.linkname}
                continue
            buf = archive.extractfile(item).read()
            (out/name).write_bytes(buf)
            pe = pefile.PE(data=buf,fast_load=True,max_symbol_exports=20000)
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[s] for s in ("IMAGE_DIRECTORY_ENTRY_EXPORT","IMAGE_DIRECTORY_ENTRY_IMPORT")])
            imports = {d.dll.decode():[sym.name.decode() for sym in d.imports if sym.name and b"zgetrf" in sym.name.lower()] for d in getattr(pe,"DIRECTORY_ENTRY_IMPORT",[])}
            exports = {sym.name.decode():(sym.forwarder.decode() if sym.forwarder else None) for sym in getattr(getattr(pe,'DIRECTORY_ENTRY_EXPORT',None),'symbols',[]) if sym.name and (sym.name.lower().startswith((b"openblas_get_config",b"openblas_get_corename",b"openblas_get_num_threads")) or sym.name.lower()==b"zgetrf_")}
            bindings[item.name] = {"sha256":hashlib.sha256(buf).hexdigest(),"imports":imports,"exports":exports}
record = {"source":sources,"files":bindings}
(out/"managed-win-pe.json").write_text(json.dumps(record,indent=2)+"\n")
for f,rec in bindings.items():
    print(f, rec.get("sha256"), {k:v for k,v in rec.get("imports",{}).items() if v}, rec.get("exports"),rec.get("link"))
