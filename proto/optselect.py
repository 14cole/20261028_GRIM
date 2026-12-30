"""Independent PEC grid selector. See proto/optimization.md for the supported request format."""
import argparse, itertools, json, math, sys
from pathlib import Path
from decimal import Decimal
from functools import lru_cache
from mpmath import iv
from p2_joint import certificate
iv.dps=44
I=iv.mpf
FIELDS={'name','objective','target_db','keep','ohm_sq','layers','GHz','degrees','polarizations','shared_percent'}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def scalar(x):
    require(type(x) in (int,float) and math.isfinite(x),f'Expected finite number, received {x!r}')
    return float(x)

def axis(x):
    if not isinstance(x,list):
        require(scalar(x)>0,'Nonpositive design parameter')
        return [float(x)]
    require(len(x)==3,'Axis must be [min,max,step]')
    for v in x:scalar(v)
    a,b,s=map(lambda v:Decimal(str(v)),x)
    require(0<a<=b and s>0,'Invalid bounds or step')
    n=int((b-a)//s)+1
    require(n<=250000,'Axis too large for this prototype')
    values=[float(a+s*k) for k in range(n)]
    require(len(set(values))==n,'Step below representable resolution')
    return values

def prepare(p):
    if 'peak_limit_db' in p:
        scalar(p['peak_limit_db'])
        require(p.get('objective')=='mean_db','A separate peak limit requires a mean objective')
    require(set(p)-{'peak_limit_db'}==FIELDS,'Missing or unsupported fields: '+str((set(p)-{'peak_limit_db'})^FIELDS))
    require(isinstance(p['name'],str) and p['name'].strip(),'Request must be named')
    require(type(p['keep']) is int and p['keep']>0,'keep must be a positive integer')
    scalar(p['target_db'])
    require(p['objective'] in ('peak','mean_db'),'Unknown objective')
    for key in ('layers','GHz','degrees','polarizations','shared_percent'):
        require(isinstance(p[key],list) and p[key],key+' must be a nonempty array')
    for key in ('GHz','degrees','polarizations'):
        require(len(set(p[key]))==len(p[key]),'Duplicate operating point in '+key)
    require(all(scalar(f)>0 for f in p['GHz']),'Nonpositive frequency')
    require(all(0<=scalar(t)<90 for t in p['degrees']),'Invalid angle')
    require(set(p['polarizations'])<={'te','tm'},'Unsupported polarization')
    tol=[scalar(t)/100 for t in p['shared_percent']]
    require(len(tol)==3 and all(0<=t<1 for t in tol),'Expected [thickness,epsilon,mu] percentages in [0,100)')
    axes=[axis(p['ohm_sq'])]
    for obj in p['layers']:
        require(set(obj)=={'inches','eps','mu','loss_tangent'},'Unexpected layer fields')
        require(scalar(obj['eps'])>0 and scalar(obj['mu'])>0 and scalar(obj['loss_tangent'])>=0,'Passive positive bulk layers required')
        axes.append(axis(obj['inches']))
    require(math.prod(map(len,axes))<=250000,'Grid too large for this prototype')
    lossless=all(l['loss_tangent']==0 for l in p['layers'])
    if not lossless or any(tol[1:]):
        require(p['degrees']==[0] and any(tol) and p['objective']=='peak',
                'Loss or electric/magnetic tolerances need a normal-incidence shared tolerance peak request')
    if p['objective']=='mean_db':require(not any(tol),'Mean is supported at nominal only')
    return axes,tol,lossless and not any(tol[1:])

@lru_cache(maxsize=32768)
def poles_and_endpoints(layers,frequency,angle,pol,tol):
    # Every short yields 0 dB despite the shunt sheet. Between shorts the
    # susceptance is monotone. This holds for propagating real lines at a
    # fixed incidence angle as the common thickness scale changes.
    th=I(angle)*iv.pi/180
    s2=iv.sin(th)**2
    ct=iv.cos(th)
    air=1/ct if pol=='te' else ct
    lines=[]
    for d,e,m in reversed(layers):
        x=I(e)*I(m)-s2
        require(x.a>0,'Evanescent or cutoff layer unsupported')
        q=iv.sqrt(x)
        z=(I(m)/q if pol=='te' else q/I(e))/air
        phi=2*iv.pi*I(frequency)*10**9*I('.0254')*I(d)*q/299792458
        lines.append((z,phi))
    def fields(scale):
        u,v=I(0),I(1)
        for z,phi in lines:
            a,b=iv.cos(phi*scale),iv.sin(phi*scale)
            u,v=a*u+b*z*v,a*v-b*u/z
        return u,v
    left=(1-I(tol)).a;right=(1+I(tol)).b
    L,H=fields(left),fields(right)
    if tol:
        todo=[(left,right,L[0],H[0])]
        for _ in range(4096):
            if not todo:break
            lo,hi,a,b=todo.pop()
            if (a*b).b<0:return air,(),True
            # Same signs at two endpoints could hide an even number of zeros.
            q=fields(I([lo,hi]))[0]
            if q.a>0 or q.b<0:continue
            mid=((lo+hi)/2).a
            if mid==lo or mid==hi:return air,(),False
            v=fields(mid)[0]
            todo.extend([(lo,mid,a,v),(mid,hi,v,b)])
        if todo:return air,(),False
    return air,(L,H) if tol else (L,),False

def simple_score(p,design,t):
    layers=tuple((d,l['eps'],l['mu']) for d,l in zip(design[1:],p['layers']))
    scores=[]
    for f,angle,pol in itertools.product(p['GHz'],p['degrees'],p['polarizations']):
        air,ends,short=poles_and_endpoints(layers,f,angle,pol,t)
        if short:return (0.,0.)
        if not ends:return (-math.inf,0.)
        g=I(['376.73031','376.73032'])*air/I(design[0])
        for u,v in ends:
            power=((1-g)**2*u**2+v**2)/((1+g)**2*u**2+v**2)
            scores.append(10*iv.log10(power))
    if p['objective']=='peak':
        lo=max(s.a for s in scores);hi=max(s.b for s in scores)
    else:
        result=sum(scores,I(0))/len(scores)
        lo,hi=result.a,result.b
    return math.nextafter(float(lo),-math.inf),min(0.,math.nextafter(float(hi),math.inf))

def score(p,design,settings,cap):
    _,tol,simple=settings
    if simple:return simple_score(p,design,tol[0])
    q=dict(R=design[0],GHz=p['GHz'],tol=tol,layers=[
        [d,l['eps'],l['mu'],l['loss_tangent']] for d,l in zip(design[1:],p['layers'])])
    bracket=certificate(q,cap=cap)
    return tuple(bracket[:2]) if bracket else (-math.inf,0.)

def decision(lo,hi,limit):
    return 'pass' if hi<=limit else 'fail' if lo>limit else 'unresolved'

def rank(rows,keep,limit,eligibility=None):
    """Minimize the objective among designs satisfying any hard constraint.

    The kth guaranteed eligible upper bound limits the possible top k.
    An unresolved candidate can block a proof, but cannot exclude another.
    """
    require(bool(rows),'Empty candidate population')
    require(len(set(tuple(x) for x,_,_ in rows))==len(rows),'Duplicate design')
    if eligibility is None:
        eligibility=['pass']*len(rows)
    require(len(eligibility)==len(rows) and set(eligibility)<={'pass','fail','unresolved'},
            'Malformed hard constraint results')
    listing=[]
    for i,(x,lo,hi) in enumerate(rows):
        require(lo<=hi<=0 and math.isfinite(hi),'Invalid score bracket')
        status=decision(lo,hi,limit)
        conditions=(status,eligibility[i])
        passed='fail' if 'fail' in conditions else 'unresolved' if 'unresolved' in conditions else 'pass'
        listing.append(dict(index=i,parameters=list(x),low_db=lo if math.isfinite(lo) else None,
            high_db=hi,decision=passed,objective_decision=status,eligibility=eligibility[i],
            proven_rank=None,possible_top_k=False))
    listing.sort(key=lambda r:(r['high_db'],rows[r['index']][1],r['index']))
    live=[r for r in listing if r['eligibility']!='fail']
    sure=[r for r in live if r['eligibility']=='pass']
    suffix=[math.inf]
    for r in reversed(live):
        suffix.append(min(suffix[-1],rows[r['index']][1]))
    unique=0
    for k,r in enumerate(live):
        if r['eligibility']!='pass' or r['high_db']>=suffix[-2-k]:break
        unique+=1
        r['proven_rank']=unique
    cutoff=sure[keep-1]['high_db'] if len(sure)>=keep else math.inf
    first=sure[0]['high_db'] if sure else math.inf
    for r in live:r['possible_top_k']=rows[r['index']][1]<=cutoff
    best=live[0] if unique else None
    return dict(combinations=len(rows),qualified_choice_index=best['index'] if best and best['decision']=='pass' else None,
        feasibility='pass' if any(v['decision']=='pass' for v in listing) else 'fail' if all(v['decision']=='fail' for v in listing) else 'unresolved',
        winner=best,retained_order_proven=unique>=min(keep,len(live)),
        shortlist=[v for v in live if v['possible_top_k']],
        possible_winners=sorted(v['index'] for v in live if rows[v['index']][1]<=first),all=listing)

def solve(p,cap=500):
    settings=prepare(p)
    rows=[(x,*score(p,x,settings,cap)) for x in itertools.product(*settings[0])]
    peak_limit=p.get('peak_limit_db',p['target_db'])
    peaks=[simple_score(dict(p,objective='peak'),x,0.) if p['objective']=='mean_db' else (lo,hi)
           for x,lo,hi in rows]
    statuses=[decision(lo,hi,peak_limit) for lo,hi in peaks]
    result=rank(rows,p['keep'],p['target_db'],statuses if 'peak_limit_db' in p else None)
    for item in result['all']:
        lo,hi=peaks[item['index']]
        item.update(peak_low_db=lo if math.isfinite(lo) else None,peak_high_db=hi,
                    peak_decision=statuses[item['index']])
    return dict(name=p['name'],objective=p['objective'],target_db=p['target_db'],request=p,**result)

def reject_duplicates(pairs):
    obj=dict(pairs)
    require(len(pairs)==len(obj),'Repeated JSON key')
    return obj

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--cap',type=int,default=500)
    args=parser.parse_args()
    require(args.cap>=2,'Per-interval budget too small')
    require(args.out.resolve()!=args.input.resolve(),'Output must differ from input')
    requests=json.loads(args.input.read_text(),object_pairs_hook=reject_duplicates)
    require(isinstance(requests,list) and requests and len(set(j['name'] for j in requests))==len(requests),'Use a nonempty list of uniquely named requests')
    results=[]
    for p in requests:
        r=solve(p,args.cap)
        print(p['name'],r['combinations'],r['feasibility'],r['winner'],r['retained_order_proven'],flush=True)
        results.append(r)
    args.out.write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')
