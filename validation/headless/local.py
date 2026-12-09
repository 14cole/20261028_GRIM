"""Exercise the distributed, edit-and-run public headless script in a fresh process."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np


def configured(source, settings):
    lines = source.read_text(encoding="utf-8").splitlines()
    remaining = set(settings)
    for node in ast.parse("\n".join(lines)).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in remaining:
                lines[node.lineno - 1:node.end_lineno] = [f"{name} = {settings[name]!r}"] + [""] * (node.end_lineno - node.lineno)
                remaining.remove(name)
    assert not remaining, remaining
    return "\n".join(lines) + "\n"


def native(root):
    sys.path.insert(0, str(root / "tools/GHOST"))
    from ghost_backend.bor import streaming
    from ghost_backend.twod.assembly.native import far, near, table
    assert far.library() and far.tile_library() and near.available() and table.library()
    assert streaming.sampling_backend_name() == "banded_native_pairs"
    print("2-D far/near/table and BoR native libraries loaded.", flush=True)


def collect(path):
    outputs = {}
    for filename in path.glob("out/run_*/results/FRD/*.grim"):
        with np.load(filename,allow_pickle=False) as f:
            envelope = json.loads(str(f["solver_metadata_json"].item()))
            meta = envelope["metadata"]
            field = f["rcs_complex"].copy()
            assert field.shape == (4, 1, 1, 2) and np.isfinite(field).all(), field.shape
            assert np.all(np.max(np.abs(field), axis=(0,1,2)) > 0)
            print(filename.name, "P", meta.get("polynomial_degree"), "panels", meta.get("panel_count"), "status", meta.get("mesh_convergence_certified"), flush=True)
            outputs[filename.name] = field, meta
    return outputs


def compare(checked, literal):
    a, b = collect(checked), collect(literal)
    assert len(a) == len(b) == 2 and a.keys() == b.keys(), (a.keys(), b.keys())
    for key in a:
        x, mx = a[key]
        y, my = b[key]
        err = np.max(np.abs(x-y), axis=(0,1,2))/np.max(np.abs(y), axis=(0,1,2))
        print(key, "peak-relative VV and HH differences", err.tolist(), flush=True)
        assert np.all(err < 1e-12), err
        assert mx["panels_per_wavelength"] == 10 and my.get("panels_per_wavelength") is None
        for m in (mx,my):
            assert m["polynomial_degree"] == 3 and m["mesh_convergence_certified"] is False
            assert m["backend_selection"]["automatic_policy"] is True
            assert m["execution_options"]["enforce_mesh_density"] is True


def run(root, output, variant):
    native(root)
    backend = root / "tools/GHOST/ghost_backend"
    source = backend / "run_local_monostatic.py"
    frd, opn = output / "FRD", output / "OPN"
    frd.mkdir(parents=True)
    opn.mkdir()
    square = (backend / "geometry/geometries/material_examples/type2_pec.geo").read_text()
    if variant == "literal":
        square = square.replace("properties: 2 0 0 0 0","properties: 2 -10 0 0 0")
        assert "-10" in square
    geometry = frd / "square.geo"
    geometry.write_text(square)
    original = hashlib.sha256(geometry.read_bytes()).hexdigest()
    cfg = dict(FRD_DIR=str(frd), OPN_DIR=str(opn), OUTPUT_DIR=str(output/"out"),
               GEOMETRY_UNITS="meters", FREQUENCIES_GHZ=[0.75,1.2] if variant in ("override", "literal") else [1.0],
               AZIMUTHS_DEG=[0.,30.,60.,90.], WORKERS=2, PLANNING_WORKERS=1)
    if variant not in ("automatic",):
        cfg.update(MESH_STRATEGY="global", MESH_CERTIFICATION=False, BASIS_ORDER=3)
    if variant in ("override","refusal"):
        cfg.update(PANELS_PER_WAVELENGTH=10 if variant=="override" else 2)
    script = output / "run_local_monostatic.py"
    script.write_text(configured(source,cfg))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(root), str(backend.parent)]), GHOST_BACKEND_PATH=str(backend))
    p = subprocess.run([sys.executable,str(script)], env=env, cwd=output, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
    print(p.stdout, flush=True)
    (output / "log.log").write_text(p.stdout,encoding="utf-8")
    assert original == hashlib.sha256(geometry.read_bytes()).hexdigest()
    files = collect(output)
    if variant == "refusal":
        assert not files and p.returncode != 0 and "4 or more panels per wavelength" in p.stdout, (p.returncode,files)
    else:
        assert p.returncode == 0 and len(files) == len(cfg["FREQUENCIES_GHZ"]), (p.returncode, files.keys())
        if variant == "automatic":
            assert all(m["mesh_convergence_certified"] for a,m in files.values())


def run_bor(root, output):
    native(root)
    backend = root / "tools/GHOST/ghost_backend"
    output.mkdir()
    cfg = dict(GEOMETRY_DIRS=[str(backend / "geometry/geometries/BOR")], FREQUENCIES_GHZ=[0.5], AZIMUTHS_DEG=[0.,45.], ELEVATIONS_DEG=[0.], WORKERS=1, WORKERS_PER_UNIT=1, MESH_CERTIFICATION=False, OUTPUT_DIR=str(output/"out"))
    script = output / "run_local_bor.py"
    script.write_text(configured(backend/"run_local_bor.py",cfg))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(root), str(backend.parent)]), GHOST_BACKEND_PATH=str(backend))
    proc = subprocess.run([sys.executable,str(script)],env=env,cwd=output,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
    print(proc.stdout, flush=True)
    (output / "log.log").write_text(proc.stdout,encoding="utf-8")
    files = list((output/"out").glob("run_*/results/*.grim"))
    pol_files = list((output/"out").glob("run_*/results/by_frequency/*.grim"))
    assert len(pol_files) == 2, pol_files
    assert proc.returncode == 0 and len(files) == 1, (proc.returncode,files)
    with np.load(files[0],allow_pickle=False) as f:
        vals=f["rcs_complex"]
        assert np.isfinite(vals).all() and np.max(np.abs(vals)) > 0, vals
        print("BoR shapes",vals.shape,"max field",np.max(np.abs(vals)),flush=True)


if __name__ == "__main__":
    a,b = (Path(v).resolve() for v in sys.argv[1:3])
    variant = sys.argv[3]
    if variant=="bor":
        run_bor(a,b)
    elif variant=="compare":
        compare(a,b)
    else:
        run(a,b,variant)
