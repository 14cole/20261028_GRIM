"""Read the shipped CLI sweep with GRIM and compare with direct field grids."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from fullwave.__main__ import grid,main as cli
from fullwave.review import read
from .metrics import report
from .spectrum import errors
from .test_files import ROOT


def example(mode):
    sys.path[:0] = [str(ROOT),str(ROOT/'tools/GHOST')]
    from GRIM_Backend.datasets.grid import RcsGrid
    example = Path('examples/band.json')
    body = json.loads(example.read_text(encoding='utf8'))
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    output = folder/f'band-{mode}.grim'
    idx = np.unique(np.rint(np.linspace(0,len(grid(body['frequencies']))-1,9)).astype(int))
    with TemporaryDirectory() as temp:
        source = example
        if mode in ('direct','standard','fine'):
            # Keep the original relative material and mesh paths.
            for item in [body['mesh'],body['blocks']['*']['sheet']]:
                copyfile(example.parent/item,Path(temp)/item)
            options = body['options']
            del options['frequency_tolerance']
            options.update(angular_interpolation=False,band_mesh=True)
            if mode!='direct':
                options.update(quality=mode)
                body['frequencies'] = grid(body['frequencies'])[idx].tolist()
            source = Path(temp)/'band.json'
            source.write_text(json.dumps(body),encoding='utf8')
        args = [str(source),'-o',str(output)]
        start = perf_counter()
        with redirect_stdout(StringIO()) as text:
            rc = cli(args+(['--plan'] if mode=='plan' else []))
        elapsed = perf_counter()-start
        if rc:
            raise RuntimeError(f'CLI returned status {rc}')
        if mode=='plan':
            plans = json.loads(text.getvalue())
            return report('cli_plan',start,mode=mode,count=len(plans),
                          direct_seconds=sum(d['estimated_seconds'] for d in plans),
                          peak_bytes=max(d['estimated_bytes'] for d in plans),
                          meshes=sum(not d['mesh_reused'] for d in plans),
                          dof=sorted({d['dof'] for d in plans}))
        assert Path(text.getvalue().strip())==output
        loaded = RcsGrid.load(str(output))
        stored = read(output)
        az,el,f,p = stored.axes
        for key,saved,axis in zip(('azimuths','elevations','frequencies'),(az,el,f),
                                  (loaded.azimuths,loaded.elevations,loaded.frequencies)):
            np.testing.assert_array_equal(grid(body[key]),saved)
            np.testing.assert_array_equal(saved,axis)
        np.testing.assert_array_equal(p,['VV','HH','VH','HV'])
        np.testing.assert_array_equal(loaded.polarizations,p)
        assert loaded._storage_domain=='raw_field'
        np.testing.assert_array_equal(loaded._complex,stored.field)
        np.testing.assert_allclose(loaded.rcs_power,4.*np.pi*abs(stored.field)**2,
                                   rtol=1.e-12,atol=1.e-25)
        direct = [r for r in stored.diagnostics if r['algorithm']!='interpolated']
        assert len(stored.diagnostics)==len(f)
        assert stored.field.shape==(len(az),len(el),len(f),4)
        if mode=='direct':
            a,b = stored.field,stored.field
        else:
            control = read(folder/'band-direct.grim')
            assert stored.conventions==control.conventions
            for own,orig in zip((az,el,p),(*control.axes[:2],control.axes[3])):
                np.testing.assert_array_equal(own,orig)
            if mode=='joint':
                np.testing.assert_array_equal(f,control.axes[2])
                a,b = stored.field,control.field
            else:
                np.testing.assert_array_equal(f,control.axes[2][idx])
                a,b = control.field[:,:,idx],stored.field
        report('cli_grid',start,mode=mode,cli_s=elapsed,shape=list(stored.field.shape),
               path=str(output),file_bytes=output.stat().st_size,options=body['options'],
               direct=len(direct),meshes=sum(not d['mesh_reused'] for d in direct),
               dof=sorted({d['dof'] for d in direct}),conventions=stored.conventions,
               alerts=sorted({a for d in stored.diagnostics for a in d['alerts']}),
               residual=max(d['relative_residual'] for d in direct),
               **errors(a,b,f,az,el))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('mode',choices=['plan','direct','joint','standard','fine'])
    example(parser.parse_args().mode)
