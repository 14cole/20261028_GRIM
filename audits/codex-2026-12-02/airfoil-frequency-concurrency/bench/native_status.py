"""Check the native libraries as found by the shipping 2-D backend."""
import hashlib, json, os, platform, sys
from pathlib import Path
from ghost_backend.twod.assembly import native
from ghost_backend.twod.assembly.native import near,far,table
out={}
for kind,f in [('near',near._dll),('far',far.library),('table',table.library)]:
    path=Path(native.library_path(kind)).resolve()
    out[kind]=dict(path=str(path),loaded=f() is not None,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
print(json.dumps(dict(python=sys.version,system=platform.platform(),native=out),indent=2))
