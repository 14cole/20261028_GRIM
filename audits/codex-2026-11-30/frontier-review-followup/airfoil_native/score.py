"""Compare literal complex fields without scaling, registration or interpolation."""
import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
ANGLES = np.arange(-90, 90)
POLS = ('TE', 'TM')


def fields(path):
    with np.load(path, allow_pickle=False) as data:
        if path.suffix == '.grim':
            np.testing.assert_array_equal(data['azimuths'], ANGLES)
            np.testing.assert_array_equal(data['polarizations'], ['VV', 'HH'])
            result = {pol: data['rcs_complex'][:, 0, 0, i] for i, pol in enumerate(POLS)}
        else:
            key = next(key for key in ('angles', 'angles_deg') if key in data)
            np.testing.assert_array_equal(data[key], ANGLES)
            result = {pol: data[pol] for pol in POLS}
    assert all(v.shape == (180,) and np.iscomplexobj(v) and np.isfinite(v).all()
               for v in result.values())
    return result


def score(candidate, reference):
    row = {}
    for pol in POLS:
        diff = abs(candidate[pol] - reference[pol])
        pos = np.argmax(diff)
        peak = max(abs(reference[pol]))
        row[pol] = {
            'max_normalized': float(diff[pos] / peak),
            'peak_reference': float(peak),
            'max_difference_angle_deg': int(ANGLES[pos]),
        }
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fem-results', type=Path)
    args = parser.parse_args()
    rows = {}
    for freq in (5, 15):
        release = fields(ROOT / f'release/airfoil{freq}.grim')
        for path in sorted((ROOT / 'results').glob(f'{freq}-*.npz')):
            native = fields(path)
            fem_rows = {}
            if args.fem_results:
                for fem in sorted(args.fem_results.glob(f'airfoil{freq}-*.npz')):
                    fem_rows[fem.stem] = score(fields(fem), native)
            rows[path.stem] = {
                'release_minus_refined': score(release, native),
                'refined_minus_release': score(native, release),
                'fem_minus_refined': fem_rows,
            }
    (ROOT / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n')


if __name__ == '__main__':
    main()
