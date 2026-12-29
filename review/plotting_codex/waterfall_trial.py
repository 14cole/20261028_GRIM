"""Reuse GRIM's bounded linear mean when the log reference is independent of frequency."""
from dataclasses import replace
import numpy as np
from GRIM_Backend.plotting.requests import prepare_image_plane


def trial(q):
    p = q.plans[0]
    assert q.options['axes']==('azimuth','elevation') and not q.phase
    assert p.dataset.default_log_unit()=='dBsm'
    mean = prepare_image_plane(replace(q,scale='linear'),p)
    with np.errstate(invalid='ignore',divide='ignore'):
        return np.where(mean>0,10*np.log10(mean),np.nan)
