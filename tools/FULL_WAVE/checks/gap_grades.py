"""Sensitivity of a narrow air gap to the local chord sag budget."""
from argparse import ArgumentParser
from unittest.mock import patch
from fullwave import proximity
from .gaps import run


def grade(sag,threads=1):
    discover = proximity.discover
    def override(*args,**kwargs):
        kwargs['sag'] = sag
        return discover(*args,**kwargs)
    with patch.object(proximity,'discover',override):
        run('pec',.25,False,96,dict(threads=threads),'ico',False)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('sag',type=float)
    p.add_argument('--threads',type=int,default=1)
    grade(**vars(p.parse_args()))
