"""Input lengths are expressed in units of the outer radius, 0.05 m."""
import numpy as np
RADIUS_M = .05
LOOKS_DEG = np.array([0.,1.25,3.75,5.625,11.25,22.5,45.,90.])
CASES = {
    # k a, core radius / outer radius, epsilon, mu
    'magnetic': (2.,.8,4-.1j,1.4-.02j),
    'dip': (2.8196,.75,5.56-.05j,1.),
    'film': (2.,.99,4-.1j,1.),
    'air': (2.,.99,1.,1.),
}
PANELS=(8,16,32,64,128)
DB_LIMIT=3.
FIELD_LIMIT=.01
