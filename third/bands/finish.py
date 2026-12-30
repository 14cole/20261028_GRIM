"""Complete interval of band sizes and sample production certification at the riskiest cases."""
from jobs import workflow, CTM
from weak import MU,X


def finish():
    for d in (0.,-1e-8,1e-8):
        yield dict(family='rank',x=X+.004,delta=d,outer_mu=MU)
    yield dict(family='rank',x=X,delta=0.,outer_mu=MU,cert=True)
    for n in (7,10,11):
        yield dict(family='band',x=CTM*1.001,nodes=n)
    yield dict(family='band',x=CTM*1.001,nodes=8,cert=True)
    yield dict(family='rank',x=X,delta=0.,outer_mu=MU,n=3)
    for d in (-1e-8,1e-8):
        yield dict(family='rank',x=X,delta=d,outer_mu=MU,n=2)
    for n in (8,9):
        for s in (1.,1.002,1.004,.998):
            yield dict(family='band',x=CTM*s,nodes=n)


if __name__=='__main__':
    from freeze import crossover
    from contextlib import redirect_stdout
    from pathlib import Path
    if not Path('frozen.jsonl').exists():
        with open('frozen.jsonl','w') as fh, redirect_stdout(fh):
            crossover(X)
    workflow('screen.jsonl',finish())
