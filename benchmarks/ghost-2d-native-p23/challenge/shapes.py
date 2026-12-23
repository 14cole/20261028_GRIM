"""Fixed GHOST 2D breadth panel v1. No executable input from the ledger."""
from pathlib import Path

# Training member, transfer member. Case names are stable across backend experiments.
FAMILIES = {
    'pec': ('notch', 'fin'),
    'impedance': ('shield', 'lip'),
    'sheet': ('ramp', 'strips'),
    'dielectric': ('prism', 'magnet'),
    'coating': ('foil', 'backed'),
    'nested': ('offset', 'insert'),
    'multiple': ('gap', 'islands'),
    'sheet_body': ('bridge', 'loose'),
}
CASES = [name for pair in FAMILIES.values() for name in pair]
FREQ = dict(zip(CASES, (2.1, 3.8, 1.7, 2.8, 4.2, 2.7, 1.5, 1.1,
                        .33, 1.8, 1.3, .95, 1.65, 2.2, 1., 1.2)))


def geometry(root, name):
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.runs.inputs import load_geometry_snapshot
    if name == 'foil':
        obj, directory = load_geometry_snapshot(str(Path(root)/'ghost_backend/airfoil.geo'), {})
        return obj, directory, 'inches'
    if name == 'bridge':
        path = 'ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
        obj, directory = load_geometry_snapshot(str(Path(root)/path), {})
        for seg in obj['segments']:
            seg['properties'][1] = '80' if seg['seg_type'] == '1' else '40'
        return obj, directory, 'meters'
    if name not in CASES:
        raise ValueError(name)
    # Coordinates in mm converted to metres. Differing aspect ratios and offsets
    # avoid a symmetry shortcut. Closed loops clockwise, sheets oriented as written.
    outline = [(-63, -33), (-55, 40), (16, 56), (71, 15), (56, -48)]
    corner = [(-65, -51), (-65, 55), (-23, 55), (-23, 14), (6, 14),
              (6, 36), (63, 36), (72, -42)]
    inner = [(-26, -9), (-22, 22), (30, 17), (21, -25)]
    lines = ['Title: '+name]

    def add(tag, n, material, points):
        lines.extend([f'Segment: part{len(lines)} {tag}', f'properties: {tag} {n} {material}'])
        for p, q in zip(points, points[1:] + (points[:1] if tag != 1 else [])):
            lines.append(' '.join(f'{c/1000:.14g}' for c in (*p, *q)))
        lines.append('')

    if name == 'notch':
        add(2, 94, '0 0 0', corner)
    elif name == 'fin':
        add(2, 172, '0 0 0', [(-105, -4), (-103, 6), (-25, 21), (115, 0), (22, -13)])
    elif name == 'shield':
        add(2, 145, '10 0 0', outline)
    elif name == 'lip':
        add(2, 76, '11 0 0', corner)
    elif name == 'ramp':
        add(1, 312, '20 0 0', [(-151, -33), (14, 28), (84, 30)])
    elif name == 'strips':
        add(1, 175, '11 0 0', [(-81, 12), (0, 23), (64, 0)])
        add(1, 223, '10 0 0', [(-55, -11), (33, -37)])
    elif name == 'prism':
        add(3, 86, '0 1 0', outline)
    elif name == 'magnet':
        add(3, 48, '0 2 0', corner)
    elif name == 'backed':
        add(3, 49, '0 1 0', outline)
        add(4, 55, '10 1 0', inner)
    elif name == 'offset':
        add(3, 47, '0 1 0', outline)
        add(5, 44, '0 1 2', inner)
    elif name == 'insert':
        add(3, 52, '0 2 0', [(-81,-39), (-63,37), (71,49), (68,-41)])
        add(5, 62, '0 2 3', [(-31,-22), (35,29), (45,-17)])
    elif name == 'gap':
        add(3, 51, '0 1 0', [(-140,-30), (-119,63), (-1,32), (-1,-52)])
        add(3, 54, '0 2 0', [(-.8,-35), (-.8,51), (96,41), (79,-30)])
    elif name == 'islands':
        add(3, 34, '0 2 0', outline)
        add(3, 43, '0 1 0', [(-167, -7), (-118, 64), (-102, -12)])
        add(3, 38, '0 3 0', [(92, 30), (125, 72), (151, -21)])
    elif name == 'loose':
        add(3, 58, '0 1 0', outline)
        add(1, 156, '10 0 0', [(-87, 63), (23, 81), (91, 58)])
    else:
        raise ValueError(name)
    lines += ['IBCS_Resistances:', '10 constant 75 -20 0 0', '11 constant 18 12 0 0',
              '20 linear 15 3 190 24', '', 'Dielectrics:', '1 3.4 -0.08 1 0',
              '2 2.5 -0.04 1.3 -0.02', '3 9.1 -0.13 1 0', '']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))), str(root), 'meters'
