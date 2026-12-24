"""A recipe leaves one placement out. Rename it in the CSV and run the recipe from the command line."""
from kit import *
import contextlib
import csv
import io
from GRIM_Backend.assembly import headless
from GRIM_Backend.assembly.recipe import write_feature_assembly_recipe
from GRIM_Backend.assembly.values import FeatureAssemblyValues
rows = list(csv.reader(open('points.csv', encoding='utf-8-sig')))
name = rows[1][0]
values = FeatureAssemblyValues(base_grim=str(p.work / 'body.grim'), output_grim=str(p.work / 'out.grim'), coordinate_units='inches',
                               surface_mesh=str(p.work / 'body.stl'), surface_units='meters', point_locations_csv=str(p.work / 'points.csv'),
                               point_datasets={k: str(p.work / f'{k}.grim') for k in ('ball', 'wire')}, excluded_point_placement_ids={name})
recipe = p.work / 'vehicle.assembly.json'
write_feature_assembly_recipe(values, recipe, name='vehicle', variant='A')
for renamed in (False, True):
    if renamed:
        rows[1][0] = name + '_new'
        with open('points.csv', 'w', newline='', encoding='utf-8') as stream:
            csv.writer(stream).writerows(rows)
    model = headless.prepare_recipe(recipe).model
    print('renamed in the CSV:' if renamed else 'as saved:', len(model.enabled_point_placement_ids or ()), 'of', len(rows) - 1, 'placements are built')
    print('   the tab would say:', list(getattr(model, 'membership_advisories', ()) or ()))
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        status = headless.main(['--quiet', 'run', str(recipe)])
    print('   command line, exit code', status, '| lines about exclusions:', [t for t in said.getvalue().splitlines() if 'xclusion' in t])
