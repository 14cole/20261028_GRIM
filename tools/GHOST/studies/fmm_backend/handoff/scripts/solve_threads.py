"""Which threads call lu_solve during ordinary Dense and Compressed solves?"""
import sys, threading, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]) if len(sys.argv) < 2 else sys.argv[1])
import scipy.linalg as la
calls, original = collections.Counter(), la.lu_solve


def spy(*a, **k):
    calls[threading.current_thread().name] += 1
    return original(*a, **k)


la.lu_solve = spy                    # before GHOST binds it by name
import pipeline
for case in (('kite', 3.), ('airfoil', 1.5)):
    for method in ('dense', 'compressed'):
        calls.clear()
        pipeline.run(*case, method, 37)
        print(*case, method, dict(calls))
