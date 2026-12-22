from pathlib import Path
import shutil
shutil.copytree('frozen','probe')
r=Path('probe/ghost_backend/compressed')
p=r/'hmatrix.py'
s=p.read_text()
s=s.replace('if not target.tree.weighted:',"if not _multiple_transmitting_interfaces(getattr(target.oracle,'layout',None)):")
s=s.replace("    return rows * _fit_multiplier(row_peak), cols * _fit_multiplier(col_peak)", """    def mult(v,ex):
        return np.minimum(512.,np.maximum(1.,v.max()/np.maximum(v,v.max()*1.e-5))**ex)
    import os
    print('ratio', (row_peak.max()/row_peak[row_peak>0].min()),(col_peak.max()/col_peak[col_peak>0].min()),flush=True)
    return rows*mult(row_peak,float(os.getenv('ROW','1'))),cols*mult(col_peak,float(os.getenv('COL','0')))""")
s=s.replace("if getattr(self.oracle, 'kind', None) == 'sheet_dielectric':\n            self._sheet_scaling = result","self._sheet_scaling = result")
p.write_text(s)
p=r/'hmatrix_factor.py'
p.write_text(p.read_text().replace("if getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric':","if True:"))
