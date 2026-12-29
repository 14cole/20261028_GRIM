"""One-at-a-time source mutations in an isolated copy. See cases/t11_plan.md."""
import ast,importlib,json,sys,time,types,unittest,subprocess,os
from pathlib import Path
import numpy as np
base=Path("out/t11")
root=(base/'src/tools/FREDDY').resolve()
subprocess.run([sys.executable,'-c',"import sys;sys.path.insert(0,'src/tools/FREDDY');import ibc.compute; print('baseline',ibc.compute.__file__)"],check=True)
sys.path[:0]=[str(root),str(root/'tests')]
import ibc.compute as c
print('test copy',c.__file__,flush=True)
assert Path(c.__file__).resolve().is_relative_to(root)
def flatten(x):
    for t in x:
        if isinstance(t,unittest.TestSuite):yield from flatten(t)
        else:yield t
def tests(names):
    return list(flatten(unittest.defaultTestLoader.loadTestsFromNames(names)))
def run(t):
    res=unittest.TestResult()
    t.run(res)
    return res
import warnings,copy
warnings.filterwarnings('ignore',category=RuntimeWarning)
suites={
 'core':['test_stack_solver'],
 'mix':['test_mixing','test_particle_shape'],
 'grid':['test_inverse_design.BlockKernel.test_quarter_wave_resonance_is_finite','test_studies','test_inverse_design.LongStacks'],
 'search':['test_worst_case.Search','test_worst_case.Pages','test_worst_case.Decisions.test_per_layer_design_that_fails_between_the_cases'],
 'row':['test_handoff.RefinedRows','test_handoff.StackRows'],
}
functions={
'core':('compute','ambient_wave_impedance prepare_layer_wave_terms_many compute_stack_impedance_many _scaled_layer_matrix_many _transmission_from_scaled_chain_many _db_from_mag_many _db_from_power_many _cascade_chain_terms compute_angle_metrics_many interp_complex_many _relative_kz_squared'),
'mix':('compute','_combine_columns'),
'grid':('inverse_kernel','InverseGridKernel._reflection_db'),
'search':('worst_case','Scattering.__call__'),
'row':('impedance_rows','_reflection')}
def mutations(group):
    module,funcs=functions[group]
    mod=importlib.import_module('ibc.'+module)
    src=Path(mod.__file__).read_text()
    root=ast.parse(src)
    repl={ast.Add:ast.Sub,ast.Sub:ast.Add,ast.Mult:ast.Div,ast.Div:ast.Mult}
    for name in funcs.split():
        owner=mod
        container=root
        for bit in name.split('.'):
            fn=getattr(owner,bit)
            node=next(x for x in container.body if getattr(x,'name',None)==bit)
            container=node
            owner=fn
        for op in ast.walk(node):
            if not isinstance(op,ast.BinOp) or type(op.op) not in repl: continue
            if group=='search' and not 137<=op.lineno<=163:continue
            orig=ast.unparse(op)
            if len(orig)>135:continue
            old=op.op
            op.op=repl[type(old)]()
            new=ast.unparse(op)
            code=compile(ast.Module([node],[]),mod.__file__,'exec')
            target=next(x for x in code.co_consts if isinstance(x,types.CodeType))
            op.op=old
            yield module,op.lineno,name,orig,new,fn,'__code__',target
    if group=='core':
        for name,old,new in (('cascade_input_impedance','ai * z_next + bi','ai * z_next - bi'),('cascade_abcd','a * bi + b * di','a * bi - b * di'),('cascade_abcd','a * bi + b * di','a * bi + b * di * 1.02'),('cascade_input_impedance','kz, layer.thickness_m * thickness_scale','kz, layer.thickness_m * thickness_scale * 1.01'),('interp_complex_many','xp_arr, fp_arr.imag','xp_arr, fp_arr.imag * 0.95'),('interp_complex_many','xp_arr, fp_arr.real','xp_arr, fp_arr.real * 1.01')):
            func=next(x for x in root.body if getattr(x,'name',None)==name)
            idx=src.index(old,src.index('def '+name+'('))
            assert src.count('\n',0,idx)+1<=func.end_lineno
            code=compile(src[:idx]+new+src[idx+len(old):],mod.__file__,'exec')
            target=next(x for x in code.co_consts if isinstance(x,types.CodeType) and x.co_name==name)
            yield module,src.count('\n',0,idx)+1,name,old,new,getattr(mod,name),'__code__',target
    constants={'row':{'PROBES':3,'OPEN_CIRCUIT':100*c.ETA0,'PHASE_STEP':.4,'ROW_TOLERANCE':.02},'search':{'LAST_STEP':1/32,'STARTS':2,'START_DISTANCE':.75}}
    for key,new in constants.get(group,{}).items():
        line=next(i for i,l in enumerate(src.splitlines(),1) if key in l.split('=')[0])
        yield module,line,key,str(getattr(mod,key)),str(new),mod,key,new
def drive(group):
    refs=[]
    for t in tests(suites[group]):
        tic=time.process_time()
        result=run(t)
        print('base',t.id(),round(time.process_time()-tic,3),flush=True)
        if not result.wasSuccessful():raise ValueError((result.errors+result.failures)[0][-1])
        assert not result.skipped
        refs.append((time.process_time()-tic,t.id()))
    order=[k for _,k in sorted(refs)]
    for idx,(module,line,name,old,new,owner,attr,target) in enumerate(mutations(group)):
        original=getattr(owner,attr)
        setattr(owner,attr,target)
        try:
            killed=None
            for t in tests(order):
                res=run(t)
                if not res.wasSuccessful():
                    killed=t.id()
                    break
            print(json.dumps(dict(group=group,index=idx,module=module,line=line,name=name,old=old,new=new,killed=killed)),flush=True)
        finally:setattr(owner,attr,original)
if __name__=='__main__':
    for group in sys.argv[1:]:drive(group)
