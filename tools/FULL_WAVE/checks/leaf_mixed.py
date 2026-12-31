"""Change the arithmetic in the pivot calculation, keeping the stored precision."""
from argparse import ArgumentParser
from unittest.mock import patch
from fullwave.reciprocal import _eliminate
from .leaf_order import run


def high(d,c,piv,cancel):
    block = d.astype(complex,order='F')
    t = _eliminate(block,c,piv,cancel)
    d[:] = block
    return t.astype(d.dtype,order='F') if t is not None else None


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('path')
    args = parser.parse_args()
    with patch('fullwave.reciprocal._eliminate',high):
        run(args.path,['natural','local'],256,256)
