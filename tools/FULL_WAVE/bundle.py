"""Make a deterministic standalone working folder from the solver sources."""
from argparse import ArgumentParser
import ast
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile,ZipInfo

ROOT = Path(__file__).resolve().parent
ONLINE = 'https://github.com/14cole/20261028_GRIM/blob/codex/full-wave-solver/tools/FULL_WAVE/'
MODULES = """
__init__ __main__ agreement alignment angular assembly axial axis_cycle band_laws bevel blocked bonds boundary
checkpoint classic coordinates correction cuts cyclic dihedral direct disk displacement exodus files forecast frequency grid_boundary grid_data grid_symmetry h5mesh hierarchy
hybrid illumination interior interpolation loop_tree lowrank materials mean_field miter native neighbors octant orbits power prism_laws prisms projection proximity
reciprocal recurrence refinement regions remesh review screens selftest sheet_cells shield slots smooth solver
solids spatial subcell symmetry topology trace_law transmission_loops transparent volume volume_reuse
""".split()
EXAMPLES = """
band.json box.facet box.json coated.json fabric.json graded.json gradient_layer.json plate.facet
insert.facet insert.json prism.json resistance.csv sheet.json
""".split()
KERNEL = 'cells.c charge.c fields.c orbits.c packed.c remainder.c spatial.c spectrum.c batch.h integrals.h near.h vector.h widths.h'.split()
DOCS = ('README.md','SUPPORT.md','METHOD.md')


def source(name):
    """Normalize checkout line endings only for text."""
    path = ROOT/name
    if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f'Expected a local source file for {name}')
    data = path.read_bytes()
    if not name.endswith(('.dll','.so')):
        data = data.replace(b'\r\n',b'\n')
    return data


def check_imports(data):
    """Reject a missing local dependency, including imports inside solver paths."""
    modules = {Path(p).stem for p in data if p.startswith('fullwave/') and p.endswith('.py')}
    exports = set()
    for node in ast.parse(data['fullwave/__init__.py']).body:
        if isinstance(node,ast.ImportFrom):
            exports.update(a.asname or a.name for a in node.names)
    for name in sorted(modules):
        path = f'fullwave/{name}.py'
        for node in ast.walk(ast.parse(data[path],filename=path)):
            if isinstance(node,ast.ImportFrom) and node.level:
                if node.level!=1:
                    raise ValueError(f'{path} imports outside the standalone package')
                needed = ({node.module.split('.')[0]} if node.module else
                          {a.name for a in node.names}-exports)
                if needed-modules:
                    missing = ', '.join(sorted(needed-modules))
                    raise ValueError(f'{path} needs missing package modules {missing}. Update MODULES')


def content():
    # No wildcard over a working copy. Leave out local jobs, scratch,
    # references, generated outputs and developer tests.
    paths = (['fullwave/'+m+'.py' for m in MODULES]+
             ['fullwave/lib/'+p for p in ['wave.dll','wave.so','manifest.json']]+
             ['native/'+f for f in KERNEL+['build.py']]+
             ['examples/'+f for f in EXAMPLES]+list(DOCS)+['bundle.py'])
    data = {p:source(p) for p in paths}
    check_imports(data)
    files = json.loads(data['fullwave/lib/manifest.json'])['files']
    if set(files)!=set(KERNEL+['wave.so','wave.dll']):
        raise ValueError('Unexpected list in native manifest')
    for name,digest in files.items():
        prefix = 'fullwave/lib/' if name.startswith('wave.') else 'native/'
        if hashlib.sha256(data[prefix+name]).hexdigest()!=digest:
            raise ValueError(f'{name} does not match the native manifest')
    # The numerical record stays on GitHub. Keep all three main guides
    # readable offline while directing their evidence links to the checkout.
    def link(match):
        target = match[1]
        if '://' in target or target.split('#')[0] in data or target.startswith('#'):
            return match[0]
        return ']('+ONLINE+target+')'
    for name in DOCS:
        doc = data[name].decode('utf8')
        data[name] = re.sub(r'\]\(([^)\s]+)\)',link,doc).encode('utf8')
    data['START.txt'] = (
        'FULL_WAVE for 64-bit Linux and Windows\n\n'
        'Extract the whole folder first. Open a terminal here with 64-bit Python 3.11 or later.\n'
        'Read README.md and SUPPORT.md for input conventions, limits and accuracy checks.\n\n'
        'python -m pip install numpy scipy\n'
        'python -m fullwave.selftest\n'
        'python -m fullwave examples/box.json --plan\n'
        'python -m fullwave examples/box.json -o trial.grim\n\n'
        'The binary libraries are included. Building is optional.\n'
        'The test suites, benchmark data and review history stay in the full checkout.\n'
        'https://github.com/14cole/20261028_GRIM/tree/codex/full-wave-solver/tools/FULL_WAVE\n'
    ).encode('ascii')
    data['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data[k]).hexdigest()}  {k}\n'
                                 for k in sorted(data)).encode('ascii')
    return data


def build(path):
    path = Path(path)
    if path.suffix.lower()!='.zip':
        raise ValueError('Choose a .zip output path')
    data = content()
    path.parent.mkdir(parents=True,exist_ok=True)
    # Use stored entries for byte equality across zlib builds.
    out = NamedTemporaryFile(dir=path.parent,prefix='.bundle-',delete=False)
    try:
        with out,ZipFile(out,'w') as z:
            for name,value in sorted(data.items()):
                info = ZipInfo('FULL_WAVE/'+name,date_time=(1980,1,1,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644<<16
                z.writestr(info,value)
        os.replace(out.name,path)
    finally:
        Path(out.name).unlink(missing_ok=True)
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path,nargs='?',default=Path('scratch/FULL_WAVE.zip'))
    arg = p.parse_args()
    try:
        print(build(arg.zip),' ',arg.zip,sep='')
    except (ValueError,OSError) as exc:
        raise SystemExit(f'Cannot bundle the solver. {exc}')
