"""Separate interpolation accuracy from the SVD tail. Scratch directories only."""
import sys,shutil
from pathlib import Path
sys.path.insert(0,'study71')
from build import change
def branch(name,cross,svd):
    shutil.copytree('stable',name)
    h=Path(name)/'ghost_backend/compressed/hmatrix.py'
    change(h,'svd_fraction = .05 if rescue',f'svd_fraction = {svd} if rescue')
    change(h,'fit_fraction = .5 if paired_densities else 1.',f'fit_fraction = {cross} if rescue else (.5 if paired_densities else 1.)')
if __name__=='__main__':
    branch('onlycross',.05,.05)
    branch('onlytail',.5,.005)
    branch('middle',.2,.0125)
