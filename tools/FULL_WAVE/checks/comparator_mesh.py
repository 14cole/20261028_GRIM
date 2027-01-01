"""Check whether the revised and sharp comparator runs are interchangeable."""
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from .baseline import fixture, load, REVISED, SHARP
from .coated_suite import model
from .metrics import report
from fullwave.materials import ETA0


def build(module, triangles, ghz, z):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    shape = MeshShape(triangles)
    surface = module.skin_of(shape)
    finer = float(module.finer_for(np.array([[z / ETA0]]), 1)[0]) if z else 1.
    edge = module.Size.of(shape, float(bool(z))).side(ghz, finer)
    skin = module.even(surface, edge)
    args = dict(impedance=[0., z / ETA0]) if z else {}
    a = module.System(skin, ghz, threads=1, **args)
    metrics = dict(side_m=float(edge), dof=int(a.size), share=module._SHARE,
                   estimated_GiB=float(module._bytes(a.size, 360) / 2**30))
    fields = {**skin._asdict(), **{k: getattr(a, k) for k in
                                  ('corners', 'electric', 'magnetic', 'k')}}
    fields['local_coat'] = a.coat
    return metrics, fields


def main():
    pair = load(REVISED), load(SHARP)
    libraries = [next((Path(m.__file__).parent/'native').glob('full_wave.*' +
                 ('.dll' if sys.platform == 'win32' else '.so'))) for m in pair]
    same_lib = libraries[0].read_bytes() == libraries[1].read_bytes()
    for z in (0j, complex(*model('loaded')['blocks']['*']['impedance'])):
        for ghz in (1.5, 3., 4.):
            t = fixture('rocket', ghz)[0]
            start = perf_counter()
            (one, a), (two, b) = [build(module, t, ghz, z) for module in pair]
            changed = sorted(key for key in a if not np.array_equal(a[key], b[key]))
            report('mesh_pair', start, rev=[REVISED, SHARP], ghz=ghz, ohm=[z.real, z.imag],
                   revised=one, sharp=two, changed=changed, same_library=same_lib,
                   identical=not changed and same_lib and one == two)


if __name__ == '__main__':
    main()
