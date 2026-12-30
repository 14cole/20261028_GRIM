"""Schedule the controls after the first comparable band and rank results."""
from priority import priorities
from jobs import *


def controls():
    for nodes in [6,12]:
        yield dict(family='band', x=CTM*1.001, nodes=nodes)
    for d in [0.,-1e-8,1e-8]:
        yield dict(family='rank', x=2., delta=d, split=True)
    for extra in [dict(same=True),dict(unit='inches')]:
        yield dict(family='band', x=CTM*1.001, nodes=8, **extra)
    yield dict(family='rank', x=2., delta=0., unit='inches',swap=True)
    for nodes in [8,9]:
        yield dict(family='band', x=CTE*1.001, nodes=nodes)
    for nodes in [8,9]:
        yield dict(family='band', x=CTM*1.001, nodes=nodes,cert=True)
    for d in [0.,-1e-8,1e-8]:
        yield dict(family='rank', x=2., delta=d,cert=True)
    for nodes in [7,10,11]:
        yield dict(family='band', x=CTM*1.001, nodes=nodes)
    for d in [0.,-1e-8,1e-8]:
        yield dict(family='part', x=2., delta=d)
    for d in [0.,-1e-8,1e-8]:
        yield dict(family='rank', x=2., delta=d,loss=True)
    yield from priorities()


if __name__ == '__main__':
    workflow('screen.jsonl', controls())
