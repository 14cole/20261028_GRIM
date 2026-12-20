"""Ablate the internal fit budget. No change to validation, correction or acceptance."""
import numpy as np
def multiplier(name,target,a,b,columns):
    form=target.oracle.layout['polarization']
    assert form in ('TM','TE')
    if name=='inner':return 1.
    if name=='allhalf':return .5
    if name=='tmhalf':return .5 if form=='TM' else 1.
    if name=='tmquarter':return .25 if form=='TM' else 1.
    raise ValueError(name)
