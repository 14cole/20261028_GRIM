"""A vehicle built on main from a conic body (V towards higher elevation) states two opposite V/H bases. Use it as a body again."""
from kit import *
import json
CONIC = 'grim_conic_spherical_vh_v1'
field_values = .05 * np.ones((len(AZ), 3, 2, 3), complex)
RcsGrid(AZ, EL, GHZ, list(POLS), rcs=np.sqrt(4 * np.pi) * field_values, units={**SIGMA_3D, 'polarization_basis': CONIC},
        extra=dict(polarization_basis='earth V/H')).save('old_vehicle.grim')
plan, *_ = place('new.grim', base_grim='old_vehicle.grim', point_locations_csv='points.csv',
                 point_datasets={'ball': 'ball.grim', 'wire': 'wire.grim'})
told = lambda texts: [t[:230] for t in texts if 'two V/H' in t]
print('shown before the build:', told(plan.validation_warnings))
with np.load(plan.output_path) as data:
    print('written into the file:', told(json.loads(str(data['metadata_advisories_json']))))
