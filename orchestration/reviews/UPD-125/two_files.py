"""UPD-125: 2-D files that Phase Center moved, subtracted by Assembly and by GHOST's CEM Tools.

    cd SOME_EMPTY_FOLDER; PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python two_files.py GROOVES WORK

GROOVES is the folder that groove_files.py wrote: a plate solved with and without a groove, drawn at the origin and away from it.
"""
import shutil
import sys
from pathlib import Path

import numpy as np

from ghost_backend.data_tools.cem_tools import grim_native
from GRIM_Backend.assembly.gaps import response_traits, subtract_gap
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset, offset_db, translate_phase_center

source, work = Path(sys.argv[1]), Path(sys.argv[2])
shutil.rmtree(work, ignore_errors=True)
shutil.copytree(source, work)
AT = (.02, .03)


def move(name, out, x, y):
    translate_phase_center(RcsGrid.load(str(work / f'{name}.grim')), x_m=x, y_m=y, z_m=0.).save(str(work / f'{out}.grim'))


def field(path):
    return RcsGrid.load(str(path)).rcs


def attempt(what, run, refused=False):
    """Print what comes out, or why it is refused, and whether that is as it should be."""
    try:
        share = run()
        print('WRONG' if refused or share > 1e-6 else 'right', f'{what}: off by {share:.1e} of the peak of the groove')
    except Exception as error:
        print('right' if refused else 'WRONG', f'{what}: refused, {type(error).__name__}: {str(error)[:400]}')


GROOVE = field(work / 'groove.grim')


def off(got):
    return np.abs(got - GROOVE).max() / np.abs(GROOVE).max()


def assembly(one, other):
    return off(field(subtract_gap(work / f'{one}.grim', work / f'{other}.grim')))


def cem_tools(one, other):
    files = [grim_native.load_grim(work / f'{name}.grim') for name in (one, other)]
    grim_native.save_grim_atomic(grim_native.subtract_payloads(*files, featured_label=one, clean_label=other), work / 'delta.grim', overwrite=True)
    return off(field(work / 'delta.grim'))


for name in ('with', 'without', 'off_with', 'off_without', 'off_groove'):
    move(name, f'{name}_moved', *AT)
print(f"groove drawn off its origin: off by {off(field(work / 'off_groove.grim')):.1e} of its peak")
attempt('the same after Phase Center', lambda: off(field(work / 'off_groove_moved.grim')))
# In two steps, so that the texts of the two files differ although both moved by the same.
move('off_without', 'halfway', AT[0], 0.), move('halfway', 'off_without_in_two', 0., AT[1])
for what, run in (('Assembly', assembly), ('CEM Tools', cem_tools)):
    attempt(f'{what}, nothing moved', lambda: run('with', 'without'))
    attempt(f'{what}, both moved alike', lambda: run('off_with_moved', 'off_without_moved'))
    attempt(f'{what}, both moved alike, one in two steps', lambda: run('off_with_moved', 'off_without_in_two'))
    attempt(f'{what}, only the one with the groove moved', lambda: run('with_moved', 'without'), refused=True)
    attempt(f'{what}, only the one without it moved', lambda: run('with', 'without_moved'), refused=True)
whole = RcsGrid.load(str(work / 'with.grim'))
crop_dataset(whole, azimuth_range=(0., 180.)).save(str(work / 'with_cropped.grim'))
offset_db(whole, 0.).save(str(work / 'with_offset.grim'))
made = Path(subtract_gap(work / 'off_with.grim', work / 'off_without.grim')).stem
move(made, 'made_moved', *AT), move('delta', 'delta_moved', *AT)
for name, whole_ in (('with', True), ('with_moved', True), ('with_cropped', True), ('with_offset', True), ('groove', False), ('off_groove_moved', False), (made, False), ('made_moved', False), ('delta', False), ('delta_moved', False)):
    traits = response_traits(str(work / f'{name}.grim'))
    print('right' if ('whole' in traits) == whole_ else 'WRONG', f'{name} is taken as', sorted(traits))
