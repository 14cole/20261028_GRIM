"""Two procedural closed-PEC polygon fixtures with an exact common perimeter in wavelengths."""
from pathlib import Path

import numpy as np


def vertices(name):
    if name == 'pentagon':
        # Clockwise and equivalent to Claude's public 969d6af fixture.
        return np.array([[-.16,-.05],[-.10,.06],[.09,.07],[.18,0.],[.12,-.07]])
    widths = [.012, .018, .014, .016, .019, .013, .022]
    gaps = [.007, .009, .006, .012, .008, .011]
    tips = [.347, .422, .391, .468, .354, .449, .373]
    start = np.cumsum([0.] + [w + g for w, g in zip(widths, gaps)])
    end = start + widths
    points = [(0., 0.), (end[-1], 0.)]
    for i in reversed(range(len(tips))):
        points.extend([(end[i], tips[i]), (start[i], tips[i])])
        if i:
            points.extend([(start[i], .038), (end[i-1], .038)])
    return np.array(points[::-1])


def write(path, name, ppw, panels=6000):
    points = vertices(name)
    starts, ends = points, np.roll(points, -1, axis=0)
    lengths = np.linalg.norm(ends - starts, axis=1)
    wavelength = 299792458.0 / 12e9
    scale = panels*wavelength / (ppw*sum(lengths))
    exact = panels*lengths/sum(lengths)
    counts = np.floor(exact).astype(int)
    counts[np.argsort(-(exact-counts), kind='stable')[:panels-int(sum(counts))]] += 1
    assert all(counts > 0) and sum(counts) == panels
    assert sum(starts[:,0]*ends[:,1] - ends[:,0]*starts[:,1]) < 0.
    lines = ['Title: matched 12 GHz '+name]
    for i, (a, b, n) in enumerate(zip(starts*scale, ends*scale, counts)):
        lines.extend([f'Segment: boundary{i} 2', f'properties: 2 {n} 0 0 0',
                      ' '.join(format(value, '.17g') for value in [*a, *b])])
    Path(path).write_text('\n'.join(lines+['IBCS_Resistances:', '', 'Dielectrics:','']))
    local_ppw = wavelength*counts/(scale*lengths)
    summary = dict(panels=panels, perimeter_wavelengths=float(sum(lengths)*scale/wavelength),
                   mean_ppw=float(panels*wavelength/(sum(lengths)*scale)), min_ppw=float(min(local_ppw)),
                   max_ppw=float(max(local_ppw)), bbox_wavelengths=(np.ptp(points,axis=0)*scale/wavelength).tolist())
    if name == 'comb':
        summary.update(min_mouth_mm=.006*scale*1000, min_mouth_wavelengths=.006*scale/wavelength,
                       min_mouth_in_mean_panels=.006*scale*ppw/wavelength)
    return summary
