"""Write the single-contour PEC fixture used to test the low-CPU crossover."""
import argparse
from pathlib import Path

import numpy as np


def write_comb(panels, destination):
    widths = [.012, .018, .014, .016, .019, .013, .022]
    gaps = [.007, .009, .006, .012, .008, .011]
    tips = [.347, .422, .391, .468, .354, .449, .373]
    left = np.cumsum([0.] + [width + gap for width, gap in zip(widths, gaps)])
    right = left + widths
    spine = .038

    vertices = [(0., 0.), (right[-1], 0.)]
    for i in reversed(range(len(tips))):
        vertices.extend([(right[i], tips[i]), (left[i], tips[i])])
        if i:
            vertices.extend([(left[i], spine), (right[i - 1], spine)])
    vertices.append(vertices[0])
    points = np.asarray(vertices[::-1])
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    ideal = panels * lengths / sum(lengths)
    divisions = np.floor(ideal).astype(int)
    if min(divisions) < 1:
        raise ValueError("Too few panels to assign at least one to each segment")
    remainder = panels - sum(divisions)
    divisions[np.argsort(ideal - divisions)[::-1][:remainder]] += 1

    lines = ['Title: asymmetric seven-tine conducting comb']
    for i, count in enumerate(divisions):
        coords = ' '.join(format(x, '.12g') for x in [*points[i], *points[i + 1]])
        lines.extend([f'Segment: edge{i} 2', f'properties: 2 {count} 0 0 0', coords, ''])
    lines.extend(['IBCS_Resistances:', '', 'Dielectrics:', ''])
    destination.write_text('\n'.join(lines))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panels', type=int)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    write_comb(args.panels, args.destination)
