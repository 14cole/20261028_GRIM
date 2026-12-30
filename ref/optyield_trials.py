"""Recover all requested scrambled-trial percentages independently before the extended comparison."""
from optyield import *
from scipy.stats import qmc
D=json.load(open('cases/optyield.json'))
trials=[]
for j in D['plans']:
    fields=[physical(f,j['angle'],p) for f in j['fs'] for p in (['te','tm'] if j['pol']=='both' else [j['pol']])]
    r,t=np.array([(q['r'],q['t']) for q in j['rows']]).T[:,:,None]
    n=max(D['budgets'])
    exact=np.argmin([q['fail'] for q in j['rows']])
    for seed in range(min(D['seeds']),max(D['seeds'])+7):
        u=qmc.Sobol(2 if j['rt'] else 1,seed=seed,scramble=True).random_base2(int(np.log2(n))).T*2-1
        R=r*(1+j['rt']/100*u[0]);T=t*(1+j['tt']/100*u[-1])
        power=np.zeros((len(r),n))
        for k,z in fields:
            p=-np.exp(-2j*k*T); refl=-z/(2*R+z)
            power=np.maximum(power,abs(refl+(1+refl)**2*p/(1-refl*p))**2)
        assert np.min(abs(power-10**(j['limit']/10)))>1.e-10
        counts=np.cumsum(power>10**(j['limit']/10),axis=1)
        for n0 in D['budgets']:
            vals=100*counts[:,n0-1]/n0
            trials.append(dict(plan=j['name'],seed=seed,n=n0,fail=vals.tolist(),best=int(exact)))
    for n0 in D['budgets']:
        scores=np.array([q['fail'] for q in trials if q['plan']==j['name'] and q['n']==n0 and q['seed'] in D['seeds']])
        tied=scores==np.min(scores,axis=1)[:,None]
        print(j['name'],n0,'correct,unique,miss even with ties',sum(np.argmin(scores,axis=1)==exact),sum((tied.sum(axis=1)==1)&tied[:,exact]),sum(~tied[:,exact]),'seed at worst',D['seeds'][np.argmax([j['rows'][i]['fail'] for i in np.argmin(scores,axis=1)])])
Path('cases/optyield_trials.json').write_text(json.dumps(trials))
