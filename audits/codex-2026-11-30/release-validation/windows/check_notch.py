"""Run the distributed Qt solver and verify its exported notch field against Linux."""
import argparse
import ctypes
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELD_TOL = 1e-8


def native_check(ghost):
    from ghost_backend.bor import streaming
    from ghost_backend.twod.assembly.native import far, near, table

    windows = sys.platform == 'win32'
    manifest = ghost / ('NATIVE_LIBRARIES.json' if windows else 'NATIVE_LIBRARIES_LINUX.json')
    if any(handle is None for handle in (table.library(), far._dll(), near._dll(), streaming._NATIVE)):
        raise RuntimeError('At least one of the four shipping native loaders fell back')
    checked = []
    for entry in json.loads(manifest.read_text())['libraries']:
        path = (ghost / entry['path']).resolve()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lib = ctypes.CDLL(str(path))
        if digest != entry['sha256']:
            raise RuntimeError(f'Bundled library missing, failed to load or hash mismatch: {path}')
        for symbol in entry['required_exports']:
            getattr(lib, symbol)
        checked.append({'file': path.name, 'sha256': digest, 'checked_exports': len(entry['required_exports'])})
    return checked, bool(near.available())


def compare_export(export):
    import numpy as np

    with np.load(export, allow_pickle=False) as z, np.load(HERE / 'linux-reference.npz') as ref:
        np.testing.assert_array_equal(z['frequencies'], [2.5])
        np.testing.assert_array_equal(z['azimuths'], ref['angles'])
        np.testing.assert_array_equal(z['elevations'], [0])
        np.testing.assert_array_equal(z['polarizations'], ['VV', 'HH'])
        field = z['rcs_complex']
        if field.shape != (180, 1, 1, 2) or not np.iscomplexobj(field):
            raise ValueError(f'Unexpected field shape or dtype: {field.shape} {field.dtype}')
        errors = {}
        for index, channel in enumerate(['TE', 'TM']):
            errors[channel] = float(np.max(np.abs(field[:, 0, 0, index] - ref[channel])) / np.max(np.abs(ref[channel])))
        meta = json.loads(z['solver_metadata_json'].item())['metadata']
    return {'peak_relative_difference': errors, 'quality_passed': bool(meta['quality_gate']['passed']),
            'mesh_certified': bool(meta['mesh_convergence_certified']), 'panels': int(meta['panel_count']),
            'basis_order': meta['polynomial_degree'], 'factorization': meta['execution_options']['factorization']}


def worker(repo, dest):
    import numpy as np
    import psutil
    import PySide6
    import scipy
    from PySide6.QtWidgets import QApplication, QMessageBox

    ghost = repo / 'tools' / 'GHOST'
    sys.path[:0] = [str(ghost), str(repo)]
    from ghost_backend.ui.app import GhostMainWindow

    libs, near_available = native_check(ghost)
    app = QApplication([])
    window = GhostMainWindow()
    window.show()
    app.processEvents()
    tabs = window.workspace
    tab_names = [tabs.tabText(i) for i in range(tabs.count())]
    if 'Geometry' not in tab_names or 'Solver' not in tab_names:
        raise RuntimeError(f'Missing workspace tab: {tab_names}')

    geom = dest / 'notch.geo'
    shutil.copyfile(HERE / 'notch.geo', geom)
    export = dest / 'notch.grim'
    solver = window.solver_tab
    tabs.setCurrentWidget(solver)
    solver.cmb_units.setCurrentText('meters')
    solver.cmb_freq_mode.setCurrentIndex(0)
    solver.edit_freq_list.setText('2.5')
    solver.edit_elev_start.setText('0')
    solver.edit_elev_stop.setText('358')
    solver.edit_elev_step.setText('2')
    solver.edit_output.setText(str(export))
    solver.chk_export_after_solve.setChecked(True)
    if solver.cmb_mesh_workflow.currentData() != 'automatic' or solver.cmb_accuracy_target.currentData() != 'standard':
        raise RuntimeError('Expected the shipping Automatic and Standard defaults')
    dialogs = []
    # Error dialogs would block unattended Qt. Capture and report their contents.
    for severity in ('warning', 'critical'):
        setattr(QMessageBox, severity, lambda parent, title, message, *args: dialogs.append((title, message)))
    started = time.perf_counter()
    solver.edit_geo_path.setText(str(geom))
    solver.btn_run.click()
    while solver.job_is_running():
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()
    elapsed = time.perf_counter() - started
    if dialogs or not export.is_file():
        raise RuntimeError(f'No successful GUI export: {dialogs}, {solver.lbl_status.text()}')
    result = compare_export(export)
    rss = (psutil.Process().memory_info().peak_wset if sys.platform == 'win32'
           else __import__('resource').getrusage(0).ru_maxrss * 1024)
    result.update(gui_tabs=tab_names, qt_platform=app.platformName(), os=platform.platform(),
                  installed_or_visible_memory_gib=psutil.virtual_memory().total / 2**30,
                  python=platform.python_version(), pyside=PySide6.__version__, numpy=np.__version__,
                  scipy=scipy.__version__, native_libraries=libs, native_near_available=near_available,
                  geometry_load_to_export_s=elapsed, gui_process_peak_mib=rss / 2**20,
                  tolerance=FIELD_TOL, status=solver.lbl_status.text())
    result['passed'] = (near_available and result['quality_passed'] and result['mesh_certified']
                        and all(error <= FIELD_TOL for error in result['peak_relative_difference'].values()))
    (dest / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    window.close()
    if not result['passed']:
        raise RuntimeError(f'Validation failed, see {dest / "result.json"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path, help='Extracted repository root containing tools/GHOST')
    parser.add_argument('--output', type=Path, default=Path.cwd(), help='Parent folder for a fresh result directory')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.repo.resolve(), args.output.resolve())
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        dest = Path(tempfile.mkdtemp(prefix='ghost-notch-', dir=args.output.resolve()))
        print('Results:', dest, flush=True)
        source = args.repo / 'tools/GHOST/ghost_backend/twod/operators.py'
        normalized = source.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(normalized).hexdigest() != '5899ba0cf862ad156fc2607ce40f1b6dd6e80f725c20c29876ce8e6cc246004b':
            sys.exit('Unexpected operators.py: use the cfd8b3f release distribution.')
        start = time.perf_counter()
        cmd = [sys.executable, str(Path(__file__).resolve()), '--worker', '--repo', str(args.repo.resolve()),
               '--output', str(dest)]
        # Solver uses a QThread in this process; keep a parent timeout for the original stall.
        with (dest / 'console.log').open('w', encoding='utf8') as log:
            try:
                done = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=120)
            except subprocess.TimeoutExpired:
                sys.exit(f'FAIL after 120 seconds, see {dest / "console.log"}')
        print(f'Process launch to exit: {time.perf_counter() - start:.2f} s')
        if done.returncode:
            print((dest / 'console.log').read_text(encoding='utf8', errors='replace'))
            sys.exit(done.returncode)
        print((dest / 'result.json').read_text(encoding='utf8'))
