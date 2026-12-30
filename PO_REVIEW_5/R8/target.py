"""New geometry used by the whole conductor, mixed model and submitted tab runs."""
import numpy as np

def configure(g):
    g.R=.030
    g.ANGLE=np.pi/48
    g.CASES['three']=(3,17,20,0,20,-15,-4)
