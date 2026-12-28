"""UPD-167: a vehicle saved by the version before, with the strict checks chosen, and opened by the new one.

    python strict_saved.py save CHECKOUT FOLDER       saves the example rocket with each kind of check
    python strict_saved.py open CHECKOUT FOLDER       opens and builds each; every field is that of the first
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

what, checkout, folder = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
sys.path[:0] = [str(checkout), str(checkout / 'tools' / 'GHOST')]
import numpy as np
from GRIM_Backend.assembly import headless

OLD = ('allow_legacy_base_metadata', 'require_feature_manifests', 'require_body_mesh_certification')
if what == 'save':
    folder.mkdir(parents=True)
    for name in ('rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv'):
        shutil.copy(checkout / 'GRIM_Backend/assembly/example' / name, folder / name)
    for number, chosen in enumerate(((True, False, False), (False, False, False), (True, True, False), (False, True, True), (True, False, True))):
        made = headless.Vehicle(folder / 'rocket.grim', folder / 'rocket.stl', units='inches')
        made.add_3d_part(folder / 'fastener.grim', folder / 'fastener.csv', name='Fastener')
        made.add_line(folder / 'seam.grim', folder / 'seam.csv', name='seam')
        for key, value in zip(OLD, chosen):
            setattr(made.values, key, value)
        path = made.save(folder / f'strict_{number}.assembly.json', output=folder / f'strict_{number}.grim')
        saved = json.loads(Path(path).read_text(encoding='utf-8'))
        print(Path(path).name, dict(zip(OLD, chosen)), 'in the file:', [key for key in OLD if key in json.dumps(saved)], 'version', saved.get('schema_version', saved.get('version')))
else:
    first, wrong = None, 0
    for path in sorted(folder.glob('strict_*.assembly.json')):
        for command in ('validate', 'run'):
            try:
                prepared = headless.prepare_recipe(path)
                said = f'review {prepared.review_required}, {len(prepared.validation_warnings)} warnings'
                if command == 'run':
                    built = headless.run_recipe(path, acknowledge_warnings=True)
                    with np.load(built.output_path) as archive:
                        number = hashlib.sha256(archive['rcs_complex'].tobytes()).hexdigest()[:16]
                    first = first or number
                    wrong += number != first
                    said += f', field {number}'
            except Exception as problem:
                said = f'REFUSED {type(problem).__name__}: {" ".join(str(problem).split())[:300]}'
                wrong += 1
            print(f'{path.name} {command}: {said}')
    print(f'=== {wrong} WRONG')
