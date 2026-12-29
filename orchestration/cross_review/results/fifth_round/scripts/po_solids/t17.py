"""t17.py TREE GHZ SEED [compare]: levels of a one-solid rocket of t6, saved; with compare: less those saved by the other tree"""
from t6 import *
from lvl import *
g,seed=float(sys.argv[2]),int(sys.argv[3]); d=design(np.random.default_rng(seed)); az=np.arange(0,181,3.); T=np.concatenate([p[1] for p in build(d,False)])
f=fields(T,g,az); np.savez(f't17_{TREE}_{seed}_{g:g}.npz',az=az,f=f); print(TREE,seed,g,'done',flush=True)
if len(sys.argv)>4:
    r=np.load(f't17_v256_{seed}_{g:g}.npz')['f']; tell(f'seed {seed}: {TREE} less main, one solid',f,r,az)
