"""Run the same geometric checks on the supplied fixtures and scaled rocket."""
from pathlib import Path
import json
import numpy as np

from fullwave.files import read_surface_blocks
from fullwave.native import project
from fullwave.remesh import _quality
from fullwave.symmetry import detect, symmetric_mesh, Symmetry
from fullwave.topology import index, prepare_pec, contacts, orient, norm, signed_volume


def study(name, h):
    path = Path('scratch/fixtures')/(name+'.stl')
    if name=='rocket':
        path = Path('../../GRIM_Backend/assembly/example/rocket.stl')
    t = read_surface_blocks(path)[0]
    if name=='rocket':
        t *= .0254*100/60
    data = dict(name=name, triangles=len(t), h=h)
    sheet = name in ('open_square_plate', 'can_without_lid')
    if name=='can_in_millimeters':
        t *= .001
        data['units'] = 'mm'
    try:
        m = index(t) if sheet else prepare_pec(t)
        if sheet:
            orient(m, allow_open=True)
        s = Symmetry(np.zeros(3)) if sheet else detect(m)
        v = symmetric_mesh(m, s, h)
        orient(v, allow_open=sheet)
        d = v.triangles.mean(1)
        deviation = norm(project(m.triangles, d)[0]-d)
        quality = _quality(*v.triangles.transpose(1, 0, 2))*np.sqrt(3)
        data.update(sectors=s.order, symmetry_error_m=s.error, notes=m.notes,
                    new_faces=len(v.faces), intersections=len(contacts(v)),
                    maximum_centroid_deviation_m=float(deviation.max()),
                    minimum_quality=float(quality.min()), median_quality=float(np.median(quality)))
        if not sheet:
            data.update(volume=float(signed_volume(m.triangles)),
                        meshed_volume=float(signed_volume(v.triangles)))
    except ValueError as exc:
        data['refusal'] = str(exc)
    return data


if __name__=='__main__':
    for file in sorted(Path('scratch/fixtures').glob('*.stl')):
        print(json.dumps(study(file.stem, .035)), flush=True)
    for spacing in [.04, .022, .0165]:
        print(json.dumps(study('rocket', spacing)), flush=True)
