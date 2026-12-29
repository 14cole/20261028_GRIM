"""Two live Assembly panels. Use File > Save action, with the recent list isolated."""
from common import *
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
app=QApplication([])
with open('panels.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['reload','panel','shadow','saved_body','total_m2','saw_change','saves','warnings'])
    for reload_between in [False,True]:
        with tempfile.TemporaryDirectory() as t:
            os.environ['GRIM_ASSEMBLY_DRAFT_DIR']=t
            a,b,out,parts,r=setup(t)
            a.save(r)
            p,q=[FeatureAssemblyPanel(service=load_service()) for _ in range(2)]
            events=[]
            for x in [p,q]:
                x.status_changed.connect(lambda msg: events.append(msg))
                x.load_recipe_path(r)
            def record(panel,changed=''):
                loaded=load(r)
                h.run_recipe(r)
                row=[reload_between,panel,loaded.values.shadow,Path(loaded.values.base_grim).stem,
                     power(out),changed,events.count('Saved v.assembly.json.'),len(loaded.source_warnings)]
                print(*row,flush=True)
                w.writerow(row)
            record('initial')
            p.base_picker.set_path(str(Path(t)/'b.grim'))
            p.save_vehicle_action.trigger()
            record('P')
            if reload_between:
                q.load_recipe_path(r)
            q.shadow.setChecked(False)
            changed=q.files_changed()
            q.save_vehicle_action.trigger()
            record('Q',changed)
