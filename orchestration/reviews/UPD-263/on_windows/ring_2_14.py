"""ring_at_joint.py with a ring of 2.14 mm, on a runner that gives only the checkout."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, '-W', 'ignore', os.path.join(here, '..', 'ring_at_joint.py'), sys.argv[1], 'T=2.14'], env=dict(os.environ, OPENBLAS_NUM_THREADS='1')))
