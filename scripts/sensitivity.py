"""Positive controls on the same edits. Run with lab as in breaks.py.
Fresh copies and imports, without loading the project tests. Expected powers
are 1,10,100,1000 at the first frequency and 100 times larger at the second.
"""
from breaks import *
def driver():
    for name in ('baseline','sign','unit','index','percentile','order','notice','shared_rank','threshold','edge','warning'):
        with tempfile.TemporaryDirectory(dir=logs) as td:
            root=Path(td)/'control'
            shutil.copytree(base,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
            if name!='baseline':
                path,a,b=changes[name]
                f=root/'GRIM_Backend'/path
                data=f.read_bytes()
                assert a.encode() in data
                f.write_bytes(data.replace(a.encode(),b.encode(),1))
            env=dict(os.environ,TMPDIR=td,PYTHONDONTWRITEBYTECODE='1',QT_QPA_PLATFORM='offscreen')
            subprocess.run([sys.executable,str(Path(__file__).resolve()),name],cwd=root,env=env,check=True)
def witness(name):
    sys.path.insert(0,str(Path.cwd()))
    import numpy as np
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.reports import plot_data as c, report as r, statistics as s
    from GRIM_Backend.reports.workspace import PptWorkspace,DatasetCatalogEntry
    from PySide6.QtWidgets import QApplication
    from matplotlib.figure import Figure
    from unittest.mock import patch
    def example(multiplier,n=4):
        a=np.array([1.,10.,100.,1000.])[:n]*multiplier
        return RcsGrid([0,10,20,30][:n],[0],[1000,2000],['VV'],
            rcs_power=np.stack([a,a*100],axis=1)[:,None,:,None],
            units={'azimuth':'deg','elevation':'deg','frequency':'MHz'})
    a,b=example(1),example(2)
    args=dict(frequencies=[1000,2000],elevation=0.,polarization='VV')
    pl=c.build_azimuth_specs([('A',a)],kind='azimuth_polar',**args)
    data=[('A',a),('B',b)]
    ex=s.build_statistical_specs(data,kind='exceedance',**args)[0]
    def sector(stat,step):
        return s.build_statistical_specs(data,kind='sector_stats',statistic=stat,percentile=75,sector_width_deg=step,**args)[0].series[0].y[0]
    sweep=c.build_frequency_spec([('A',a)],azimuth=None,azimuth_band=(0,30),azimuth_percentile=75,
                                elevation=0,polarization='VV')
    theta=[]
    def get_direction(fig,*a,**kw):theta.append(fig.axes[0].get_theta_direction())
    with patch.object(Figure,'savefig',get_direction):
        r.render_plot_png(pl[0],Path.cwd()/'probe.png',width_points=290,height_points=200)
    app=QApplication([])
    tab=PptWorkspace()
    tab.set_dataset_catalog([DatasetCatalogEntry('A','A',a),DatasetCatalogEntry('C','C',example(3,3))])
    tab.set_plot_kind('exceedance')
    assert tab.build_preview(),tab.last_error
    # 5 dB is strictly between 0 and 10. 3 of 4 are at or above it.
    curve=ex.series[0]
    at5=curve.y[np.searchsorted(curve.x,5.)-(curve.draw_style=='steps-post')]
    checks=dict(sign=theta==[-1],unit=pl[0].title.startswith('1 GHz'),index=abs(pl[1].series[0].y[0]-20)<1e-7,
                percentile=abs(sector('percentile',360)-20)<1e-7,
                order=[x.label for x in ex.series]==['A','B'],notice='1 of 4' in tab.axis_warning_label.text(),
                shared_rank=abs(sweep.series[0].y[0]-20)<1e-7,threshold=abs(at5-75)<1e-7,
                edge=abs(sector('mean',20)-10*np.log10(5.5))<1e-7,
                warning=bool(s.azimuth_coverage_warnings([('A',a),('C',example(3,3))])))
    tab.dispose()
    print(name,'failed predictions',[k for k,v in checks.items() if not v],flush=True)
    assert all(checks.values()) if name=='baseline' else not checks[name]
if __name__=='__main__':
    if len(sys.argv)==1:driver()
    else:witness(sys.argv[1])
