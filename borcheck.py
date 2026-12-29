from metrics import *
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_certified as cert3,solve_monostatic_rcs_bor_survey as survey3
for mode in (None,1):
    for name,d,n in [('flat',.01,0),('cone',.01,0),('flat',.1,-48)]:
        tag='bc'+name+str(mode)+str(n)
        r=run(tag,body(name,d,n),cert3,angles,workers=1,n_modes=mode)
        if r:
            print('certificate',r['metadata']['mesh_convergence_certified'],r['metadata'].get('warnings'),field(r,'HH'))
for name in ['flat','cone']:
    r=run('bs'+name,body(name,.01,0),survey3,angles,workers=1)
    print(r.get('metadata',{}).get('warnings'))
p=meridian('flat')
for n in [0,-60]:
    r=run(f'coat{n}',geo([bulk(p),(4,0,1,0,p*[.6,.8])],n,{1:'1.01 0 1 0'}),bor,[0.,45.,90.],workers=1)
