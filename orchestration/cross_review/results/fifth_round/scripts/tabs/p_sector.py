import numpy as np
from kit import *
from GRIM_Backend.plotting.sweep_analysis import sector_text
def t(name, az, units=None):
    d = grid(np.asarray(az, float), 0., np.array([10.]), np.ones((len(az), 1), complex), units=units); print('%-44s %s' % (name, sector_text(d, np.asarray(az, float))))
t('0..359', np.arange(360)); t('0..360', np.arange(361)); t('-180..180', np.arange(-180, 181)); t('-180..179', np.arange(-180, 180)); t('0..10', np.arange(11)); t('0..10 and 360', np.r_[np.arange(11), 360]); t('350..360', np.arange(350, 361)); t('0..10, 350..359', np.r_[np.arange(11), np.arange(350, 360)]); t('0..10, 350..360', np.r_[np.arange(11), np.arange(350, 361)])
t('0..180', np.arange(181)); t('0..300', np.arange(301)); t('0..350 step 10', np.arange(0, 351, 10)); t('0..340 step 10', np.arange(0, 341, 10)); t('0..330 step 10', np.arange(0, 331, 10)); t('0 90 180 270', [0, 90, 180, 270]); t('0 and 360', [0, 360]); t('5', [5]); t('0 180', [0, 180]); t('10 20 200 210', [10, 20, 200, 210]); t('nose fine 0..30/.1 rest 1', np.unique(np.r_[np.arange(0, 30, .1), np.arange(30, 360, 1.)])); t('nose fine to 357', np.unique(np.r_[np.arange(0, 300, .1), np.arange(300, 358, 1.)])); t('rad 0..2pi', np.radians(np.arange(361)), dict(azimuth='rad')); t('0..720', np.arange(0, 721)); t('0..359 without 100..120', np.r_[np.arange(0, 100), np.arange(121, 360)])
