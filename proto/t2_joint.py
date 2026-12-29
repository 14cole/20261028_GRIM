from t2_run import *
for j in json.load(open('cases/t2_joint.json')):
    proof=next(x for x in json.load(open('cases/t2_joint_check.json')) if x['name']==j['name'])
    j.update(scales=proof['scales'],lower=proof['bracket'][0],upper=proof['bracket'][1])
    estimate=shared(j)
    impedance=float(u.impedance_envelope(j['GHz'],layers(j),'pec',cfg(j))['reflection_bounds'][1].max())
    v=verify(j)
    print(j['name'],'certified',j['lower'],j['upper'],'peak',estimate,'impedance',impedance,'verify',v,flush=True)
    if 'scales' in j:
        t,a,b=j['scales']
        print('direct',c.compute_metal_loss_db_many(j['GHz'],0.,layers(j),'te',thickness_scale=t,eps_scale=a,mu_scale=b)[0])
