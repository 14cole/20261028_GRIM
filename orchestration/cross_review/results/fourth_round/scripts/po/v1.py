"""Small fins (canards, struts) with a half-round front and a rear cut square or half-round: VV and HH, old and new, against GHOST's 2-D solver; looks 0-180 deg within 20 dB of the peak."""
from lib import *
src=open('s5.py').read(); exec(src[src.index('def section'):src.index('if __name__')])
ang=np.arange(0,181,2.); L=looks2(ang); tot={}
for chord,t in ((1.5,.125),(2,.125),(3,.125),(3,.25),(4,.25),(6,.25)):
    for g in (1.5,3.,6.):
        ex=exact2(orient(section(chord,t,24)),g,ang); some=ex>ex.max(0)-20; row=[]
        for n in (4,12):
            m=extruded(orient(section(chord,t,n))); o,w=(db(field(m,L,g,r)[:,0,:2],2.) for r in (False,True))
            for k,p in ((0,'VV'),(1,'HH')):
                a,b=((v-ex)[some[:,k],k] for v in (o,w)); row.append(f'{n} steps {p} old {a.mean():+.1f} {100*np.mean(np.abs(a)<=3):.0f}% new {b.mean():+.1f} {100*np.mean(np.abs(b)<=3):.0f}%'); 
                for lab,x in (('old',a),('new',b)): tot.setdefault((round(chord*g/11.8,1)<1,n,p,lab),[]).append(np.abs(x)<=3)
        print(f'{chord}x{t} in {g:g} GHz, chord {chord*g/11.80285:.2f} wavelengths: '+' | '.join(row),flush=True)
for k in sorted(tot): print('chord below 1 wavelength' if k[0] else 'chord from 1 wavelength on',k[1:],f'{100*np.concatenate(tot[k]).mean():.0f}% within 3 dB')
