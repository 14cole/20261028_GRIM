"""A1 only. From parent of grim and review. Original scripts remain untouched."""
from pathlib import Path
import os, sys, subprocess, tempfile, shutil
here=Path(__file__).resolve().parent
cases="levels populations seam edges gaps overlays freq state canvas refused transfer office imprint scale hertz matching selections choices late checks pictures reference companions".split()
def prepare(root,variant):
    shutil.copytree(here.parent/'scripts',root,ignore=shutil.ignore_patterns('out*','__pycache__'))
    def change(script,*pairs):
        file=root/(script+'.py')
        src=file.read_text()
        for old,new in pairs:
            assert old in src,old
            src=src.replace(old,new)
        file.write_text(src)
    change('office',('temporary_parent=folder,**opts','temporary_parent=folder,overwrite=True,**opts'))
    change("window",("pump(1)","pump(6)"))
    if variant:
        # Power ratios unchanged. Switch to power ratio. For Office also vary
        # slide dimensions, failure property, number of cuts and placeholder type.
        change('inputs',("unit='dBsm'","unit='dB'"))
        change('office',('fs=[1,2]','fs=[2,4,6]'))
        change('checks',('960,958,720','961,957,800'),('q=panel()', "q=panel('Exceedance')"),("W'*500","M'*250"))
        change('pictures',('CropLeft','CropBottom'),('CropRight=CropTop=CropBottom','CropRight=CropTop=CropLeft'))
        change('imprint',("key=='Width'","key=='Height'"),('Type=13','Type=11'))
        change('seam',('[1,10,100,10000]','[1,10,100,1000]'),(']),40)',']),30)'),("'40 dB'","'30 dB'"))
        change('reference',('500','250'),('800','400'),('1200','600'))
        change('hertz',('10_000_000_000','9_000_000_000'))
        change('edges',('10.00001','10.000005'))
        change('gaps',('30,60,90','20,40,60'))
        change('freq',('10.0000005','10.0000004'),('10000.0005','10000.0004'),('list(p.selected_frequencies())==[10000.0004,11000]','np.allclose(p.selected_frequencies(),[10000.0004,11000],rtol=0,atol=1e-9)'))
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/'run'
        prepare(root,'--variant' in sys.argv)
        for name in cases:
            if len(sys.argv)>1+('--variant' in sys.argv) and name not in sys.argv:continue
            print('RUN',name,flush=True)
            result=subprocess.run([sys.executable,'-Bu',str(root/(name+'.py'))],env=dict(os.environ,QT_QPA_PLATFORM='offscreen',REVIEW_OUT='out_'+name,OPENBLAS_NUM_THREADS='1'),timeout=240)
            print('EXIT',name,result.returncode,flush=True)
