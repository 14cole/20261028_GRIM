"""All frequencies of a look at once in the PO solver: time and bytes on a finned rocket and a box. po_batch.py BODY LOOKS BOUNCES..."""
import importlib.util, os, sys, tempfile, time
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST')); here = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(here, '..', '..', 'reviews', 'UPD-093'))
from tests.test_assembly_features import write_stl, box
from ghost_backend.assembly import mesh_estimate as m
text = open(m.__file__).read()
old = """            for column, wavenumber in enumerate(k):
                _stop_if(cancel_check)
                returned = weight * _phase_integral(*(wavenumber * path.T))
"""
new = """            at_once = coated is None and 1 < len(k) <= 64 and len(k) * (len(pieces) + len(edges)) <= _CAP
            _COUNT[at_once] += 1
            if at_once:
                _stop_if(cancel_check)
                returned = weight * _phase_integral(*(k[None, :, None] * path.T[:, None, :]))
                scale = np.array([-1j * v / (2.0 * math.pi) for v in k])
                field[row, :, :2] = (scale * np.sum(returned, axis=1))[:, None]
                phase = (np.exp(1j * k[:, None] * edge_path)
                         * np.sinc(k[:, None] * slant * self._edge_length[edges] / math.pi))
                field[row] += (strength @ phase[..., None])[..., 0] / (2.0 * math.pi)
            for column, wavenumber in enumerate([] if at_once else k):
                _stop_if(cancel_check)
                returned = weight * _phase_integral(*(wavenumber * path.T))
"""
assert text.count(old) == 1
name = m.__name__ + '_batched'; spec = importlib.util.spec_from_loader(name, None); b = importlib.util.module_from_spec(spec); b.__file__ = m.__file__; b.__package__ = m.__package__; b._COUNT = [0, 0]; b._CAP = int(float(os.environ.get('CAP', 65536))); sys.modules[name] = b
exec(compile(text.replace(old, new), m.__file__ + ' (batched)', 'exec'), b.__dict__)
one, two = m.MeshBody._some, b.MeshBody._some
d = Path(tempfile.mkdtemp()); body, looks = sys.argv[1], int(sys.argv[2])
if body == 'box': tri = np.asarray(box(), float)
else:
    from rocket import rocket
    tri = np.concatenate(list(rocket(float(body)).values()))
write_stl(d/'b.stl', tri)


def solve(way, bounces, f, out, looks=looks):
    m.MeshBody._some = way; t = time.perf_counter()
    m.estimate_body_from_mesh(str(d/'b.stl'), units='meters', frequencies_ghz=tuple(f), azimuths_deg=tuple(np.arange(looks)*360/looks), elevations_deg=(10.,), output_grim=str(d/out), **({} if bounces == 'auto' else dict(bounces=int(bounces))))
    return time.perf_counter() - t


f = np.linspace(2, 6, 17); [solve(w, 1, f, 'w.grim', 3) for w in (one, two)]
for bounces in sys.argv[3:]:
    b._COUNT[:] = [0, 0]; times = {0: [], 1: []}; order = (0, 1, 1, 0)
    for w in order: times[w].append(solve((one, two)[w], bounces, f, f'{w}.grim'))
    with np.load(d/'0.grim', allow_pickle=False) as p, np.load(d/'1.grim', allow_pickle=False) as q: same = [k for k in p.files if p[k].tobytes() != q[k].tobytes()]
    print(f'{body} ({len(tri)} triangles), {looks} looks, 17 frequencies, bounces {bounces}: now {np.median(times[0]):.2f} s, at once {np.median(times[1]):.2f} s = {np.median(times[0])/np.median(times[1]):.2f} times as fast | arrays that differ: {same or "none"} | looks done one by one, at once: {b._COUNT}', flush=True)
