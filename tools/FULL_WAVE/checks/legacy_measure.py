"""Replay a historical same-mesh benchmark on its original NumPy dispatch path.

Run with the same arguments as checks.measure. This deliberately restores
the earlier processor-dependent ordering for the duration of one experiment.
"""
from .mesh_trace import order
from .measure import main


if __name__=='__main__':
    with order(False):
        main()
