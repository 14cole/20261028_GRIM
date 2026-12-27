"""UPD-125: a 3-D part in place whose file says nothing about its phase origin, amplitude or kind of field.

    PYTHONPATH=orchestration/checks python silent_part.py CHECKOUT OUT
"""
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))
from GRIM_Backend.datasets.transforms import translate_phase_center

write_stl('body.stl', deck_body())
body_file('body.grim', **GHOST_FIELD)
body_file('silent.grim', scale=.1)
body_file('said.grim', scale=.1, **GHOST_FIELD)
for name in ('silent', 'said'):
    translate_phase_center(RcsGrid.load(str(p.work / f'{name}.grim')), x_m=.0254, y_m=0., z_m=0.).save(str(p.work / f'{name}_moved.grim'))
for name in ('said', 'silent', 'said_moved', 'silent_moved'):
    try:
        plan = workflow.prepare_feature_assembly(request(f'vehicle_{name}.grim', base_grim='body.grim', pieces=(dict(name='inlet', response=f'{name}.grim'),)))
        workflow.execute_feature_assembly(plan)
    except Exception as error:
        print('right' if name.startswith('silent') else 'WRONG', f'{name}: refused, {str(error)[:300]}')
        continue
    want, told = field(p.work / f'{name}.grim'), [str(each) for each in plan.validation_warnings]
    off = np.abs(field(plan.features_only_output_path) - want).max() / np.abs(want).max()
    print('right' if off < 1e-9 else 'WRONG', f'{name}: built, off by {off:.1e}')
    unsaid = [each[:300] for each in told if 'does not state' in each and (name in each or 'inlet' in each)]
    print('right' if bool(unsaid) == name.startswith('silent') else 'WRONG', f'{name}: what its file leaves out is told:', unsaid)
    moved = [each for each in told if 'moved by' in each]
    print('right' if bool(moved) == name.endswith('moved') else 'WRONG', f'{name}: the move is told:', moved)
sys.stdout.flush()
from probe_kit import leave
leave(0)
