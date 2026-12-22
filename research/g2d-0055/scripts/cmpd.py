import numpy as np,glob,os,json
print('case                      N     base-vs-dense        trial-vs-dense      trial dB / deg max   weakest dB | wall b/t  peak b/t')
def last(p):
    try:return json.loads(open(p).read().strip().splitlines()[-1])
    except Exception:return {}
for d in sorted(glob.glob('D-*.npy')):
    k=d[2:-4];G=np.load(d);out=[]
    for arm in('base','trial'):
        p=f'F-{arm}-{k}-compressed.npy'
        if not os.path.exists(p):out.append(None);continue
        F=np.load(p);out.append((abs(F-G).max(0)/abs(G).max(0),abs(20*np.log10(abs(F)/abs(G))).max(),abs(np.angle(F/G,deg=True)).max()))
    n,s,_=k.rsplit('-',2);js=[last(f'pan-{a}-{n}:{s.removesuffix(".0")}.txt') for a in('base','trial')]
    b,t=out;weak=(20*np.log10(abs(G)/abs(G).max(0))).min()
    f=lambda o:'%.1e %.1e'%tuple(o[0]) if o else '   -        -   '
    print('%-24s %5s  %s   %s   %.1e %.1e  %5.0f | %s/%s %s/%s'%(k,js[1].get('N'),f(b),f(t),*(t[1:] if t else (0,0)),weak,*[j.get('wall') for j in js],*[j.get('peak') for j in js]))
