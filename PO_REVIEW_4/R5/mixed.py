"""A single-frequency calculation can mix a rung that reaches the step with one that falls short."""
from replay import HERE, candidate, checks, wall, patch, Combined, np, carried, csv, db
from fields import boxes

az=np.arange(0.,360.,5.)
with (HERE/'evidence'/'mixed.csv').open('w') as fp:
    rows=csv.writer(fp,lineterminator='\n')
    rows.writerow('case triangles GHz az_deg el_deg pol base_dBsm combined_dBsm delta_dB depth_dB'.split())
    for blocked in (False,True):
        t=boxes(200,170,110,60,8.,60.,0.,False)
        if blocked: t=np.concatenate((t,wall(True)[-12:]))
        for el in [8.,28.,50.]:
            values=[]
            for cls in [candidate.Changed,Combined]:
                with patch.object(checks.m,'Joints',cls):
                    values.append(db(carried(t,az,el,[4.])[0][:,0]))
            a,b=values
            for (i,k),v in np.ndenumerate(a):
                rows.writerow(['blocked' if blocked else 'clear',len(t),4.,az[i],el,('VV','HH')[k],
                               v,b[i,k],b[i,k]-v,a[:,k].max()-v])
            print('mixed',blocked,el,abs(a-b).max(),flush=True)
