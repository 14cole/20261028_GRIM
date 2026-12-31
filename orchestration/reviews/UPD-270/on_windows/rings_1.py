"""GHOST against the exact solution for ring-shaped gaps, on a runner that gives only the checkout."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../UPD-264/on_windows'))
from start import run
run(*[('../UPD-270/ring_gaps.py', f'ONLY={only}', f'GHZ={ghz}') for only, ghz in (('0,1,2', '10'), ('3,4,5', '10'), ('6,7,8', '10'), ('9,10,11', '10'))])
