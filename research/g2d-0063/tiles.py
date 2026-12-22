"""A separate rescue-path experiment based on the rebuilt candidate."""
from pathlib import Path
import shutil,sys
from campaign import arms,audit
def build(dest):
    shutil.copytree('final/candidate',dest)
    root=Path(dest)/'ghost_backend/compressed'
    def update(name,fn):
        f=root/(name+'.py')
        src=f.read_bytes()
        new=fn(f.read_text()).encode()
        if b'\r\n' in src:new=new.replace(b'\n',b'\r\n')
        assert new!=src
        f.write_bytes(new)
    def tile(s):
        s=s.replace("        self._sheet_scaling = None","""        from ghost_backend.compressed.hmatrix import _multiple_transmitting_interfaces
        self.transmission_check = _multiple_transmitting_interfaces(getattr(oracle, 'layout', None))
        self._sheet_scaling = None""").replace("if self.sheet_dielectric:", "if self.sheet_dielectric or self.transmission_check:")
        if dest=='checked':
            s=s.replace('        magnitude=abs(raw)\n        scaled_magnitude=', '''        if accepted and self.transmission_check:
            # Also test every physical equation against its own tile norm.
            # Exact data are still live here. Normal byte limits still apply.
            row_error = np.linalg.norm(raw - physical, axis=1)
            if np.any(row_error > self.tolerance * np.linalg.norm(physical, axis=1)):
                raw, tail = physical, original_tail
                payload, accepted = (raw, None), False
        magnitude=abs(raw)
        scaled_magnitude=''')
        return s
    def solve(s):
        s=s.replace("if getattr(self.a, 'sheet_dielectric', False):", "if getattr(self.a, 'sheet_dielectric', False) or getattr(self.a, 'transmission_check', False):")
        i=s.index('    def _sheet_refine(')
        j=s.index('    def reconstruction_errors(',i)
        t=s[i:j].replace('        before = float(','''        kind = 'transmission' if getattr(self.a, 'transmission_check', False) else 'sheet'
        before = float(''').replace("'sheet_before'","kind + '_before'").replace("'sheet_corrected_columns'","kind + '_corrected_columns'").replace("'sheet_corrected_batches'","kind + '_corrected_batches'").replace("'sheet_checked_error'","kind + '_checked_error'").replace("'Nonfinite equilibrated sheet solve residual.'","f'Nonfinite equilibrated {kind} solve residual.'").replace("'Nonfinite corrected sheet residual.'","f'Nonfinite corrected {kind} residual.'").replace("'Sheet correction failed its backward error checks.'","f'{kind} correction failed its backward error checks.'")
        return s[:i]+t+s[j:]
    update('operator',tile)
    update('factor',solve)

if __name__=='__main__':
    arms.update(checked='checked',solve='solve')
    if 'build' in sys.argv:
        for key in ['checked','solve']:build(key)
    for k in sys.argv[1:]:
        if k=='build':continue
        audit('recovery_check',k,['checked','solve'] if k=='extreme' else ['checked'],kit='q/force')
