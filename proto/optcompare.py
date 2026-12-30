"""Run pinned FREDDY on each user request. Check actual design identities, not only score labels."""
from optinv import req,vector,ds
from pathlib import Path
import json
def axis(q):
    return q if isinstance(q,list) else [q,q,1]
def job(plan):
    layers=[None]
    grid=[axis(plan['ohm_sq'])]
    for x in plan['layers']:
        e,m,l=x['eps'],x['mu'],x['loss_tangent']
        layers.append([e,-e*l,m,-m*l])
        grid.append(axis(x['inches']))
    pol='both' if len(plan['polarizations'])==2 else plan['polarizations'][0]
    return dict(name=plan['name'],grid=grid,f=plan['GHz'],angles=plan['degrees'],pol=pol,tol=[x/100 for x in plan['shared_percent']],
                layers=layers,target=plan['target_db'])
def compare(p,expected):
    j=job(p)
    key='peak' if p['objective']=='peak' else 'average'
    out=[]
    for k in [1,p['keep']]:
        request=req(j,key,k)
        (items,summary,_,samples),state=ds.run_inverse_search(request,stop_requested=lambda:False,progress=lambda *args:None)
        assert len(items)==len(samples)==k and state['plots_complete']
        assert state['next_index']==state['total']==len(expected)==request.grid.total
        got=[]
        for item in items:
            x=list(vector(item,j))
            true=next(r['score_dB'] for r in expected if x==r['x'])
            got.append(dict(x=x,actual_db=item.score_db+(j['target'] if key=='peak' else 0),expected_db=true))
        print(j['name'],k,len(expected),got[0],expected[0],flush=True)
        out.append(dict(name=j['name'],keep=k,count=len(expected),returned=got,expected=expected[:k],warning='limit was reached' in summary.lower()))
    return out
if __name__=='__main__':
    jobs=json.load(open('cases/optrequests.json'))
    expect=json.load(open('cases/optexpect.json'))
    out=[r for j in jobs for r in compare(j,expect[j['name']])]
    Path('out/optcompare.json').write_text(json.dumps(out,indent=1))
