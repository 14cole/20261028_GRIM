"""points_twice.py CHECKOUT: the same point twice in one CSV, with one name or with two. Is anything said?"""
from kit import *
for name, rows in (('once', ['bolt,3,13,0']), ('twice, one name', ['bolt,3,13,0', 'bolt,3,13,0']), ('twice, two names', ['bolt,3,13,0', 'nut,3,13,0']), ('0.01 in apart', ['bolt,3,13,0', 'nut,3,13.01,0'])):
    path = WORK/f'{name.replace(" ", "_").replace(",", "")}.csv'; path.write_text('name,x,y,z\n'+'\n'.join(rows)+'\n')
    try:
        vehicle = example(); told = vehicle.add_3d_part(EXAMPLE/'fastener.grim', path); result = built(vehicle, 'r_'+path.stem); held, az, el, fr = field(result.features_only_output_path)
        notes = [str(n)[:140] for n in getattr(getattr(result, 'plan', None), 'validation_warnings', getattr(result, 'validation_warnings', ()))]
        print(f'{name}: {str(told)[:120]!r}; strongest return of the parts {db(held["VV"]).max():.2f} dB; notes {notes}')
    except Exception as error: print(f'{name}: {type(error).__name__}: {str(error)[:200]}')
