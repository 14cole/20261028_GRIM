"""Trial in memory only: a single larger step among steps of two or more units counts as rounding. Then r_near with the same arguments."""
import sys, inspect
import GRIM_Backend.isar.support as S
src = inspect.getsource(S._rounding_units); old = "explained &= (counts > fewest[:, None]).sum(axis=1) > 1"
assert old in src
exec(src.replace(old, "explained &= ((counts > fewest[:, None]).sum(axis=1) > 1) | (fewest >= 2.0)"), S.__dict__)
exec(open('r_near.py').read())
