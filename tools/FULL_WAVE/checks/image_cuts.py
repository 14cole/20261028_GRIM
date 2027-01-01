"""Profile combining checked responses on compact grids."""
from argparse import ArgumentParser

from .image_trial import attempt
from .moment_cuts import CASES,run

if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=('images','allcheck'))
    run(**vars(p.parse_args()),trial=attempt)
