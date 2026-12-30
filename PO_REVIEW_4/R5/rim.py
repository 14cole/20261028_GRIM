"""Which physical points on the blocked upper rim contribute to the target frequency?"""
from replay import HERE, candidate, checks, wall, patch, Combined, np, carried, csv

with (HERE/'evidence'/'rim.csv').open('w') as fp:
    writer=csv.writer(fp,lineterminator='\n')
    writer.writerow('mode list_GHz center_y_mm length_mm weight weighted_mm'.split())
    for mode,cls in [('cutoff',candidate.Changed),('combined',Combined)]:
        with patch.object(checks.m,'Joints',cls):
            for fs in ([3.4],[1.,3.4]):
                t=wall(True)
                _,edges=carried(t,np.array([220.]),28.,fs)
                z,x,y=edges.middle.T
                which=(abs(x)<1e-10)&(abs(z-.073)<1e-10)&(abs(edges.along[:,2])>.9999)
                weights=edges.share@edges.rungs[:,-1]
                for i in np.flatnonzero(which):
                    writer.writerow([mode,'/'.join(map(str,fs)),y[i]*1000,edges.length[i]*1000,
                                     weights[i],weights[i]*edges.length[i]*1000])
