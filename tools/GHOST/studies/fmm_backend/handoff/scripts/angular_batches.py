"""Field error of GHOST's Dense solve on the coated airfoil, by angular compression and batch size.

    python angular_batches.py [--batch 64] [--compression auto]      # 3 GHz, 361 angles, about 1 minute

The reference is the HH solution of a scaled LU with two exact refinement steps
on the same mesh, for the study's angles (evidence/fields/airfoil-3-361--refined-TM.npz).
"""
import argparse
from pathlib import Path
import sys

import numpy as np

here = Path(__file__).resolve()
sys.path.insert(0, str(here.parents[2]))
import pipeline

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--batch', type=int, default=64); p.add_argument('--compression', default='auto')
p.add_argument('--method', default='dense')
o = p.parse_args()
reference = np.load(here.parents[1]/'evidence/fields/airfoil-3-361--refined-TM.npz')['fields']
report, fields = pipeline.run('airfoil', 3., o.method, 361, batch=o.batch, compression=o.compression)
error = abs(np.asarray(fields)[:, 1]-reference).max()/abs(reference).max()
print('{}, angular compression {}, batches of {}: HH field error {:.1e}, gate {}'.format(
    o.method, o.compression, o.batch, error, report['gate']))
