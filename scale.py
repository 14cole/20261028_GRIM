"""One larger forced H-matrix pair and a fresh direct dense audit per family. Not a timing score."""
from pathlib import Path
import sys,json
import run,trial
from transfer import heldout
from shapes import geometry
def large(key):
    label=key[5:]
    if label=='loose':
        s,path,u=geometry(trial.G,label)
        for seg in s['segments']:
            seg['properties'][1]=str(round(int(seg['properties'][1])*5.55))
        return s,path,u,3.8,1
    s,path,u,f,p=heldout('fresh'+label)
    for seg in s['segments']:
        seg['properties'][1]=str(2*int(seg['properties'][1]))
    return s,path,u,2*f,p
if __name__=='__main__':
    trial.specimen=large
    run.main()
