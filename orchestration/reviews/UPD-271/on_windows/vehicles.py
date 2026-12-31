"""Sets of vehicles from UPD-268 on a runner that gives this script only the checkout: missiles with one large wing, and rockets with a few large fins."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'UPD-264', 'on_windows'))
from start import run
run(('../UPD-268/cruise_missiles.py', '1', '20'), ('../UPD-268/cruise_missiles.py', '4', '20', 'SHAKEN=0.3'), ('../UPD-268/cruise_missiles.py', '7', '30', 'PODS=3'), ('../UPD-268/cruise_missiles.py', '9', '20', 'CHORD=.4,.8', 'flat', 'WIDE=4,10', 'PODS=2'),
    ('../UPD-268/cruise_missiles.py', '3', '30', 'PODS=2'), ('../UPD-268/odd_fins.py', '3', '30', 'SIDES=48', 'ROWS=60', 'MOST=7'), ('../UPD-268/odd_fins.py', '4', '20', 'SIDES=48', 'ROWS=60'), at_once=3)
