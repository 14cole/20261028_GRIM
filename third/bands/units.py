"""Repeat the decisive side and exact tie with reversed material IDs and inches."""
from weak import X,MU


def units():
    for delta in (0.,1e-8):
        yield dict(family='rank',x=X+.004,delta=delta,outer_mu=MU,unit='inches',swap=True)


if __name__=='__main__':
    from jobs import workflow
    workflow('screen.jsonl',units())
