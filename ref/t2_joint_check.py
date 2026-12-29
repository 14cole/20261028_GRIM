"""Re-bracket the same targets more tightly. Direct interval-independent
traveling wave check at an actual joint perturbation, with 80 decimal digits."""
from t2_joint import *
from mpmath import mp
mp.dps=80
def high(j,q):
    t,a,b=map(mp.mpf,q)
    r,old=-1,0
    for d,e,m,l in reversed(j['layers']):
        z=mp.sqrt(m*b/(e*a))
        g=(old-z)/(old+z)
        x=mp.sqrt(m*b*e*a)*(1-1j*mp.mpf(l))*2*mp.pi*mp.mpf(F)*10**9*mp.mpf('.0254')/C*d*t
        r=(g+r)/(1+g*r)*mp.exp(-2j*x)
        old=z
    y=(1-r)/(1+r)/old+(mp.mpf('376.730313412')/j['R'] if j['R'] else 0)
    return float(20*mp.log10(abs((1-y)/(1+y))))
out=[]
for j in json.load(open('cases/t2_joint.json')):
    tic=time.process_time()
    res=certify_joint(j,eps='.004',travelling=j['name']!='joint')
    assert res and res[0]<=j['upper'] and res[1]>=j['lower']
    if j['name']=='joint':
        a,b=1.02099999,.98200001
        j['scales']=[.97335/np.sqrt(a*b),a,b]
    q=j['scales']
    score=high(j,q)
    assert abs(score-float(db(response(j,q,F))))<1e-7 and res[0]-.005<score<=res[1]
    print(j['name'],res,score,round(time.process_time()-tic,3),flush=True)
    out.append(dict(name=j['name'],scales=q,high=score,bracket=res))
Path('cases/t2_joint_check.json').write_text(json.dumps(out,indent=1))
