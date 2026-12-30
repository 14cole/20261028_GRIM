"""One 3-material wall assembled from three coaxial pieces."""
import numpy as np
BAND=np.array([3.,6.,10.])
WALL_FS=[3,6,10]
Z=np.array([[.76-.23j]*3,[.14+.34j]*3])
# Main case plus two independent shapes with different sizes and skin assignments.
CASES={'A':(.035,.0003,18,(0,1,2)),
       'B':(.031,.0009,20,(2,1,0)),
       'C':(.022,.0005,24,(1,0,2))}
def levels(r,w):
    return [.115,w/2,-w/2,-.095]
