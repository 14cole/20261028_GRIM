from generate import *
# Change the surface discretization, dipole depth and quadrature separately
# from the production refinement for both material laws.
for f in fs:
    for z in [0.,.35]:
        t,p,v=shape(1.63,cases['AB'])
        p=t+.85*(p-t)
        F,e,sz=solve_body((t,p,v),f,az,z,18,9)
        print(f,z,e,sz,flush=True)
        np.savez(f'check{f}_{z}.npz',F=F,rms=e)
