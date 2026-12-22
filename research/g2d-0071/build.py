"""Isolated experiments over G2D-0068. Fail if any source context changes."""
from pathlib import Path
import shutil
def change(p,old,new,count=1):
    s=p.read_bytes()
    e='\r\n' if b'\r\n' in s else '\n'
    a=old.replace('\n',e).encode()
    b=new.replace('\n',e).encode()
    assert s.count(a)==count,(p,old,s.count(a))
    p.write_bytes(s.replace(a,b))
def make(dest,tighten):
    shutil.copytree('shared',dest)
    c=Path(dest)/'ghost_backend/compressed'
    p=c/'hmatrix.py'
    change(p,"def _paired_densities(targets):",'''def _multi_transmission(layout):
    """Other PEC boundaries do not eliminate the weak internal equations."""
    interfaces = (layout or {}).get('ifaces', ())
    return sum(min(i['r_m'], i['r_p']) >= 0 for i in interfaces) >= 2


def _paired_densities(targets):''')
    change(p,"target._protect_rows = (plan is not None and _multiple_transmitting_interfaces(","target._protect_rows = (_multi_transmission(")
    change(p,'only during the proxy fit','only during the nested or sampled fit')
    p=c/'operator.py'
    change(p,'        self._sheet_scaling = None',"""        from ghost_backend.compressed.hmatrix import _multi_transmission
        self.transmission_check = _multi_transmission(getattr(oracle, 'layout', None))
        self._sheet_scaling = None""")
    change(p,'if self.sheet_dielectric:', 'if self.sheet_dielectric or self.transmission_check:',2)
    change(p,'        magnitude=abs(raw)\n        scaled_magnitude=', '''        if accepted and self.transmission_check:
            # Validate in original units while exact tile data are still available.
            defect = np.linalg.norm(raw - physical, axis=1)
            if np.any(defect > self.tolerance * np.linalg.norm(physical, axis=1)):
                raw, tail = physical, original_tail
                payload, accepted = (raw, None), False
        magnitude=abs(raw)
        scaled_magnitude=''')
    p=c/'factor.py'
    change(p,"if getattr(self.a, 'sheet_dielectric', False):","if getattr(self.a, 'sheet_dielectric', False) or getattr(self.a, 'transmission_check', False):",2)
    if tighten:
        change(p,"        if before > SOLVE_BACKWARD_ERROR_LIMIT:", """        # Investigate whether earlier correction explains a remaining field offset.
        request = getattr(self.a, 'transmission_check', False)
        if before > (1.e-15 if request else SOLVE_BACKWARD_ERROR_LIMIT):""")
if __name__=='__main__':
    make('repair',False)
    make('guard',True)
