"""Repeat the decisive side and exact tie with reversed material IDs and inches."""
from confirm import checks,workflow,X,MU


def units():
    for delta in (0.,1e-8):
        yield dict(family='rank',x=X+.004,delta=delta,outer_mu=MU,unit='inches',swap=True)
    yield from checks()


if __name__=='__main__':
    workflow('screen.jsonl',units())
