"""D5. Generate an untracked, temporary GRIM copy, compare, discard.
Usage: python extract.py PATH_TO_SPARSE_GRIM. Run outside GRIM and the branch.
No source code is stored by this script in the review branch.
"""
import copy, ast, json, os, shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path
from collections import Counter

METHODS = set("""
selected_frequencies select_frequencies _set_azimuth_band_available
_cut_combos _remember_cut _remember_frequencies _match_wanted_frequencies
_note_left_out_frequencies _remember_band_mode _remember_band
_active_selection_notices _update_selection_notice
_refresh_availability _refresh_selectors _match_axis_values _set_axis_combo
_set_polarization_combo _sync_azimuth_band_axis _set_frequency_choices
_display_axis_values _select_first_frequencies
""".split())
HELPERS=set("""_plain_scalar _physical_angle_sample_count _fit_azimuth_band
_format_number _format_axis_value _format_frequency_value""".split())
CONSTANTS={'_INITIAL_AZIMUTH_FREQUENCY_COUNT','_MAX_AZIMUTH_REPORT_FREQUENCIES','_AXIS_VALUE_ROLE'}

def move(path):
    src=path.read_text()
    rows=src.splitlines(keepends=True)
    tree=ast.parse(src)
    gui=next(n for n in tree.body if isinstance(n,ast.If) and isinstance(n.test,ast.Name) and n.test.id=='GUI_AVAILABLE')
    cls=next(n for n in gui.body if isinstance(n,ast.ClassDef) and n.name=='PptWorkspace')
    methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in METHODS]
    helpers=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in HELPERS]
    constants=[n for n in tree.body+gui.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None) in CONSTANTS]
    assert len(methods)==len(METHODS) and len(helpers)==len(HELPERS) and len(constants)==len(CONSTANTS)
    def take(node):
        first=min(n.lineno for n in [node,*getattr(node,'decorator_list',[])])-1
        end=node.end_lineno
        val=textwrap.dedent(''.join(rows[first:end]))
        while end<len(rows) and not rows[end].strip():
            end+=1
        rows[first:end]=['']*(end-first)
        # Keep Qt registrations in the class's original order. Delegate
        # only the implementation, never inherit two decorated slots.
        if node in methods and any(isinstance(dec,ast.Call) and getattr(dec.func,'id',None)=='Slot'
                                   for dec in node.decorator_list):
            shell=copy.deepcopy(node)
            args=[] if shell.args.vararg is None else [ast.Starred(value=ast.Name(shell.args.vararg.arg,ast.Load()),ctx=ast.Load())]
            assert len(shell.args.args)==1 and not shell.args.kwonlyargs
            shell.body=[ast.Return(ast.Call(ast.Attribute(ast.Call(ast.Name('super',ast.Load()),[],[]),node.name,ast.Load()),args,[]))]
            rows[first]=textwrap.indent(ast.unparse(shell),'        ')+'\n\n'
            val=''.join(val.splitlines(keepends=True)[node.lineno-first-1:])
            node.decorator_list=[]
        return val
    chunks=[take(n) for n in constants+helpers]
    chunks.append('class CutSelectionMixin:\n'+'\n'.join(textwrap.indent(take(n),'    ') for n in methods))
    body='\n'.join(chunks)
    # Carry only imports referenced by the extracted definitions.
    names={n.id for n in ast.walk(ast.parse(body)) if isinstance(n,ast.Name)}
    imports=[]
    for n in tree.body+[imp for block in tree.body if isinstance(block,ast.Try) for imp in block.body]:
        if not isinstance(n,(ast.Import,ast.ImportFrom)):
            continue
        keep=[a for a in n.names if (a.asname or a.name) in names or a.name=='annotations']
        if keep:
            n.names=keep
            imports.append(ast.unparse(n))
    new='\n'.join(imports)+'\n\n'+body
    rows[cls.lineno-1]=('    from .cuts import CutSelectionMixin, _MAX_AZIMUTH_REPORT_FREQUENCIES\n\n'+
        rows[cls.lineno-1].replace('(','(CutSelectionMixin, ',1))
    changed=''.join(rows)
    generated=ast.parse(new)
    defs={n.name:n for n in ast.walk(generated) if isinstance(n,ast.FunctionDef)}
    for node in methods+helpers:
        assert ast.dump(defs[node.name])==ast.dump(node),node.name
    depend={n.attr for m in methods for n in ast.walk(m) if isinstance(n,ast.Attribute) and
            isinstance(n.value,ast.Name) and n.value.id=='self'}-METHODS
    path.with_name('cuts.py').write_text(new)
    path.write_text(changed)
    print('lines original/workspace/cuts:',len(rows),len(changed.splitlines()),len(new.splitlines()))
    print('unchanged method/helper trees:',len(methods),len(helpers),'host names:',len(depend),sorted(depend))
    return path.with_name('cuts.py')

def main():
    root=Path(sys.argv[1]).resolve()
    assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()=='86a884201a89e25cbbef3b55376a9099884b41f6'
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        variant=folder/'detached'
        shutil.copytree(root,variant,ignore=shutil.ignore_patterns('.git','tests','__pycache__'))
        module=move(variant/'GRIM_Backend/reports/workspace.py')
        def run(directory,tag,control=False):
            report=folder/(tag+'.json')
            env=dict(os.environ,PYTHONPATH=str(directory),PYTHONDONTWRITEBYTECODE='1',
                     QT_QPA_PLATFORM='offscreen',OPENBLAS_NUM_THREADS='1')
            subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('compare.py').resolve()),
                            str(report),str(directory),'control' if control else 'complete'],
                           cwd=folder,env=env,check=True)
            return json.loads(report.read_text())
        baseline=run(root,'original')
        result=run(variant,'moved')
        assert len(result)==len(baseline)
        for i,(before,after) in enumerate(zip(baseline,result)):
            if i==0:
                print('Python method signatures and Qt entries:',len(before['signatures']),len(before['meta']))
                print('Qt metadata differences:',[(i,l,r) for i,(l,r) in enumerate(zip(before['meta'],after['meta'])) if l!=r])
            if before!=after:
                raise AssertionError((i,before['stage'],[k for k in before if before[k]!=after.get(k)]))
        print('identical records:',len(result),'fields:',Counter(k for r in result for k in r))
        print('outcome counts:',Counter(r.get('outcome') for r in result))
        print('identical PNG files:',sum(len(r.get('png',[])) for r in result))
        tree=ast.parse(module.read_text())
        target=next(node for node in tree.body if isinstance(node,ast.Assign) and
                    node.targets[0].id=='_INITIAL_AZIMUTH_FREQUENCY_COUNT')
        target.value=ast.Constant(5)
        module.write_text(ast.unparse(tree))
        spoiled=run(variant,'control',True)
        assert spoiled[0]['recipe']!=baseline[0]['recipe']
        assert spoiled[0]['plan']!=baseline[0]['plan']
        assert spoiled[0]['png']!=baseline[0]['png']
        print('changed first frequency count detected in setup, plan, PNG files')

if __name__=='__main__':
    main()
