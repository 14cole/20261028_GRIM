"""Additional rank crossing chosen from an exact two-coat sphere null."""
from radial import sphere, shell
from scipy.optimize import root
X0 = 4.376342952191863
MU = 2.9594931779767175
X = X0+.004


def zero():
    def residual(z):
        f = sphere(z[0],shell(outer_mu=z[1]))
        return [f.real,f.imag]
    result = root(residual,[4.38,2.935],tol=1e-12)
    print('Mie zero',result.x,result.fun,flush=True)
    assert max(abs(result.x-[X0,MU]))<1e-8


def series():
    for d in (-1.e-8,0.,1.e-8):
        yield dict(family='rank',x=X,delta=d,outer_mu=MU)
    for options in [dict(unit='inches',swap=True),dict(n=2),dict(facets=2),dict(split=True)]:
        yield dict(family='rank',x=X,delta=0.,outer_mu=MU,**options)
    for d in (-1.e-8,0.,1.e-8):
        yield dict(family='rank',x=X,delta=d,outer_mu=MU,cert=True)


if __name__=='__main__':
    zero()
    from jobs import workflow
    workflow('screen.jsonl',series())
