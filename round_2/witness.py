"""B5 survivor spot checks, simulated PowerPoint. Run beside lab & mutants:
python witness.py 5 13 15 26 46 86 135 159 190 199 208
Each number loads one experimental copy in a fresh process. Print the
unmodified control first. This is sensitivity evidence only.
"""
from pathlib import Path
import sys,os,tempfile,shutil,subprocess
if __name__=='__main__' and sys.argv[1]!='probe':
    from mutate import lab,edits,reports
    todo=edits()
    for i in [0]+list(map(int,sys.argv[1:])):
        with tempfile.TemporaryDirectory() as tmp:
            tree=Path(tmp)/'copy'
            shutil.copytree(lab,tree,ignore=shutil.ignore_patterns('.git','__pycache__'))
            if i:
                name,fn,row,col,old,new,line=todo[i]
                file=tree/reports/name
                lines=file.read_text().splitlines(keepends=True)
                lines[row-1]=line
                file.write_text(''.join(lines))
            r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'probe',str(i)],
                 cwd=tree,env=dict(os.environ,HOME=tmp,TMPDIR=tmp,QT_QPA_PLATFORM='offscreen',PYTHONPATH=str(tree)),
                 timeout=120)
            assert not r.returncode
    sys.exit(0)
import logging
logging.getLogger('matplotlib').setLevel(logging.ERROR)
from types import SimpleNamespace as Obj
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import plot_data as cuts,statistics as stats,report as report,deck
from GRIM_Backend.reports.image_imprinter import PowerPointBridge
i=int(sys.argv[2])
print('control' if i==0 else i,flush=True)
def check(case,expected,func):
    if i not in (case,0):return
    try:
        obs=func()
    except Exception as exc:
        obs=type(exc).__name__
    print(case,'predicted',expected,'observed',obs,flush=True)
    if i==0:assert obs==expected,(case,expected,obs)
def grid(values,f=8.,offset=0.,phase=False):
    arr=np.array(values,float)[:,None,None,None]
    return RcsGrid(np.arange(len(arr))+offset,[0,5],[f],['VV'],rcs_power=np.repeat(arr,2,axis=1),
          rcs_phase=np.full((len(arr),2,1,1),np.radians(240.)) if phase else None,
          units={'frequency':'GHz','azimuth':'deg','elevation':'deg','phase_wrap':'-180_180'})
def elev():
    # No common 8 GHz cut or common azimuth. Never overlay as if matched.
    try:q=cuts.build_elevation_specs([('A',grid([1,10])),('B',grid([100,100],8.1,.1))],frequencies=[8.],azimuth=0,polarization='VV')
    except ValueError:return 'refused'
    return [s.y for s in q[0].series]
check(5,'refused',elev)
def output(case):
    with tempfile.TemporaryDirectory() as tmp:
        pl=report.PlotSpec('probe','azimuth_rect','Curve','deg','dBsm',(report.PlotSeries((0.,1.),(0.,1.)),))
        plan=report.plan_azimuth_slides([pl])
        if case==13:
            directory=Path(tmp)/'export'
            report.export_report_images(plan,directory)
            return (directory/'manifest.json').is_file()
        dst=Path(tmp)/'result.pptx'
        dst.write_bytes(b'first')
        def write(p,assets,path,**kw):path.write_bytes(b'replaced')
        try:report.export_powerpoint_report(plan,dst,writer=Obj(write=write))
        except Exception:pass
        return dst.read_bytes().decode()
check(13,True,lambda:output(13))
check(135,'first',lambda:output(135))
def changed():
    seen=[]
    other=Obj(slides=('new',))
    deck.combine_plans=lambda *a:other
    w=Obj(_refresh_deck_rows=lambda:None,_preview_is_deck=True,_deck=True,_current_slide_index=0,
        deck_sections=lambda:[],_preview_plan=Obj(slides=('old',)),
        _show_plan=lambda *a,**kw:seen.append(kw['deck']),_show_preview_message=lambda:None)
    deck.ReportDeckMixin._deck_changed(w)
    return seen
check(15,[True],changed)
def group():
    pic=Obj(Type=13)
    def at(index):
        if index!=1:raise IndexError
        return pic
    return len(PowerPointBridge._collect_picture_shapes(Obj(Type=6,GroupItems=Obj(Count=1,Item=at)))[0])
check(26,1,group)
def preview():
    w=Obj(_preview_is_deck=False,preview_deck=lambda:False)
    return deck.ReportDeckMixin._export_deck_and_wait(w)
check(86,False,preview)
def number(values,stat,**kw):
    spec=stats.build_statistical_specs([('A',grid(values))],kind='sector_stats',frequencies=[8.],
          elevation=0,polarization='VV',sector_width_deg=360,statistic=stat,**kw)[0]
    return round(10**(spec.series[0].y[0]/10),6)
check(46,2.,lambda:number([1,2,3],'mean'))
check(159,1.,lambda:number([1]*9+[100],'percentile'))
check(190,4.,lambda:number([0,1,4,100],'percentile',percentile=75))
check(199,20.,lambda:float(cuts.build_frequency_spec([('a',grid([100,1],phase=True))],
    azimuth=0,elevation=0,polarization='VV').series[0].y[0]))
check(208,-120.,lambda:round(float(cuts._series_y(cuts.NamedGrid('A',grid([1,1])),np.radians([240.]),
    quantity='phase',frequency_values=[8.])[0]),5))
def exceed():
    # At or above 1 m² = 4/4. At or above 100 m² = 1/4.
    p=stats.build_statistical_specs([('A',grid([1,2,2,100]))],kind='exceedance',
        frequencies=[8.],elevation=0,polarization='VV')[0]
    return [*map(float,np.round(p.series[0].y[1:-1],3)),p.y_label]
check(66,[100.,75.,25.,'Samples at or above level (%)'],exceed)
def units():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QSettings
    from GRIM_Backend.ui.app import GrimCutWindow
    app=QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        w=GrimCutWindow(settings=QSettings(tmp+'/settings.ini',QSettings.Format.IniFormat))
        w.show()
        p=w.ppt_workspace
        w.main_tabs.setCurrentWidget(p)
        app.processEvents()
        g=RcsGrid([0,10],[0],[.008,8000.],['VV'],rcs_power=np.array([1,100,1,100]).reshape(2,1,2,1),
                 units={'frequency':'MHz','azimuth':'deg','elevation':'deg'})
        p.set_dataset_catalog([('A','A',g)])
        p.select_dataset_ids(['A'])
        inp=p.capture_report_setup()
        inp['units']['frequency_unit']='GHz'
        inp['frequencies']=[8.]
        p._install_report_setup(inp,strict=True)
        return list(p.selected_frequencies())
check(119,[8000.],units)
from GRIM_Backend.reports import workflow,workspace,image_imprinter
def recipe():
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)/'example.report.json'
        workflow.write_report_recipe(dest,{'id':32})
        return workflow.read_report_recipe(dest)
check(197,{'id':32},recipe)
def scale():
    data=Obj(series=[Obj(y=[-10.,0.,25.])])
    return workspace._finite_common_y_limits([data])[1]>=25
check(173,True,scale)
def lowest():
    p=Obj(kind='azimuth_rect',y_limits=(-20,20),series=[Obj(y=[-100,-80,0,0,0])])
    return '-100' in workspace._automatic_scale_warnings([p])[0]
check(175,True,lowest)
def rollback():
    class Pic:
        LockAspectRatio=0
        Top=3.
        moved=20.
        fail=True
        @property
        def Left(self):
            if self.fail:
                self.fail=False
                raise OSError('busy')
            return self.moved
        @Left.setter
        def Left(self,x):self.moved=x
    pic=Pic()
    ok=image_imprinter.restore_shape(Obj(left=2.,top=3.),pic,Obj(crop=False,size=False,location=True))
    return ok,pic.Left
check(147,(True,2.),rollback)
def layout():
    bridge=report.PowerPointComBridge
    bridge._custom_layout_catalog=classmethod(lambda cls,p:[('Master1','Red','Title','A'),('Master2','Blue','Title','B')])
    return bridge._find_custom_layout(None,'Red :: Title')
check(152,'A',layout)
