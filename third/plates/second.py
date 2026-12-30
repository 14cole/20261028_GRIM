"""Replay a second fine plate pair, and where even that control fails."""
from score import *
def study(r):
    assert r.fine is not None
    rows=[]
    t=((r.r-r.r[0])/(r.r[-1]-r.r[0]))[:,None,None]
    full,_=r.fit(r.fine)
    for plate,angle in [(-1,0)]+[(i,a) for a in (45,85) for i in (0,1,2,3)]:
        h=1
        j=np.flatnonzero(looks==angle)[0]
        d=r.d.copy()
        if plate>=0:
            u=np.zeros_like(d)
            u[plate,h,r.x==angle]=1
            z=r.fit(d)[0][h,j]
            d+=u*((10**.2-1)*z/r.fit(u)[0][h,j])
        y,rest=r.fit(d)
        delta=r.fine-d
        replaced=d.copy()
        replaced[[0,3]]=r.fine[[0,3]]
        controls=[('current',d+delta[0]),
              ('ends',replaced),
              ('linear',d+(1-t)*delta[0]+t*delta[3]),
              ('all',r.fine)]
        for name,test in controls:
            g,_=r.fit(test)
            gates=r.gate(y,g)
            for i in ((0,1) if plate<0 else (h,)):
                q=gates[i]
                ref=r.ref[i]
                peak=max(abs(ref))
                rows.append(dict(plate=plate,angle=angle,check=name,pol=channels[i],
                    residual=rest[i],fits=rest[i]<=r.meta['threshold'],mesh=q['passed'],
                    passes=q['passed'] and rest[i]<=r.meta['threshold'],
                    max_db=q['max_abs_db'],max_diff_full_pct=100*max(abs(g[i]-full[i]))/peak,
                    error_at_look_db=db(y[i,j]/ref[j]),magnitude_pct=100*abs(abs(y[i,j])-abs(ref[j]))/peak,
                    depth_db=-db(ref[j]/peak)))
    return rows
if __name__=='__main__':
    rows=study(Replay(root/'runs'/'metal_16_meters'))
    write(root/'second.csv',rows)
    for r in rows:
        if r['plate']==-1:print('{pol} {check:7} pass {passes}, gate {max_db:.7f} dB, vs actual fine {max_diff_full_pct:.5f}%'.format(**r))
    for t in (45,85):
        for method in ('current','ends','linear','all'):
            rr=[r for r in rows if r['check']==method and r['angle']==t]
            print(t,method,'detected on',','.join(str(r['plate']) for r in rr if not r['passes']) or 'none',
                 'largest residual',round(max(r['residual'] for r in rr),6))
