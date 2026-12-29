import sys, numpy as np
import i_rand
from GRIM_Backend.isar.support import without_rounding
from GRIM_Backend.plotting.modes.isar_mode import _uniform_resample_plan
i_rand.seed = 1; rng, info, taz, tf, az, f, units = i_rand.case(int(sys.argv[1]))
v = without_rounding(az)[0]
for name, p in (('exact', taz), ('stored', az), ('without rounding', v)):
    plan = _uniform_resample_plan(p, max_output_samples=100000); t = plan['target']; s = plan['support']
    print(name, 'target', len(t), round(t[0], 4), round(t[-1], 4), 'step', np.diff(t)[0], {k: (round(x, 4) if isinstance(x, float) else x) for k, x in plan['info'].items()}, type(s), len(s) if hasattr(s, '__len__') else '')
