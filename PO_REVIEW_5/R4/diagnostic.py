"""Log the unfiltered upper contact bound at the vertical face before clipping."""
from unittest.mock import patch
import csv
from fixtures5 import *

class Trace(joints.Joints):
    def _narrowed(self,low,high,gap,some,points,into,normals,rise,part):
        foot=super()._narrowed(low,high,gap,some,points,into,normals,rise,part)
        z,x,y=points[some].T
        rim=(abs(x)<1.e-10)&(abs(z-top)<1.e-10)&(into[some,0]<-.99999)
        if rim.any():
            assert np.ptp(foot[rim])<1.e-10
            hits.append([self.level*1.e6,foot[rim][0]*1.e6,int(rim.sum())])
        return foot

with (HERE/'bounds.csv').open('w') as fp:
    writer=csv.writer(fp,lineterminator='\n')
    writer.writerow('case offset_um cutoff_um height_um level_um tolerance_um bound_um points rim_mm'.split())
    for case,start in STARTS.items():
        assert lower(case)==start
        for offset in sorted({start-1,start,start+1,0,1}):
            top=geometry(case,offset)[0][...,2].max()
            hits=[]
            with patch.object(m,'Joints',Trace):
                obj,e,n,rim,lift,cut,step,f,el=edge(case,offset)
            assert len(hits)==1,hits
            level,bound,count=hits[0]
            tol=.25*level
            assert -1.e-4<=bound-1000*step<=tol+1.e-4
            writer.writerow([case,offset,1000*cut,1000*step,level,tol,bound,count,rim])
