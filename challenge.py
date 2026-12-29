from compare import *
from ghost_backend.execution.options import automatic_options
for scale in [100,1e4,1e6,1e8]:
    shift=np.array([scale,-scale])
    p=cases['random7'][0][-1]
    r=run('far'+str(scale),geo([pec(p+shift)]),cert,execution_options=automatic_options())
    if r:
        print('cert',r['metadata'].get('mesh_convergence_certified'))
        for j,pol in enumerate(('HH','VV')):
            rad=np.deg2rad(inc)
            expect=ref('random7',j,'m')*exp(2j*k*(np.c_[cos(rad),sin(rad)]@shift))
            print(pol,abs(field(r,pol)-expect).max()/abs(expect).max())
for delta in [0,.00001,.0001,.001,.01]:
    r=run('low'+str(delta),geo(cases['bulk'],0,{1:f'{1+delta} 0 1 0'}),cert,execution_options=automatic_options())
    if r:
        print('cert',r['metadata'].get('mesh_convergence_certified'),r['metadata']['panel_count'])
        rad=np.deg2rad(inc)
        # TM from outgoing -i H0/4 Green function.
        volume=.124*.074*np.sinc(.124*k*cos(rad)/pi)*np.sinc(.074*k*sin(rad)/pi)
        born_tm=-1j*k**1.5/2*exp(1j*pi/4)*volume*delta*(-np.sqrt(2*k)*(1+1j))
        print(field(r,'HH'),born_tm)
