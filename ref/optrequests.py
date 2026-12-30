"""Independent winner fixtures. Screen at 0.1 dB, also check winner IDs and ties."""
from pathlib import Path
from itertools import product
from decimal import Decimal
import json
import numpy as np
def axis(r):
    if not isinstance(r,list):return [r]
    lo,hi,step=map(lambda x:Decimal(str(x)),r)
    return [float(lo+step*i) for i in range(int((hi-lo)//step)+1)]
def simple(plan):
    vals=[]
    for R,d in product(axis(plan['ohm_sq']),axis(plan['layers'][0]['inches'])):
        scores=[]
        for pol,angle,f in product(plan['polarizations'],plan['degrees'],plan['GHz']):
            cos=np.cos(np.deg2rad(angle))
            # Air gap on PEC with front sheet. For positive phase between
            # consecutive shorts, maximum |cotangent| lies at an endpoint.
            G=376.730313412* (cos if pol=='tm' else 1/cos)/R
            phase=2*np.pi*d*.0254*f*1e9*cos/299792458
            t=plan['shared_percent'][0]*.01
            lo,hi=phase*(1-t),phase*(1+t)
            if np.ceil(lo/np.pi)<=hi/np.pi: peak=0.
            else:
                q=max(1/np.tan(lo)**2,1/np.tan(hi)**2)
                peak=10*np.log10(((1-G)**2+q)/((1+G)**2+q))
            scores.append(peak)
        vals.append(dict(x=[R,d],score_dB=float(np.max(scores) if plan['objective']=='peak' else np.mean(scores))))
    return sorted(vals,key=lambda r:r['score_dB'])
def layer(t,e=1,m=1,l=0):return dict(inches=t,eps=e,mu=m,loss_tangent=l)
def main():
    plans=[]
    for name,F,A,P,U,mode,target in [
        ('narrow-te',[9.18,9.73,10.81],[0,24],['te'],0,'peak',-12),
        ('wide-te',[7.46,9.18,9.73,10.81,12.39],[0,26,52],['te'],7.5,'peak',-6),
        ('wide-tm',[7.46,9.18,9.73,10.81,12.39],[0,26,52],['tm'],7.5,'peak',-6),
        ('wide-both',[7.46,9.18,9.73,10.81,12.39],[0,26,52],['te','tm'],7.5,'peak',-6),
        ('mean',[7.46,9.18,9.73,10.81,12.39],[0,26,52],['te','tm'],0,'mean_db',-10),
        ('peak',[7.46,9.18,9.73,10.81,12.39],[0,26,52],['te','tm'],0,'peak',-10),
        ('all-fail',[8.83,9.64,10.47],[0,44],['te','tm'],8,'peak',-25)]:
        j=dict(name=name,ohm_sq=[249,641,47],layers=[layer([.153,.462,.029])],GHz=F,degrees=A,polarizations=P,shared_percent=[U,0,0],target_db=target,objective=mode,keep=3)
        rows=simple(j)
        plans.append((j,rows))
    for n in (3,5,7):
        rows=[x for x in json.load(open('cases/t2_grid.json')) if x['n']==n]
        v=rows[2]
        ls=[layer(*a) for a in v['layers']]
        last=ls[-1]['inches']
        rng=[round(last/2,14),round(last,14)+1.e-12,round(last/4,14)]
        ls[-1]['inches']=rng
        y=dict(name=f'mirror{n}',ohm_sq=[335,415,40],layers=ls,GHz=v['GHz'],degrees=[0],polarizations=['te'],shared_percent=[5.5,0,0],target_db=-10,objective='peak',keep=3)
        expected=[dict(x=[r['R'],*[a[0] for a in r['layers'][:-1]],axis(rng)[int(r['fac']*4-2)]],score_dB=r['db']) for r in rows]
        plans.append((y,sorted(expected,key=lambda x:x['score_dB'])))
    old=next(j for j in json.load(open('cases/optinv.json')) if j['name']=='cap')
    plan=dict(name='cap',ohm_sq=old['grid'][0],layers=[layer(old['grid'][1],old['layers'][1][0])],GHz=old['f'],degrees=old['angles'],polarizations=['te'],shared_percent=[old['tol'][0]*100,0,0],target_db=old['target'],objective='peak',keep=3)
    plans.append((plan,sorted([dict(x=r['x'],score_dB=r['peak']+old['target']) for r in old['records']],key=lambda r:r['score_dB'])))
    for j,x in plans:
        print(j['name'],len(x),x[0]['x'][0],x[0]['x'][-1],x[0]['score_dB'],sum(r['score_dB']<=j['target_db'] for r in x))
    Path('cases/optrequests.json').write_text(json.dumps([j for j,_ in plans],indent=2)+'\n')
    Path('cases/optexpect.json').write_text(json.dumps({j['name']:r for j,r in plans},indent=1)+'\n')
if __name__=='__main__':main()
