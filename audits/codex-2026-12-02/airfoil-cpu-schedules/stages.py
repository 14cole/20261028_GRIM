"""Read stage elapsed seconds and actual thread counts per frequency from local exports."""
import json
from pathlib import Path
import sys

import numpy as np


def main(root):
    out = {}
    for p in sorted(root.glob('*/result.grim')):
        with np.load(p, allow_pickle=False) as archive:
            meta = json.loads(str(archive['solver_metadata_json']))['metadata']
        frequencies = {}
        for freq in meta['frequency_metadata']:
            row = freq['metadata']
            blas = row['linear_algebra_execution']
            frequencies[freq['frequency_ghz']] = dict(
                assembly_threads=row['execution_threads']['assembly'],
                blas_requested=sorted({b['requested_threads'] for b in blas}),
                blas_pool_counts=sorted({pool['num_threads'] for b in blas for pool in b['pools']}),
                execution_seconds=row['execution_wall_seconds'],
                stages_seconds=row['runtime_profile']['stage_seconds'])
        out[p.parent.name] = frequencies
    return out


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), indent=2))
