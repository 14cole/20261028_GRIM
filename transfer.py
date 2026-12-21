"""Separate, geometrically warped controls for scale transfer."""
from cases import make, SPECS
from probe import ROOT
def shape(key):
    label=key[4:]
    a,path,unit,f,_,p=make(ROOT/'main/tools/GHOST',label)
    return a,path,unit,f,p
