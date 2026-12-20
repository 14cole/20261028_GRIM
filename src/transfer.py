"""Held-out asymmetric material / mesh checks."""
import json, sys
import model, scenes, probe, locate
from audit import grid

def geometry(b,name,n):
    if name=='dual':
        g=scenes.geometry(b,'grain',n)
        g['title']=name
        for d in g['dielectrics']:d[1:]=d[3:]+d[1:3]
        return g
    if name not in ('loss','hot'):return scenes.geometry(b,name,n)
    g=scenes.geometry(b,'grain',n)
    g['title']=name
    g['dielectrics'][1][1:3]=['50','-0.4'] if name=='loss' else ['200','-1.3']
    for i,loop in enumerate(g['segments']):
        for p in loop['point_pairs']:
            for j in ('1','2'):
                x,y=p['x'+j],p['y'+j]
                p['x'+j]=x+.23*y-i*.031
                p['y'+j]=1.1*y-.08*x+i*.021
    return g
model.geometry=geometry
model.spec.update(dual=(736,1.13,1),loss=(512,1.28,1),hot=(608,.92,1),shell=(432,1.37,1))
if __name__=='__main__':
    case,mode=sys.argv[1:]
    if mode=='locate':
        x=locate.get(case)
        assert len(x['roots'])==2
        with open('raw/'+case+'-points.json','x') as f:json.dump(x,f,indent=1)
    else:
        probe.experiment(model.spec[case][0],case,*grid(case),mode)
