"""same_shape.py OLD NEW FOLDER[,FOLDER…]: what the solvers get from a mesh is the same in two checkouts.

Everything that MeshShape keeps, to the last bit, apart from names that only one of the two has: for every .npy mesh of
the folders (triangles in meters; bodies in inches are told by their size), the example rocket with its blocks, with a
part coated, with two coatings, with turned normals and with a hole. PO, GHOST's round body and Full wave start from
nothing else, so equal shapes give equal fields.
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np


def mark(value, seen=()):
    """A short text that stands for the value, down to its last bit."""
    if isinstance(value, np.ndarray):
        if value.dtype == object:
            return mark(list(value), seen)
        return hashlib.md5(f"{value.dtype.str}{value.shape}".encode() + np.ascontiguousarray(value).tobytes()).hexdigest()
    if isinstance(value, (list, tuple)):
        return hashlib.md5(" ".join(mark(each, seen) for each in value).encode()).hexdigest()
    if isinstance(value, dict):
        return hashlib.md5(" ".join(f"{k}:{mark(v, seen)}" for k, v in sorted(value.items(), key=str)).encode()).hexdigest()
    if hasattr(value, "__dict__") and not callable(value) and id(value) not in seen:
        return mark(vars(value), (*seen, id(value)))
    return repr(value) if not hasattr(value, "__dict__") else type(value).__name__


def bodies(tree, folders):
    from GRIM_Backend.geometry.surface import read_surface_blocks
    t, block, names = read_surface_blocks(str(tree / "GRIM_Backend/po/example/rocket.exo"))
    t = np.asarray(t, float) * 0.0254
    first = block == np.unique(block)[0]
    yield "example rocket", t, {}
    yield "example rocket, normals turned", t[:, ::-1], dict(flip_normals=True)
    yield "example rocket, its nose coated as an area", t, dict(coated_area=t[first])
    yield "example rocket, two coatings", t, dict(skin=np.where(first, 2, 1))
    yield "example rocket, nose bare", t, dict(skin=np.where(first, 0, 1))
    yield "example rocket with a hole", t[7:], {}
    t = np.asarray(read_surface_blocks(str(tree / "GRIM_Backend/assembly/example/rocket.stl"))[0], float) * 0.0254
    yield "Assembly's example rocket", t, {}
    for folder in folders:
        for path in sorted(pathlib.Path(folder).glob("*.npy")):
            t = np.load(path)
            if len(t) <= 45000:
                t = t * (0.0254 if np.ptp(t.reshape(-1, 3), axis=0).max() > 15 else 1.0)
                yield f"{pathlib.Path(folder).name}/{path.stem}", t, {}


def look(tree, folders):
    tree = pathlib.Path(tree).resolve()
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.po.calculation import mesh_estimate as m
    assert str(pathlib.Path(m.__file__).resolve()).startswith(str(tree)), m.__file__
    for name, triangles, more in bodies(tree, folders):
        shape = m.MeshShape(triangles, **more)
        print(json.dumps([name, len(triangles), {k: mark(v) for k, v in vars(shape).items()}]), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "look":
        look(sys.argv[2], sys.argv[3].split(","))
        sys.exit()
    going = [subprocess.Popen([sys.executable, "-W", "ignore", __file__, "look", tree, sys.argv[3]],
                              stdout=subprocess.PIPE, text=True) for tree in sys.argv[1:3]]
    wrong = count = triangles = 0
    for a, b in zip(*(each.stdout for each in going), strict=True):
        (name, size, old), (other, _, new) = json.loads(a), json.loads(b)
        assert name == other, (name, other)
        differ = [k for k in old if k in new and old[k] != new[k]]
        only = sorted(set(old) ^ set(new))
        count, triangles, wrong = count + 1, triangles + size, wrong + bool(differ)
        if differ or count == 1:
            print(f"{name}: {len(old)} values in the old one; different: {differ or 'none'}; in one only: {only}", flush=True)
    assert all(each.wait() == 0 for each in going)
    print(f"{count} meshes with {triangles:,} triangles: " + (f"=== {wrong} WRONG" if wrong else "all values the same to the last bit"))
