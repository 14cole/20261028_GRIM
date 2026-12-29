"""Run broadside circumference experiment, lengths and amplitudes in mm."""
import csv
from ring import *

def db(a):
    return 20*np.log10(abs(a))

def saddle(radius,width,er,mr):
    s=groove(K,0.,er,mr,width,N=160)[-1].diagonal()[::-1]
    return -1j*np.sqrt(radius/(4*np.pi*K))*np.exp(-2j*K*radius+1j*np.pi/4)*s

def main():
    rows=[]
    for material,(er,mr) in LAYERS.items():
        vals={}
        for coupled in [False,True]:
            for n,q in [(40,64),(80,96)]:
                a,w=sp.roots_legendre(q)
                phi=np.pi/4*(a+1)
                def value(t):
                    k=K if coupled else K*np.cos(t)
                    t=np.rad2deg(t) if coupled else 0.
                    return groove(k,t,er,mr,6.,N=n)[-1].diagonal()[::-1]
                f=np.array([value(t) for t in phi])
                for radius in [12.,30.,60.,120.]:
                    vals[coupled,n,radius]=(-1j*radius/4)*(w*np.exp(-2j*K*radius*np.cos(phi)))@f
        for radius in [12.,30.,60.,120.]:
            args=(radius,6.,er,mr)
            r10,r20,r40=[ring(*args,N=n).diagonal() for n in (10,20,40)]
            r40b=ring(*args,N=40,T=18,Q=16,extra=16,imag=.5).diagonal()
            a=saddle(*args)
            for z,pol in enumerate(['TM','TE']):
                r=r40b[z]
                b=vals[False,80,radius][z]
                c=vals[True,80,radius][z]
                rows.append(dict(material=material,pol=pol,radius=radius,ring_re=r.real,ring_im=r.imag,
                    approx_re=b.real,approx_im=b.imag,coupled_re=c.real,coupled_im=c.imag,
                    approx_db=db(b/r),coupled_db=db(c/r),saddle_db=db(a[z]/r),
                    saddle_phase=np.angle(a[z]/r,deg=True),
                    change10to20=db(r10[z]/r20[z]),change20to40=db(r20[z]/r40[z]),
                    tail_change_db=db(r40[z]/r40b[z]),line_refine_db=db(vals[False,40,radius][z]/b),
                    coupled_refine_db=db(vals[True,40,radius][z]/c)))
                print(material,radius,pol,*(round(rows[-1][k],4) for k in list(rows[-1])[9:]),flush=True)
    for r in rows:
        peak=max(abs(complex(a['ring_re'],a['ring_im'])) for a in rows if a['pol']==r['pol'] and a['material']==r['material'])
        ref=complex(r['ring_re'],r['ring_im'])
        r['relative_db']=db(ref/peak)
        for key in ['approx','coupled']:
            r[key+'_error_pct']=100.*abs(complex(r[key+'_re'],r[key+'_im'])-ref)/peak
    with open('rings.csv','w') as fh:
        out=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

if __name__=='__main__':
    main()
