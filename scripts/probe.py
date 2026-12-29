"""Witnesses. FAIL means disagreement with the stated expectation, not a test crash."""
from window import *
import json, shutil
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from unittest.mock import patch
p=ppt
def db(x):
    with np.errstate(divide='ignore'):
        return 10*np.log10(np.array(x,float))
def check(label,actual,want,bad=None):
    if isinstance(want,(str,bool,bytes)):
        if bad is None: bad=not want if isinstance(want,bool) else want+want[:1]
        same=lambda x:actual==x
    else:
        want=np.asarray(want,float)
        if bad is None:
            bad=want.copy()
            bad.flat[0]=bad.flat[0]+.02 if np.isfinite(bad.flat[0]) else 0
        def same(x):
            return np.shape(actual)==np.shape(x) and np.allclose(actual,x,rtol=1e-8,atol=1e-6,equal_nan=True)
    if not same(want):
        print('FAIL',label,repr(actual)[:350],'expected',str(want)[:250])
    else:
        assert not same(bad),('ineffective control',label)
        print('PASS',label)
def select(*indices):
    checks(p.dataset_list,indices)
def panel(kind=None):
    if kind: choose(kind)
    assert p.build_preview(),p.last_error
    pump(.05)
    return p.preview_plan.slides[0].plots[0].plot
def export(tag):
    path=png()
    while p.job_is_running():pump(.1)
    data=json.loads(path.read_text())
    img=path.parent/data['slides'][0]['plots'][0]['relative_path']
    shutil.copyfile(img,out/(tag+'.png'))
    return data
def band(lo,hi,percent=75,interp=False):
    choose('Frequency sweep')
    choose('Percentile across')
    for spin,target in [(p.azimuth_band_min_spin,lo),(p.azimuth_band_max_spin,hi),(p.azimuth_percentile_spin,percent)]:
        spin.setValue(target)
        assert abs(spin.value()-target)<1e-6
    p.azimuth_interpolate_check.setChecked(interp)
    return panel()
def ink(tag,x,y,bad_y,expect=True):
    """Read actual preview panel and PNG near a known point. Use the drawn axes transform only as ruler."""
    original=Figure.savefig
    captures=[]
    def capture(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        if self.axes and self.axes[0].lines:
            ax=self.axes[0]
            a=math.radians(x) if ax.name=='polar' else x
            coords=ax.transData.transform([(a,y),(a,bad_y)])
            captures.append((self.dpi,coords))
        return result
    with patch.object(Figure,'savefig',capture):
        panel()
        preview=np.asarray(next(ax.images[0] for ax in p.preview_canvas.figure.axes if ax.images).get_array())[:,:,:3]*255
        export(tag)
    for dpi,im in [(120,preview),(160,np.asarray(Image.open(out/(tag+'.png')).convert('RGB')))]:
        coords=next(c for d,c in captures if d==dpi)
        def has(pair):
            j,i=round(pair[0]),round(im.shape[0]-pair[1])
            assert 3<i<im.shape[0]-4 and 3<j<im.shape[1]-4
            pixels=im[i-3:i+4,j-3:j+4].astype(float)
            return bool(((pixels[:,:,2]-pixels[:,:,0]>75)&(pixels[:,:,0]<90)).any())
        check(f'{tag} {dpi}dpi control position',has(coords[1]),False)
        check(f'{tag} {dpi}dpi expected point',has(coords[0]),expect)
