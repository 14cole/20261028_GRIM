import sys,os,inspect,importlib,json
from pathlib import Path
base=Path(os.environ.get('BUILD','src')).resolve()
sys.path[:0]=[str(base/'tools/FREDDY'),str(base),str(Path('src').resolve())]
from ibc import compute as C
print(C.__file__,flush=True)
assert Path(C.__file__).is_relative_to(base)
from ref.fields import *
def api(mod,pattern=''):
    import re
    mod=importlib.import_module(mod)
    for name,f in vars(mod).items():
        if not name.startswith('_') and getattr(f,'__module__',None)==mod.__name__ and callable(f) and re.search(pattern,name):
            try:print(name,inspect.signature(f))
            except ValueError:pass
if __name__=='__main__' and sys.argv[1]=='api':
    for s in sys.argv[2:]:api(*s.split(':'))
def loaded(L):
    return [C.LoadedLayer(d,False,0,C.ConstantMaterial(e,m) if d else None,None,not d,0 if d else e) for d,e,m in L]
def metric(g):
    def amp(key):
        return 10**(np.asarray(g[key+'_loss_db'])/20)*np.exp(1j*np.radians(g[key+'_phase_deg']))
    return np.array([amp('air'),amp('insertion'),amp('metal'),10**(np.asarray(g['air_absorption_db'])/10),10**(np.asarray(g['metal_absorption_db'])/10)])
def A():
    errors=[]
    phases=[]
    losses=[]
    for name,L,f,a,p in stacks():
        y=results(L,f,a,p)
        h=loaded(L)
        for many in (True,False):
            try:
                g=C.compute_angle_metrics_many([f],a,h,p.lower()) if many else C.compute_angle_metrics(f,a,h,p.lower())
                got=metric(g).ravel()
                de=max(abs(got-y))
                if a==0:
                    for b,index in [('pec',2),('air',0)]:
                        z=C.compute_stack_impedance_many([f],h,b)[0] if many else C.compute_stack_impedance(f,h,b)
                        de=max(de,abs((z-eta)/(z+eta)-y[index]))
                dt=abs(db(got[1])-db(y[1])) if abs(y[1])>1e-8 else 0
                if abs(y[1])>1e-8:
                    phases.append(abs(np.angle(got[1]/y[1],deg=True)))
                    losses.append(dt)
                if not (de<=1e-6 and dt<=1e-4):print('FAIL',name,a,p,many,de,dt,got[:3],y[:3])
                else:errors.append(de)
            except Exception as ex:print('REJECT',name,a,p,many,str(ex)[:100])
    print('A passes/max',len(errors),max(errors,default=None),'phase/dB max',max(phases),max(losses))
if __name__=='__main__' and sys.argv[1]=='A':A()
def export(label,d,e,m,fs):
    from decimal import Decimal
    from ibc.batch import export_pec_ibc_thickness_batch,IbcBatchItem
    path=Path('out/'+label+'.csv').absolute()
    item=IbcBatchItem(Decimal(str(d/.0254)),'in',d/.0254,path)
    export_pec_ibc_thickness_batch([item],loaded([(d,e,m)]),0,fs)
    data=np.loadtxt(path,skiprows=1,delimiter=',',ndmin=2)
    return data[:,0]*1e-9,data[:,1]+1j*data[:,2]
def B():
    from ref.body import spectra,shells,back
    from ibc.ghost_coating import assess_scalar_coating
    for name,d,e,m,f,y in spectra():
        fs=[f[0],f[-1]]
        try:
            x,z=export(name,d,e,m,fs)
            r=assess_scalar_coating(fs,loaded([(d,e,m)]))
            zz=np.interp(f,x,z)
            de=abs((zz-eta)/(zz+eta)-y)
            print(name,len(x),r['export_rows_reflection_error_max'],de.max(),f[de.argmax()],str(r)[-245:])
        except Exception as ex:print(name,ex)
    err=[]
    for shape,x,d,e,m,z,truth,model in shells():
        _,w=export('body',d/k/10,e,m,[10])
        approx=back(shape,x,d,e,m,w[0]/eta)
        err.append(abs(db(approx)-db(model)))
        if abs(db(approx)-db(truth))>3:print('BODY',shape,x,d,e,m,db(approx)-db(truth))
    print('body vs analytical z max dB',max(err))
if __name__=='__main__' and sys.argv[1]=='B':B()
rules=dict(MG='maxwell-garnett',B='bruggeman',L='looyenga',log='log',parallel='linear',series='harmonic')
def mixes():
    from ref.mix import recipes,depol
    from ibc.particle_shape import depolarization_factor
    errors=[]
    for a,b,w,how,y in recipes():
        try:
            g=C.combine_mix([10],[[a],[b]],[[a],[b]],[1-w,w],rules[how])
            delta=max(abs(g.eps_r[0]-y),abs(g.mu_r[0]-((1-w)*a+w*b if how=='series' else y)))
            if delta>1e-7:print('FAIL',a,b,w,how,y,g)
            else:errors.append(delta)
        except Exception as ex:print('REJECT',a,b,w,how,str(ex)[:100])
    print('C passes/max',len(errors),max(errors,default=None))
    for r in [.01,.1,1,10,100]:print('N',r,depolarization_factor(r)-depol(r)[0])
    print(C.weight_fractions_from_volume([.75,.25],[1,3]))
if __name__=='__main__' and sys.argv[1]=='C':mixes()
def handoff():
    sys.path.insert(0,str(base/'tools/GHOST'))
    from ghost_backend.twod.geometry import _load_impedance_csv
    from GRIM_Backend.po.calculation.coated_skin import skin_impedance,reflection
    for name,f,d in [('null',None,.005),('alias',1.015625,32*np.pi/k/2),('loss',10.9288,.003),('sharp',8.37637,.015)]:
        path='out/'+name+'.csv'
        table=_load_impedance_csv(path)
        x=table.freqs_ghz
        z=table.values
        if f is None:
            i=np.where((z.imag[:-1]>0)&(z.imag[1:]<0))[0][0]
            f=x[i]-(x[i+1]-x[i])*z[i].imag/(z[i+1]-z[i]).imag
            print(x[i:i+2],z[i:i+2])
        w=table.sample(f)
        e=dict(loss=4-.35j,sharp=9-.0002j).get(name,4)
        ref=ode([(d,e,1)],f,pec=True)[0]
        po=-reflection(skin_impedance(path,[f]),1)[0][0]
        print(name,f,w,(w-eta)/(w+eta),po,ref,abs(po-ref))
if __name__=='__main__' and sys.argv[1]=='handoff':handoff()
def search():
    from ibc.design_search import run_mix_search,MixSearchRequest
    from ref.grid import F
    rows=json.load(open('cases/search.json'))
    for how in ['MG','parallel','series','log','L']:
        for d in [.001,.002,.004,.007]:
            # retain at least 5% host for MG
            best=min((v[4],v[2]/20) for v in rows if v[:2]==[how,d] and (how!='MG' or v[2]!=20))
            cfg=dict(angles=[0],wave_pol='te',metric_key='metal_loss_db',direction='at_most',target=-5,unit='dB')
            request=MixSearchRequest(C.UncertaintyConfig(False,0,0,0),[dict(file=str(i),density=1,parts=1) for i in range(2)],F,rules[how],False,True,None,d/.0254,cfg,'worst',611081,[.05 if how=='MG' else 0,0],[1,.95 if how=='MG' else 1],80,3,True)
            def read(path):return C.MaterialTable(F,[[2-.05j,13-4j][int(str(path))]]*5,[1]*5)
            candidates,_,msg=run_mix_search(request,read_table=read,build_display=lambda *a,**kw:None)
            v=candidates[0]
            print(how,d,best,v.fractions[1],v.score_db-5,v.score_db-5-best[0])
if __name__=='__main__' and sys.argv[1]=='search':search()
def setup():
    from ref.grid import mat
    configs=[C.LayerConfig(d,False,'','',0,inv_t_min_in=.02,inv_t_max_in=.10,inv_t_accuracy_in=.02,material_source='constant',constant_eps_real=e.real,constant_eps_imag=e.imag,constant_mu_real=m.real,constant_mu_imag=m.imag) for d,(e,m) in zip([.04,.08],mat)]
    return configs,loaded([(d*.0254,e,m) for d,(e,m) in zip([.04,.08],mat)])
cfg=C.UncertaintyConfig(True,10,20,5)
def edge():
    from ibc.particle_shape import ParticleShape as P
    from ref.mix import depol,brugg
    for how,b,w in [('maxwell-garnett',-2,.25),('maxwell-garnett',-2,0),('log',-3,0),('looyenga',-3,0),('bruggeman',-8,2/27),('bruggeman',-8-1e-12j,2/27)]:
        try:print(how,b,w,C.combine_mix([10],[[1],[b]],[[1],[1]],[1-w,w],how).eps_r)
        except ValueError as ex:print(how,b,w,ex)
    for kind,r in [('fiber',10),('flake',.1)]:
        u,v=depol(r)
        for orient in ['random','in-plane']:
            a,b,w=2-.1j,12-2j,.25
            L=[u,v,v] if orient=='random' else ([v] if kind=='flake' else [u,v])
            loc=np.mean([a/(a+l*(b-a)) for l in L])
            mg=((1-w)*a+w*loc*b)/(1-w+w*loc)
            shape=P(kind,10,orient)
            for how in ['maxwell-garnett','bruggeman']:
                try:
                    x=C.combine_mix([10],[[a],[b]],[[1],[1]],[1-w,w],how,[shape,shape]).eps_r[0]
                    print(kind,orient,how,abs(x-(mg if how=='maxwell-garnett' else brugg(a,b,w,L))))
                except ValueError as ex:print(ex)
    from ibc.io import constant_material_from_layer
    c=setup()[0][0]
    c.constant_eps_imag=.1
    try:print(constant_material_from_layer(c))
    except ValueError as ex:print(ex)
    for mu in [1,1.01,1.1]:
        for axis,p,scale in [(0,'te',1),(90,'te',1),(45,'te',1),(90,'tm',1),(0,'te',1.3)]:
            T=lambda e:C.MaterialTable([8,12],[e]*2,[mu]*2)
            h=[C.LoadedLayer(.002,True,axis,T(3),T(6))]
            try:
                vals=metric(C.compute_angle_metrics_many([10],60,h,p,mu_scale=scale)).ravel()
                print(mu,axis,p,scale,max(abs(vals-results([(.002,3 if axis==0 else 6,mu*scale)],10,60,p.upper()))))
            except ValueError as ex:print(mu,axis,p,scale,str(ex)[:55])
if __name__=='__main__' and sys.argv[1]=='edge':edge()
def D():
    from ibc import design_search as ds,ui_options as ui,robust_design as rd
    from ref.grid import F,point
    from scipy.stats import qmc
    table=np.array(json.load(open('cases/grid.json')))
    for i,mode in enumerate(ui.INVERSE_SCORE_MODE_OPTIONS):
        configs,h=setup()
        if i>=3:
            for c in configs:c.tolerances={'thickness':dict(bound=10)}
        req=ds.InverseSearchRequest(configs,F,[0],'te',cfg if i<3 else C.UncertaintyConfig(False,0,0,0),mode,None,ds.DesignGrid(configs),25,'8-12',0,0,-5)
        run=lambda stop=lambda:False,progress=lambda *a:None:ds.run_inverse_search(req,stop_requested=stop,progress=progress)
        (rows,*_),completed=run()
        delta=[]
        if i>=3:
            # add exact sampling coordinates for this implementation to the precommitted 3x3 experiment
            s=rd.ROBUST_DEFAULTS
            interior=2*qmc.Sobol(2,seed=s['seed']).random(s['samples'])-1
        for v in rows:
            t=np.array(v.thickness_in)
            line=table[np.linalg.norm(table[:,:2]-t,axis=1)<1e-9][0]
            if i<3:expect=line[5+i]
            else:
                peak=np.array([point(t*(1+.1*q)).max() for q in interior])
                expect=max(line[8],peak.max()+5) if i==3 else 100*np.mean(peak>-5)
            delta.append((v.score_db,expect))
        arr=np.array(delta)
        print(mode,len(rows),'max error',max(abs(arr[:,0]-arr[:,1])),'regret',arr[0,1]-arr[:,1].min(),rows[0].thickness_in,arr[0])
        if i==4:
            state=[]
            _,cp=run(lambda:len(state)>=7,lambda *a:state.append(a))
            print('stop',cp['next_index'])
            from dataclasses import replace
            req=replace(req,checkpoint=cp)
            print('resume equals',run()[1]['score_rows']==completed['score_rows'])
            req=replace(req,requirement_db=-4)
            try:run();print('FAIL stale')
            except ValueError as ex:print(ex)
if __name__=='__main__' and sys.argv[1]=='D':D()
def E():
    from ref.grid import point,mat
    from ibc import thickness_envelopes as th,uncertainty as un
    configs,h=setup()
    r=th.run_thickness_envelopes(h,configs,dict(th.SETUP_DEFAULTS,f_step='1',a_stop='60',a_step='60'))
    for panel in r['panels']:
        vals=np.array([[[point(th.case_thicknesses(r,panel,i),angle=a,pol=p) for a in [0,60]] for p in ['TE','TM']] for i in range(panel['cases'])])
        print('cases',len(vals))
        for op,which in [('min','best'),('max','worst')]:
            y=getattr(vals,op)(axis=0)
            j=panel[op+'_case_index']
            witness=np.take_along_axis(vals,j[None],axis=0)[0]
            winner=panel[which+'_stack']
            print(op,np.max(abs(y-panel[op+'_db'])),np.max(abs(y-witness)),winner['thicknesses_in'],winner['worst_reflection_db']-getattr(vals.max(axis=(1,2,3)),op)())
    h=loaded([(.0254*d,e,m) for d,(e,m) in zip([.24,.16],mat)])
    b=un.impedance_envelope([10],h,'pec',cfg)
    print(b['reflection_bounds'],b['refinement_evaluations'],json.load(open('cases/hunt.json')))
    print('scales',len(C.build_uncertainty_scales(cfg)))
if __name__=='__main__' and sys.argv[1]=='E':E()
def F():
    from ref.line import dispersion
    from ibc import s_parameters as s,material_dispersion as md
    for fc in [0,6.5]:
        data=s.read_s_parameters('cases/line%d.s2p'%fc)
        for d,noise in [(.002,0),(.0022,0),(.002,.0001)]:
            test=data
            if noise:
                from dataclasses import replace
                test=replace(data,s21=data.s21+noise*np.random.default_rng(611081).normal(size=81))
            try:
                res=s.extract(test,s.SampleSetup(d,cutoff_ghz=fc))
                print(fc,d,noise,res.branch,max(abs(res.eps-(4-.25j))),max(abs(res.mu-(1.2-.06j))))
            except ValueError as ex:print(ex)
    f=np.geomspace(.1,100,301)
    for v,kind in zip(dispersion(f),['debye','lorentz']):
        for val in [v,np.conj(v),v.real[::-1]+1j*v.imag]:
            ch=md.check_causality(f,val)
            print(kind,ch.gain_rows,ch.verdict)
        try:print(md.fit_dispersion(f,v,kind=kind,count=1))
        except ValueError as ex:print(ex)
if __name__=='__main__' and sys.argv[1]=='F':F()
def window():
    import types
    from PySide6 import QtWidgets as W
    class Placeholder(W.QWidget):
        from PySide6.QtCore import Signal
        mode_requested=Signal(str)
        def apply_theme(self,*a):pass
        def __init__(self,*a,**kw):super().__init__()
    sys.modules['ibc.guide']=types.SimpleNamespace(GuideWidget=Placeholder,MODE_TOPICS={})
    app=W.QApplication.instance() or W.QApplication([])
    import impedance_gui as gui

    return W,app,gui
def G():
    import tempfile
    from unittest.mock import patch
    from ibc import table_conversion as t,io
    path=Path('out/sample.csv').absolute()
    cols=[t.ColumnMapping('frequency',0,input_unit='GHz',output_unit='Hz')]+[t.ColumnMapping(n,i+1) for i,n in enumerate(['eps_real','eps_imag','mu_real','mu_imag'])]
    t.export_table('cases/sample.csv',path,t.TableOptions(),cols)
    mat=io.read_material_table(path)
    h=C.LoadedLayer(.08*.0254,False,0,mat,None)
    print('table',mat)
    print('midpoint',C.layer_properties(h,10))
    try:print(C.layer_properties(h,13))
    except ValueError as ex:print(ex)
    p=Path('out/edge.csv')
    for rows in [[2,1],[1,2,1],[1], [1,2]]:
        lines=path.read_text().splitlines()
        if len(rows)==3:lines.append(lines[1].replace(',3,',',6,'));rows[-1]=3
        if rows==[1,2]:lines[1]=lines[1].replace(',-0.1',',0.1')
        p.write_text('\n'.join(lines[i] for i in [0]+rows))
        try:print(rows,io.read_material_table(p))
        except ValueError as ex:print(ex)
    with tempfile.TemporaryDirectory(dir='out') as tmp:
        folder=Path(tmp).absolute()
        a,b=folder/'a',folder/'b'
        a.mkdir()
        io.write_material_table(a/'sample.csv',mat)
        state=dict(layers=[dict(file_0deg=str(a/'sample.csv'))])
        io.save_project_file(a/'project.json',state)
        a.rename(b)
        got=io.load_project_file(b/'project.json')
        print('moved',io.read_material_table(Path(got['layers'][0]['file_0deg']))==mat)
        paths=[b/'x.csv',b/'y.csv']
        original=os.replace
        for fail in range(1,5):
            calls=[]
            def replace(src,dst):
                calls.append(1)
                if len(calls)==fail:raise OSError('interruption')
                original(src,dst)
            for dest in paths:dest.write_text('prior')
            with patch('os.replace',replace):
                try:io.write_impedance_batch([(dest,[(1e9,20.,10.)]) for dest in paths])
                except OSError:pass
            print('rollback',fail,[dest.read_text()=='prior' for dest in paths])
if __name__=='__main__' and sys.argv[1]=='G':G()
def H():
    W,app,gui=window()
    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest
    from ibc import ui,io
    from ibc.inverse_grid import DesignGrid
    from GRIM_Backend.integrations.freddy import FreddyIntegrationWidget
    ui.messagebox.showerror=lambda *args,**kw:print('ERROR',args)
    ui.messagebox.showwarning=lambda *args,**kw:print('WARNING',args)
    w=gui.ImpedanceGui()
    w.show()
    app.processEvents()
    print(w._mode_labels)
    w._select_mode(w._mode_labels.index('Impedance'))
    host=FreddyIntegrationWidget(root_path=base/'tools/FREDDY',lazy=True)
    host.workspace=w
    w.nominal_artifact_exported.connect(host._remember_nominal_artifact)
    w.nominal_artifact_cleared.connect(host._clear_attachable_artifact)
    events=[]
    host.attach_to_ghost_requested.connect(lambda kind,file:events.append((kind,Path(file).read_text().splitlines()[1])))
    W.QMessageBox.question=lambda *args:events.append('question') or W.QMessageBox.No
    def wait():
        for i in range(500):
            app.processEvents()
            if not w.job_is_running():break
            QTest.qWait(20)
        assert not w.job_is_running()
        app.processEvents()
    def dialog(t):
        dlg=app.activeModalWidget()
        dlg.thickness_var.set(t)
        dlg.file_0deg_var.set(str(Path('out/sample.csv').absolute()))
        dlg._on_ok()
        if dlg.result is None:dlg.reject()
    QTimer.singleShot(30,lambda:dialog('.08'))
    w.layer_add_btn.click()
    for v,x in zip([w.f_start_var,w.f_stop_var,w.f_step_var],['8','12','1']):v.set(x)
    panel=w.analysis_panels['Impedance']
    path=Path('out/window.csv')
    ui.filedialog.asksaveasfilename=lambda **kw:str(path.absolute())
    for d in [.08,.04]:
        w.compute_btn.click()
        wait()
        print('run',w.status_var.get()[:160],panel.notice.text())
        assert panel.result is not None
        panel.csv_action.trigger()
        wait()
        data=np.loadtxt(path,delimiter=',',skiprows=1)
        row=data[data[:,0]==1e10][0]
        z=complex(*row[1:])
        print('window',d,z,abs((z-eta)/(z+eta)-results([(.0254*d,4-.2j,1.2-.05j)])[2]))
        host.attach_to_ghost_button.click()
        if d==.08:
            previous=path.read_text()
            path.write_text('frequency_hz,resistance_ohm,reactance_ohm\n8000000000,100,0\n12000000000,100,0\n')
            host.attach_to_ghost_button.click()
            print('file changed',events)
            import tempfile
            sys.path.insert(0,str(Path('src/tools/GHOST').absolute()))
            from ghost_backend.ui.geometry import GeometryTab
            from ghost_backend.twod.geometry import _load_impedance_csv
            W.QMessageBox.information=lambda *a:print('info',a[1])
            W.QMessageBox.warning=lambda *a:print('warning',a[1])
            W.QMessageBox.critical=lambda *a:print('critical',a[1:])
            ghost=GeometryTab()
            with tempfile.TemporaryDirectory(dir='out') as tmp:
                stub=Path(tmp).absolute()/'test.geo'
                stub.write_text('')
                ghost.loaded_path=str(stub)
                host.attach_to_ghost_requested.connect(ghost.attach_material_artifact)
                host.attach_to_ghost_button.click()
                host.attach_to_ghost_requested.disconnect(ghost.attach_material_artifact)
                print('actual attachment',ghost.ibcs_entries,_load_impedance_csv(str(stub.parent/path.name)).sample(10))
            path.write_text(previous)
            w.layer_list.setCurrentRow(0)
            QTimer.singleShot(30,lambda:dialog('.04'))
            w.layer_edit_btn.click()
            w._select_mode(w._mode_labels.index('Off Angle'))
            w._select_mode(w._mode_labels.index('Impedance'))
            w._open_analysis_results('Impedance')
            wait()
            host.attach_to_ghost_button.click()
            print('edited',panel.notice.text(),w.exported_ibc_is_outdated(),events)
    first=gui.LayerDialog(w)
    first.source_combo.setCurrentIndex(1)
    first.constant_vars['constant_eps_real'].set('3.123456789')
    first.constant_vars['constant_eps_imag'].set('-0.2')
    first.thickness_var.set('.1000002')
    first.range_controls.toggle.setChecked(True)
    for ent,v in zip(first.range_controls.fields,['.1000001','.1000004','.0000001']):ent.setText(v)
    first._on_ok()
    c=first.result
    dlg=gui.LayerDialog(w,c)
    dlg._on_ok()
    for item in [c,dlg.result]:print('edit',item,DesignGrid([item]).total)
    print('before project change',panel.result is None,host.attach_to_ghost_button.isEnabled())
    state=w._collect_project_state()
    state['layers']=[io.layer_config_to_dict(c)]
    project=Path('out/next.json').absolute()
    io.save_project_file(project,state)
    ui.filedialog.askopenfilename=lambda **kw:str(project)
    W.QMessageBox.warning=lambda *a:W.QMessageBox.Discard
    assert w._load_project()
    print('after project change',panel.result is None,host.attach_to_ghost_button.isEnabled())
    w.layers=setup()[0]
    w._refresh_layers()
    w._select_mode(w._mode_labels.index('Inverse Design'))
    w.inv_target_step_var.set('1')
    w.inv_angle_stop_var.set('0')
    w.inv_unc_t_pct_var.set('10')
    w.inv_unc_eps_pct_var.set('20')
    w.inv_unc_mu_pct_var.set('5')
    w.inv_requirement_db_var.set('-5')
    w.inv_run_btn.click()
    wait()
    print('candidate',w.inverse_candidates[0])
    w.inv_results_list.selectRow(0)
    w.inv_apply_btn.click()
    print('applied',[c.thickness_in for c in w.layers])
    w.inv_run_btn.click()
    w.inv_stop_btn.click()
    wait()
    print('stopped',w.status_var.get()[:100])
    w.hide()
if __name__=='__main__' and sys.argv[1]=='H':H()
def limits():
    import mpmath as mp
    mp.mp.dps=80
    for d in [.07,.08,.1]:
        h=loaded([(d,-1,1),(d,1,-1)])
        u=mp.mpf('2')*mp.pi*10**10*d/299792458
        A=mp.matrix([[0,1],[-1,0]])
        print('inverse pair',d,mp.norm(mp.expm(1j*u*A)*mp.expm(-1j*u*A)-mp.eye(2)))
        for many in [False,True]:
            try:
                g=C.compute_angle_metrics_many([10],0,h,'te') if many else C.compute_angle_metrics(10,0,h,'te')
                print(many,metric(g).ravel())
            except Exception as ex:print(ex)
    for d in [.25,.5]:
        h=loaded([(d,1-1j,1-1j)])
        print('matched',d,C.compute_angle_metrics_many([10],0,h,'te')['insertion_loss_db'],-20*k*10*d/np.log(10))
    for angle in [89.99999,89.999999]:
        print('air at grazing',angle,metric(C.compute_angle_metrics_many([100],angle,loaded([(1,1,1)]),'te')).ravel()[0])
    from ibc import batch,io,ghost_coating
    from decimal import Decimal
    from ref.body import back
    table=C.MaterialTable([8,8.05,8.1,10],[1,4-2j,1,1],[1]*4)
    io.write_material_table(Path('out/notch-material.csv'),table)
    h=[C.LoadedLayer(.005,False,0,io.read_material_table(Path('out/notch-material.csv')),None)]
    p=Path('out/notch.csv')
    item=batch.IbcBatchItem(Decimal(5),'mm',.005/.0254,p)
    batch.export_pec_ibc_thickness_batch([item],h,0,[8,10])
    print(p.read_text()[:400])
    sys.path.insert(0,str(base/'tools/GHOST'))
    from ghost_backend.twod.geometry import _load_impedance_csv
    z=_load_impedance_csv(str(p)).sample(8.05)
    r=(z-eta)/(z+eta)
    truth=ode([(.005,4-2j,1)],8.05,pec=True)[0]
    print('notch',r,truth,abs(r-truth),db(r),db(truth))
    print(str(ghost_coating.assess_scalar_coating([8,10],h))[-500:])
    # rerun with the interior rows included
    p=Path('out/explicit.csv')
    item=batch.IbcBatchItem(Decimal(5),'mm',.005/.0254,p)
    batch.export_pec_ibc_thickness_batch([item],h,0,table.freq_ghz)
    z=_load_impedance_csv(str(p)).sample(8.05)
    print('explicit error',abs((z-eta)/(z+eta)-truth))
    a,b=1,-8
    w=mp.mpf(2)/27
    for loss in [0,1e-9,1e-12,1e-18,1e-30]:
        aa,bb=a-1j*mp.mpf(loss),b-8j*mp.mpf(loss)
        coeff=(2-3*w)*aa+(3*w-1)*bb
        root=(coeff-mp.sqrt(coeff**2+8*aa*bb))/4
        print('double root',loss,complex(root))
if __name__=='__main__' and sys.argv[1]=='limits':limits()
def angles():
    from ibc import ghost_coating
    from ref.body import spectra
    for name,d,e,m,f,y in spectra():
        data=np.loadtxt('out/'+name+'.csv',delimiter=',',skiprows=1)
        z=np.interp(f,data[:,0]/1e9,data[:,1]+1j*data[:,2])
        print(name,'max magnitude dB miss',max(abs(db((z-eta)/(z+eta))-db(y))))
    L=[(.003,4-.35j,1)]
    fs=[1,5,10,15,20,25]
    r=ghost_coating.assess_scalar_coating(fs,loaded(L),include_details=True)
    for p,grid in r['error_grids'].items():
        maxerr=0; missed=[]
        for i,f in enumerate(fs):
            b=fields(L,f,pec=True)[0]
            z=(1+b)/(1-b)
            for j,a in enumerate(r['sample_angles_deg']):
                w=z*air(a,p)[1]
                sc=(w-1)/(w+1)
                ref=fields(L,f,a,p,True)[0]
                maxerr=max(maxerr,abs(abs(sc-ref)-grid[i][j]))
                if abs(db(sc)-db(ref))>3:missed.append((f,a,round(float(db(sc)-db(ref)),4)))
        print(p,maxerr,missed)
    # mu_x along transverse H and mu_z independent; sensitivity to unknown normal component
    for mz in [1,1.3]:
        a=60
        s,y=air(a,'TE')
        u=np.sqrt(1.3*(3-s/mz))
        z=1j*1.3/u*np.tan(u*k*10*.002)
        print('mu_z',mz,(z*y-1)/(z*y+1))
if __name__=='__main__' and sys.argv[1]=='angles':angles()
def cutoff():
    from ref.line import line
    from ibc import s_parameters as s,io
    for n in [81,801]:
        f=np.linspace(8,12,n)
        vals=line(.1-.01j,1,.002,f,6.5)
        path=Path('out/evanescent.s2p')
        np.savetxt(path,np.column_stack([f,vals.view(float)]),header='# GHz S RI R 50',comments='')
        data=s.read_s_parameters(path)
        for branch in [None,0]:
            ex=s.extract(data,s.SampleSetup(.002,cutoff_ghz=6.5,branch=branch))
            j=n//2
            print(n,ex.branch,ex.eps[j],ex.mu[j],ex.notes)
            tbl,note=ex.table()
            io.write_material_table(Path('out/recovered.csv'),tbl)
            rec=io.read_material_table(Path('out/recovered.csv'))
            e,m=rec.eps_r[j],rec.mu_r[j]
            print(note,e,m)
            for ee,mm in [(e,m),(.1-.01j,1)]:
                ref=ode([(.002,ee,mm)],10,np.degrees(np.arcsin(.65)))
                print('roundtrip max |S error|',max(abs(ref-vals[j,:2])))
if __name__=='__main__' and sys.argv[1]=='cutoff':cutoff()
def sensitivity():
    from ref.grid import point,F
    from ibc import tolerance_analysis as ta
    from ibc.inverse_grid import DesignGrid
    configs,h=setup()
    for c in configs:c.tolerances={'thickness':{'bound':10}}
    study=ta.PreparedStudy(h,F,[0,60],['te','tm'],ta.parameters_from_layers(configs))
    for j in range(2):
        for step in [.001,.0005]:
            q=np.eye(2)[j]*step
            def independent(offset):
                ds=np.array([.04,.08])*(1+.1*offset)
                return np.array([[point(ds,angle=a,pol=p) for a in [0,60]] for p in ['TE','TM']])
            slope=(independent(q)-independent(-q))/(2*step)
            got=(study.response(q)-study.response(-q))/(2*step)
            print('thickness sensitivity',j,step,np.max(abs(slope-got)))
    configs[0].inv_t_min_in=.12
    try:print(DesignGrid(configs).total)
    except ValueError as ex:print(ex)
    for start,stop,step in [(12,8,1),(8,8,1),(8,12,0)]:
        try:print(start,stop,step,C.make_frequency_sweep(start,stop,step))
        except ValueError as ex:print(ex)
if __name__=='__main__' and sys.argv[1]=='sensitivity':sensitivity()
