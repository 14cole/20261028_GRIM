"""Transfer controls. Each change precedes meshing. No product code is imported here."""
from pathlib import Path
import shutil
d=Path('extra')
shutil.copytree('base',d)
p=d/'portfolio.py'
p.write_text(p.read_text().replace('def make(g,key):','''def make(g,key):
    if key.startswith('xfer'):
        parent, eps, loss, mu, freq, degree = {
          'xfer_skew': ('core','400','-0.15','1',.73,1),
          'xfer_weak': ('weak','2.6','0','1',1.05,1),
          'xfer_mag':  ('ecc','170','-3','1.45',1.08,1),
          'xfer_three':('stack','215','-1.3','1.2',.92,1),
          'xfer_p2':   ('core','135','-0.25','1',1.06,2),
          'xfer_loss': ('loss','200','-40','1.6',.6,1)
        }[key]
        scene,path,u,_,_=variant(g,parent)
        scene['dielectrics'][-1][1:4]=[eps,loss,mu]
        return scene,path,u,freq,degree'''))
