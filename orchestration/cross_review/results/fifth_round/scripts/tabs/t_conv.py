"""Every reader of a time convention against many spellings."""
import warnings, tempfile, os, numpy as np
warnings.simplefilter('ignore')
from GRIM_Backend.datasets.phase_conventions import declared_time_sign, plot_phase_conventions
from GRIM_Backend.datasets.metadata import canonical_time_convention
from kit import *
SP=['exp(-jwt)','exp(+jwt)','exp(jwt)','exp(-iwt)','exp(iwt)','EXP(-JWT)','exp( - j w t )','exp(-j*omega*t)','exp(-iωt)','exp(−jωt)','exp(–jwt)','e^{-jwt}','e^{jwt}','e^(-jwt)','e^-jwt','e^{-i\\omega t}','exp{-jwt}','exp[-jwt]','-jwt','-iwt','- j w t','jwt','iwt','+iwt','exp(-1j*w*t)','exp(-jwt+jkr)','exp(-j2*pi*f*t)','exp(-j2πft)','exp(-i 2 pi f t)','engineering','physics','physicist','negative','exp(j(wt-kr))','exp(-j(wt-kr))','exp(jwt-jkr)','exp(-i*w*t)\n','exp(-j\tw t)', 'exp(-j·ω·t)','exp(-jΩt)','exp(-j w*t)', 'exp(+1i*omega*t)']
az=np.arange(-5,5.01,.25); f=np.arange(9,11.001,.05); F=field([(0.5,1.0,0.)],az,f)
print('%-20s %-10s %-22s %-28s %-24s %-14s %s'%('spelling','ISAR','canonical (I/Q, math)','PIO export','Range Cal','I/Q sign','ISAR notes'))
def attempt(fn):
    try: return fn()
    except Exception as e: return 'REFUSED '+str(e)[:60]
for s in SP:
    d=grid(az,0.,f,F,extra=dict(time_convention=s))
    notes=[]; sg=plot_phase_conventions(d,notes=notes)[0]
    can=canonical_time_convention(s)
    def ex():
        p=os.path.join(tempfile.mkdtemp(dir='.'),'x.pio')
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always'); d.save_pio(p) if hasattr(d,'save_pio') else None
        return 'conjugated' if any('conjugated' in str(x.message) for x in w) else 'as is'
    pio=attempt(ex)
    b=attempt(lambda: image(d)[0]); 
    note='' if isinstance(b,str) else [str(n)[:90] for n in (b.get('image_contract',{}).get('metadata_notes') or b.get('metadata_notes') or [])]
    if not isinstance(b,str): l=level(b,.5,1.,.1)[0]; m=level(b,-.5,-1.,.1)[0]; pl='image at +' if l>m else 'image at -'
    else: pl=b
    iq='-jwt' if can=='-jwt' else '+jwt'
    print('%-20r %-10s %-22s %-28s %-14s %-12s %s'%(s,sg,can[:22],pio[:28],iq,pl,note))
