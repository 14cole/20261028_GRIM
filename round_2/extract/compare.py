"""Child of extract.py. Compare signal-driven behavior as observed by callers."""
import dataclasses, hashlib, inspect, json, logging, random, sys, tempfile, traceback
from pathlib import Path
import numpy as np
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import workspace as ws
from GRIM_Backend.reports.report import export_report_images
from GRIM_Backend.reports.workflow import write_report_recipe, read_report_recipe
out,root,mode=sys.argv[1:]
assert Path(ws.__file__).resolve().is_relative_to(Path(root))
tmp=tempfile.TemporaryDirectory()
w=GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini',QSettings.Format.IniFormat))
w.show()
app.processEvents()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
p.template_edit.clear()  # Compare identical blank-template recipes in separate trees.
failures=[]
sys.excepthook=lambda *exc: (traceback.print_exception(*exc),failures.append(''.join(traceback.format_exception(*exc))))
def entry(key,az=(-90,0,30,90,180),el=(-2,0,2),freq=tuple(range(8,15)),pol=('VV','HH'),units=('deg','GHz')):
    angle,f=units
    conv=np.deg2rad if angle=='rad' else np.asarray
    shape=(len(az),len(el),len(freq),len(pol))
    power=(np.arange(np.prod(shape)).reshape(shape)+1.)*(ord(key)-64)
    grid=RcsGrid(conv(az),conv(el),np.asarray(freq)*{'GHz':1,'MHz':1e3,'Hz':1e9}[f],list(pol),
        rcs_power=power,units=dict(azimuth=angle,elevation=angle,frequency=f))
    return ws.DatasetCatalogEntry(key,key,grid)
entries=[entry('A'),entry('B',az=[0,30,90],el=[0],freq=[8,10],pol=['VV']),
         entry('C',az=[0,30,90,180,270],units=('rad','MHz')),
         entry('D',az=[0],el=[0],freq=[8],pol=['HH']),
         entry('E',freq=[8,8.0000004,8.0000015,10],units=('deg','Hz')),
         entry('F',freq=np.linspace(8,10,61))]
p.set_dataset_catalog(entries)
results=[]
def combo(c,val):
    idx=c.findData(val)
    assert idx>=0,(c.objectName(),val)
    c.setCurrentIndex(idx)
def state(stage,picture=False):
    app.processEvents()
    assert not failures,failures
    r={'stage':stage,'notice':p.selection_notice_label.text(),'labels':p.dataset_summary_label.text(),
       'hidden':[p._wanted_cuts.copy(),p._wanted_frequencies,p._wanted_band,p._wants_band_mode],
       'choices':{name:[(c.itemData(i),c.itemText(i)) for i in range(c.count())]
                  for name,c in p._cut_combos().items()},
       'frequencies':[(x.text(),x.checkState().value) for x in
                      [p.frequency_list.item(i) for i in range(p.frequency_list.count())]],
       'band':[p._azimuth_band_available,p.frequency_azimuth_mode_combo.toolTip(),
               p.azimuth_band_min_spin.minimum(),p.azimuth_band_max_spin.maximum()],
       'notices':p._active_selection_notices()}
    if not results:
        r['signatures']={k:str(inspect.signature(getattr(p,k))) for k in dir(p)
            if not k.startswith('__') and inspect.ismethod(getattr(p,k)) and
            getattr(getattr(p,k),'__module__','').startswith('GRIM_Backend.reports')}
        r['meta']=[bytes(p.metaObject().method(i).methodSignature()).decode() for i in range(p.metaObject().methodCount())]
    with tempfile.TemporaryDirectory() as d:
        recipe=Path(d)/'state.report.json'
        write_report_recipe(recipe,p.capture_report_setup())
        r['recipe']=recipe.read_text()
        assert read_report_recipe(recipe)==p.capture_report_setup()
        p._last_plan_warnings=()
        try:
            planned=p._build_plan()
        except ValueError as exc:
            if picture:
                raise
            r['error']=str(exc)
            r['outcome']='refused'
        else:
            r['plan']=json.dumps(dataclasses.asdict(planned),sort_keys=True,default=bytes.hex)
            r['warnings']=p._last_plan_warnings
            r['outcome']='plan'
            if picture:
                assert p.build_preview(),p.last_error
                assert json.dumps(dataclasses.asdict(p.preview_plan),sort_keys=True,default=bytes.hex)==r['plan']
                r['preview']=p.axis_warning_label.text()
                dest=Path(d)/'out'
                export_report_images(p.preview_plan,dest)
                r['manifest']=(dest/'manifest.json').read_text()
                r['png']={x.relative_to(dest).as_posix():hashlib.sha256(x.read_bytes()).hexdigest()
                          for x in sorted(dest.rglob('*.png'))}
    results.append(r)
def run():
    p.select_dataset_ids(['A'])
    state('defaults',True)
    if mode=='control':
        return
    assert p.selected_frequencies()==tuple(range(8,14))
    p.set_plot_kind('azimuth_rect')
    p.select_frequencies([9,10,14])
    combo(p.elevation_combo,2.)
    combo(p.azimuth_combo,-90.)
    combo(p.polarization_combo,'HH')
    state('explicit')
    saved=p.capture_report_setup()
    p.select_dataset_ids(['A','B'])
    state('partial')
    assert p.selected_frequencies()==(10,) and p._active_selection_notices()
    p.select_dataset_ids(['A'])
    state('restored')
    assert p.selected_frequencies()==(9,10,14) and p.elevation_combo.currentData()==2
    p.select_dataset_ids(['C'])
    state('radians-seam')
    p.apply_report_setup(saved,current_datasets=False)
    state('recipe')
    bad=json.loads(json.dumps(saved))
    bad['frequencies']=[999.]
    try:
        p.apply_report_setup(bad)
    except ValueError as exc:
        state('rollback')
        results[-1]['failed_recipe']=str(exc)
    else:
        raise AssertionError('invalid frequency accepted')
    p.select_frequencies([8])
    for k in ('azimuth_rect','azimuth_polar','frequency','elevation','sector_stats','exceedance'):
        p.set_plot_kind(k)
        state(k,True)
    p.set_plot_kind('frequency')
    combo(p.frequency_azimuth_mode_combo,'band')
    p.azimuth_band_min_spin.setValue(-90.)
    p.azimuth_band_max_spin.setValue(90.)
    state('band',True)
    for subset in (['D'],['C'],['A'],['A','B'],['B'],['D','B'],[],['A']):
        p.select_dataset_ids(subset)
        state('band-'+''.join(subset))
    p.select_dataset_ids(['F'])
    p.set_plot_kind('azimuth_rect')
    p._select_first_frequencies()
    assert len(p.selected_frequencies())==60
    state('limit')
    p.frequency_list.item(60).setCheckState(Qt.Checked)
    state('over-limit')
    assert results[-1]['outcome']=='refused'
    p.select_dataset_ids(['E'])
    p.select_frequencies([8e9+400.])
    state('close-frequencies')
    rng=random.Random(452)
    for j in range(180):
        if j%5==0:
            p.select_dataset_ids(rng.sample(list('ABCDEF'),rng.randrange(1,4)))
        elif j%5==1:
            p.plot_type_combo.setCurrentIndex(rng.randrange(p.plot_type_combo.count()))
        elif j%5==2:
            for c in p._cut_combos().values():
                if c.count():
                    c.setCurrentIndex(rng.randrange(c.count()))
        elif j%5==3 and p.frequency_list.count():
            item=p.frequency_list.item(rng.randrange(p.frequency_list.count()))
            item.setCheckState(Qt.Unchecked if item.checkState()==Qt.Checked else Qt.Checked)
        else:
            p.sector_width_spin.setValue(rng.choice([1.,10.,31.,91.,360.]))
        state('random-'+str(j))
    p.set_dataset_catalog([])
    state('empty')
run()
assert not failures,failures
Path(out).write_text(json.dumps(results,sort_keys=True))
p.dispose()
