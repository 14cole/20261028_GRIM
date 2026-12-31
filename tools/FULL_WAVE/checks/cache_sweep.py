"""Compare reuse of disk-backed incident fields at fixed mesh and precision."""
from argparse import ArgumentParser
from .rocket_suite import run


def trial(ghz,leaf):
    for mode in [False,True]:
        opts = dict(quality='survey',algorithm='axial',scratch_dir='scratch',
                    leaf_size=leaf,cache_waves=mode)
        run('waves-'+('on' if mode else 'off'),opts,ghz,'projected')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,nargs='+',default=[1.5,3.])
    p.add_argument('--leaf',type=int,default=512)
    trial(**vars(p.parse_args()))
