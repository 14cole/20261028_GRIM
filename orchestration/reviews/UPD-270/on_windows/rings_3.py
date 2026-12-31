"""GHOST against the exact solution for ring-shaped gaps under a coating, on a runner that gives only the checkout."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../UPD-264/on_windows'))
from start import run
run(*[('../UPD-270/ring_gaps.py', f'ONLY={only}', f'GHZ={ghz}') for only, ghz in (('12,13', '10'), ('14,15', '10'), ('17', '10'), ('16', '10'))])
