"""A vehicle saved by one version, opened and built by another.

    saved_by_main.py OLDER_CHECKOUT NEWER_CHECKOUT

A body, three points, two seams and a wing with settings of their own are saved and built by the older version, then opened and built by
the newer one. The two results must be the same, and the newer version must save it again without losing a setting. About 15 seconds.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if len(sys.argv) == 3:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for step, tree in (('save', sys.argv[1]), ('open', sys.argv[2])):
            done = subprocess.run([sys.executable, __file__, step, str(Path(tree).resolve()), folder])
            if done.returncode:
                sys.exit(done.returncode)
    sys.exit(0)

step, root, folder = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
sys.argv = sys.argv[:1]
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import json

import numpy as np
from GRIM_Backend.assembly.model import FeatureAssemblyFormModel, coerce_feature_workflow, read_feature_assembly_recipe, write_feature_assembly_recipe
from ghost_backend.assembly import workflow
from tests import test_assembly_features as shared


def built(values, output):
    values.output_grim = str(output)
    model, service = FeatureAssemblyFormModel(values), coerce_feature_workflow(workflow)
    model.update_dataset_requirements(model.query_dataset_ids(service))
    plan = model.prepare_preview(service)
    workflow.execute_feature_assembly(plan)
    return shared.amplitude(shared.load(plan.output_path)), model


if step == 'save':
    class Vehicle(shared.BuildFiles):
        def runTest(self):
            pass

        def setUp(self):
            super().setUp()
            for path in self.dir.iterdir():
                (folder / path.name).write_bytes(path.read_bytes())
            self.dir = folder

    v = Vehicle()
    v.setUp()
    base = v.body('body.grim', np.arange(0., 360., 15.), (-20., 0., 20.))
    np.savez(folder / 'point.npz')
    from GRIM_Backend.assembly.values import FeatureAssemblyValues
    values = FeatureAssemblyValues()
    values.base_grim, values.surface_mesh, values.surface_units = str(base), str(folder / 'box.stl'), 'meters'
    values.coordinate_units, values.line_locations_csv = 'meters', str(folder / 'lines.csv')
    values.line_datasets = {'seam': str(folder / 'seam.grim')}
    values.line_response_settings = {'seam': {'psi_tm_deg': 30., 'psi_te_deg': -20., 'grazing_taper_deg': 10., 'slant_correction': True}}
    values.shadow = True
    field, model = built(values, folder / 'older.grim')
    path = write_feature_assembly_recipe(model.values, folder / 'vehicle.assembly.json', name='older', variant='a')
    print('saved as version', json.loads(Path(path).read_text())['version'], 'by', root.name)
else:
    path = folder / 'vehicle.assembly.json'
    opened = read_feature_assembly_recipe(path)
    field, model = built(opened.values, folder / 'newer.grim')
    older = shared.amplitude(shared.load(folder / 'older.grim'))
    off = np.abs(field - older).max() / np.abs(older).max()
    again = write_feature_assembly_recipe(model.values, folder / 'again.assembly.json', name='newer', variant='a')
    kept = read_feature_assembly_recipe(again).values.line_response_settings['seam']
    right = off < 1e-9 and kept['psi_tm_deg'] == 30. and kept['grazing_taper_deg'] == 10. and kept['slant_correction'] is True
    print('opened by', root.name, f'- largest difference {off:.1e} of the peak; saved again as version', json.loads(Path(again).read_text())['version'], 'with', kept)
    print('ALL RIGHT' if right else 'WRONG')
    sys.exit(not right)
