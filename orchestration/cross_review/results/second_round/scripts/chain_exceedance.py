"""How often does an exceedance report with automatic axes warn of clipped samples that are not clipped?"""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import NamedGrid
from GRIM_Backend.reports.statistics import build_statistical_specs
rng = np.random.default_rng(3); bad = []; most = 0
for n in list(range(5, 200, 3))+[181, 361, 721]:
    az = np.arange(n)*.5; F = rng.normal(size=(n, 1, 1, 1))+0j
    g = RcsGrid(az, [0.], [10.], ['VV'], F, units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'})
    s, = build_statistical_specs([NamedGrid('a', g)], frequencies=[10.], elevation=0., polarization='VV', kind='exceedance')
    y = np.array(s.series[0].y); most = max(most, y.max()-100); bad += [n] if y.max() > 100 else []
print('sample numbers with a share above 100:', len(bad), 'of', len(list(range(5, 200, 3)))+3, bad[:20], 'largest excess', most)
