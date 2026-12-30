"""Compare axial air-cap measurements to the original metal profile, under the predeclared gates."""
from mirror import fit
from audit import read, db, dbsm
from radial import sphere
import csv,sys


if __name__=='__main__':
    cols=['index','nodes','x','facets','q','re','im','residual','vs_previous_dB','vs_smooth_dB',
          'vs_previous_pct','accepted','GHOST_vs_fit_dB','GHOST_vs_fit_pct','fit_dBsm']
    existing=set()
    stream=sys.stdout
    if '--append' in sys.argv:
        with open('facets.csv') as handle:
            existing={int(row['index']) for row in csv.DictReader(handle) if row['q']=='3'}
        stream=open('facets.csv','a')
    out=csv.DictWriter(stream,fieldnames=cols,lineterminator='\n')
    if not existing:
        out.writeheader()
    cache={}
    for index,rec in enumerate(read(),1):
        j=rec['job']
        if index in existing or j['family']!='band' or 'error' in rec:
            continue
        x,n,f=j['x'],j['nodes'],j.get('facets',1)
        z=complex(*rec['VV'][0][1:])
        last=None
        for q in (1,2,3):
            key=(x,n,f,q)
            if key not in cache:
                cache[key]=fit(x,n,q,facets=f)
            v,resid=cache[key]
            accepted=q==3 and abs(db(v,last))<.1 and resid<.03
            out.writerow(dict(index=index,nodes=n,x=x,facets=f,q=q,re=v.real,im=v.imag,
                              residual=resid,vs_previous_dB=db(v,last) if last else None,
                              vs_smooth_dB=db(v,sphere(x)),vs_previous_pct=100*abs(v/last-1) if last else None,
                              accepted=accepted,GHOST_vs_fit_dB=db(z,v) if accepted else None,
                              GHOST_vs_fit_pct=100*abs(z/v-1) if accepted else None,fit_dBsm=dbsm(v)))
            last=v
