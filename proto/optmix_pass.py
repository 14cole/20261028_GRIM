from optmix400 import *
from ibc import mix_analysis as ma
d=json.loads(Path('cases/optmix_pass.json').read_text())
rows,trials=study(j,25,target=d['target'],n=400)
assert np.max(abs(np.array(trials[:400])-j['proposals']))<1e-12
print('winner',rows[0].fractions[0],rows[0].worst_mean_db+d['target'],rows[0].worst_mean_db<=0)
for a in d['cases']:
    goal=dict(metric_key='metal_loss_db',target=d['target'],unit='dB',direction='at_most',wave_pol='te',angles=[0])
    e,m=[a[name]*(1-1j*a['l']) for name in ('e','m')]
    g=ma.evaluate_mix_performance(c.MaterialTable([a['f']],[e],[m]),a['d'],goal,thickness_scale=a['t'])['gap']+d['target']
    print('direct',a['x'],a['t'],g,a['lower'],a['upper'])
    assert abs(g-a['lower'])<1e-5
    exact=dict(j,bounds=[[a['x'],a['x']],[1-a['x'],1-a['x']]])
    solo=study(exact,1,target=d['target'],n=1)[0][0]
    print('standalone',a['x'],solo.worst_mean_db+d['target'])
