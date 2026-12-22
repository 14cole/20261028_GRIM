"""Projection and fallback trials. Each arm gets a fresh process with the same seed."""
import sys,os
sys.path.insert(0,'study71')
from run_audit import check,arms
def trial(k,names,seed=0,folder='probe',mode='proj'):
    arms.update({a:a for a in names})
    check(folder+str(seed),k,names,mode,seed)
if __name__=='__main__':
    for k in sys.argv[1:]:
        trial(k,['refined','onlytail','onlycross','middle'])
