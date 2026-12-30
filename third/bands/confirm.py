"""Recheck the second cancellation, then complete the planned band sweep."""
from finish import finish,workflow,X,MU


def checks():
    yield dict(family='rank',x=X+.004,delta=0.,outer_mu=MU,cert=True)
    yield from finish()


if __name__=='__main__':
    workflow('screen.jsonl',checks())
