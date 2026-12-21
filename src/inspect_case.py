"""Localize the peak dense-reference residual. Find the first validation draw including its row."""
import numpy as np
from ghost_backend.compressed import hmatrix as hm
def locate(op,checks):
    tree=op.tree
    target=checks[max(range(len(checks)),key=lambda i:checks[i][1])][0]
    for seed in range(1,10001):
        rows=hm._validation_rows(tree,len(op.sample_rows),np.random.default_rng(seed))
        if target in op.order[rows]:
            return seed
