"""End-to-end cancellation on a band mesh, partial recovery and GRIM reloading."""
from argparse import ArgumentParser
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from fullwave.__main__ import main as cli
from fullwave.review import read
from .metrics import report
from .spectrum import errors
from .test_files import ROOT


STAGES = ('direct','stop','restart','sparse','complete','damaged')


def run(path,stage):
    sys.path[:0] = [str(ROOT),str(ROOT/'tools/GHOST')]
    from GRIM_Backend.datasets.grid import RcsGrid
    n = json.loads((path/'job.json').read_text(encoding='utf8'))['frequencies']['count']
    cache = path/'finished'
    output = path/(stage+'.grim')
    stop = path/'stop'
    prior = b'old results are preserved'
    output.write_bytes(prior)
    stop.unlink(missing_ok=True)
    args = [str(path/'job.json'),'-o',str(output),'--stop-file',str(stop)]
    if stage!='direct':
        args += ['--resume',str(cache)]

    def index(paths):
        return {int(p.stem.split('-')[-1]):p for p in paths}
    files = index(cache.glob('*.grim'))
    if stage=='sparse':
        assert len(files)==n
        for i in (0,4,5,7,10,n-1):
            files[i].rename(path/f'missing-{i}.grim')
    elif stage=='damaged':
        # Another valid grid from this job at the wrong index.
        files[3].write_bytes(files[2].read_bytes())

    class Log(StringIO):
        saved = reused = planned = 0
        request = None

        def write(self,message):
            if message.startswith("Saved completed frequency"):
                self.saved += 1
            if message.startswith("Reusing completed frequency"):
                self.reused += 1
            if " sectors. Estimated " in message:
                self.planned += 1
            if stage=='stop' and self.saved==5 and self.planned==12 and self.request is None:
                stop.touch()
                self.request = perf_counter()
            return super().write(message)

    log = Log()
    with redirect_stderr(log), redirect_stdout(StringIO()):
        start = perf_counter()
        code = cli(args)
        end = perf_counter()
    assert not list(path.rglob('*.tmp'))
    files = index(cache.glob('*.grim'))
    if cache.exists():
        assert len(files)==len(list(cache.iterdir()))
    stats = dict(stage=stage, cli_s=end-start, code=code, saved=log.saved, reused=log.reused,
                 checkpoints=len(files), bytes=sum(f.stat().st_size for f in files.values()))
    if stage in ('stop','damaged'):
        assert output.read_bytes()==prior,log.getvalue()[-2000:]
        if stage=='stop':
            assert log.request and code==130 and sorted(files)==list(range(5)),log.getvalue()
            stats['stop_s'] = end-log.request
        else:
            assert code==2 and 'Invalid checkpoint' in log.getvalue(),log.getvalue()
        return report('preserved',start,**stats)
    assert code==0,log.getvalue()
    assert (log.saved,log.reused)==dict(direct=(0,0),restart=(n-5,5),sparse=(6,n-6),
                                         complete=(0,n))[stage]
    full = RcsGrid.load(str(output))
    data = read(output,refined=True)
    truth_file = path/'direct.grim'
    truth = read(truth_file,refined=True)
    a,e,f,p = data.axes
    assert data.field.shape==(360,3,n,4) and full._storage_domain=='raw_field'
    assert data.conventions==truth.conventions
    for x,y,z in zip(data.axes,truth.axes,
                     (full.azimuths,full.elevations,full.frequencies,full.polarizations)):
        np.testing.assert_array_equal(x,y)
        np.testing.assert_array_equal(x,z)
    np.testing.assert_array_equal(full._complex,data.field)
    np.testing.assert_allclose(full.rcs_power,4.*np.pi*abs(data.field)**2,rtol=1.e-12,atol=1.e-25)
    with np.load(output,allow_pickle=False) as now, np.load(truth_file,allow_pickle=False) as direct:
        db = abs(now['full_wave_change_db']-direct['full_wave_change_db'])
    assert len(data.diagnostics)==len(f)
    assert sum(x.get('resumed',False) for x in data.diagnostics)==log.reused
    for x,y in zip(data.diagnostics,truth.diagnostics):
        for key in ('dof','ghz','alerts','frequency_policy'):
            if key in y:
                assert x[key]==y[key]
    diff = float(abs(truth.delta-data.delta).max())
    stats.update(shape=list(data.field.shape),out_bytes=output.stat().st_size,
                 delta_m=diff,db_max=float(db.max()),meshes=sum(
                     not t['mesh_reused'] for d in data.diagnostics if not d.get('resumed',False)
                     for t in (d,d['coarser'])),
                 worst_residual=max(d['relative_residual'] for d in data.diagnostics),
                 direct_change=errors(data.field-data.delta,data.field,f,a,e),
                 **errors(data.field,truth.field,f,a,e))
    assert stats['peak_relative']<1.e-11 and diff<1.e-11
    if stage=='complete':
        assert stats['meshes']==0
        with np.load(output,allow_pickle=False) as now, np.load(path/'sparse.grim',allow_pickle=False) as full_cache:
            for name in ('rcs_complex','full_wave_change_db','full_wave_change_complex'):
                np.testing.assert_array_equal(now[name],full_cache[name])
    report('loaded',start,**stats)


def sweep(small=False):
    body = json.loads(Path('examples/band.json').read_text(encoding='utf8'))
    body['mesh'] = str(Path('examples',body['mesh']).resolve())
    law = body['blocks']['*']
    law['sheet'] = str(Path('examples',law['sheet']).resolve())
    body['frequencies']['count'] = 17 if small else 33
    body['elevations'] = [11.,39.,58.]
    body['options'] = dict(quality='survey',threads=4,verify=True,band_mesh=True)
    if small:
        body['options'].update(minimum=32,threads=1)
    with TemporaryDirectory() as name:
        path = Path(name)
        (path/'job.json').write_text(json.dumps(body),encoding='utf8')
        for stage in STAGES:
            subprocess.run([sys.executable,'-m','checks.restart',str(path),stage],check=True)


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('path',type=Path,nargs='?')
    parser.add_argument('stage',choices=STAGES,nargs='?')
    parser.add_argument('--small',action='store_true')
    args = parser.parse_args()
    if args.path is None:
        sweep(args.small)
    else:
        run(args.path,args.stage)
