"""Fresh overlaid processes to exercise changes of seed, concurrency, polynomial degree and geometry."""
import sys
from compare import trial,trial_case
import extension
from shapes import geometry
def specimen(key):
    if key=='fancheck':
        return extension.make('fansmall')
    s,path,u=geometry(trial.G,'ramp')
    for seg in s['segments']:
        seg['properties'][1]='380'
    return s,path,u,2.3,2

if __name__=='__main__':
    key,tag=sys.argv[1:]
    trial.specimen=specimen
    mode,idx,threads=tag.split('_')
    trial_case(key,mode,tag,int(idx),int(threads))
