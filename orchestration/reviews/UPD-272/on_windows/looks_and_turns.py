"""UPD-272 on a runner that gives this script only the checkout: looks in the plane of a level wing on random vehicles, and random rockets turned about their axis together with the radar."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'UPD-264', 'on_windows'))
from start import run
run(('../PO_level_looks/level_looks.py', '1', '24'), ('../PO_level_looks/level_looks.py', '4', '30'), ('../../cross_review/results/po_codex/scripts/turned_joints.py', '1', '16'),
    ('../../cross_review/results/po_codex/scripts/turned_joints.py', '2', '16'), at_once=2)
