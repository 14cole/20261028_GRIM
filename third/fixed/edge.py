"""Reproduce the one-edge finding using the raw complex fields, without loading GHOST."""
from analyze import datafile, root, score, save
import numpy as np
def check():
    name='E';freq=2.95
    ref,mode,ok,theta,_=score.truth(name,freq)
    assert ok.all()
    screen=np.load(datafile(name,freq).with_suffix('.npz'))
    standard=np.load(root/'followup'/'E_2.95_meters_1.npz')
    denser=np.load(root/'followup'/'E_2.95_meters_1.5.npz')
    inches=np.load(root/'followup'/'E_2.95_inches_1.npz')
    bare=np.load(root/'followup'/'no_material.npz')
    for k in ['filled','intact','simple']:
        assert np.array_equal(standard[k],screen[k])
    pairs=dict(one=standard['filled']-standard['simple'],
               bare=standard['filled']-bare['one'],
               inches=inches['filled']-inches['simple'],
               fine=denser['filled']-denser['simple'],
               fixed=standard['filled']-standard['intact'],
               rotated=standard['filled']-bare['cycle'],
               lip32=screen['filled32']-screen['intact32'],
               shared=screen['filled32']-screen['copy'])
    largest=max(abs(ref[0]))
    rows=[]
    miss=abs(score.db(pairs['one'][0]/ref[0]))>3
    for i,j in enumerate(theta):
        if not miss[i]:continue
        out=dict(angle=j,depth=-score.db(ref[0,i]/largest),expected=abs(ref[0,i]),
                 mode_expected=abs(mode[0,i]),observed=abs(pairs['one'][0,i]))
        for label,v in pairs.items():
            out[label+'_db']=score.db(v[0,i]/ref[0,i])
            out[label+'_mode_db']=score.db(v[0,i]/mode[0,i])
            out[label+'_mag_pct']=100*abs(abs(v[0,i])-abs(ref[0,i]))/largest
        rows.append(out)
    save('edge.csv',rows)
    print('E 2.95 GHz HH, magnitude of filled minus intact metal')
    for r in rows:
        print('{angle:3g} deg  {observed:.8g} vs {expected:.8g}, {one_db:+.6f} dB ({one_mode_db:+.6f} against modes) at {depth:.4f} dB down, {one_mag_pct:.6f}% peak. Fine {fine_db:+.6f}, both lips {fixed_db:+.6f}, lip32 {lip32_db:+.6f}, shared {shared_db:+.6f} dB'.format(**r))
    for label,z in pairs.items():
        v=score.db(z/ref)
        i,j=np.unravel_index(np.argmax(abs(v)),v.shape)
        print(f"{label} worst {v[i,j]:+.6f} dB at {theta[j]:g} degrees, {['HH','VV'][i]}. Misses {np.count_nonzero(abs(v)>3)}.")
    assert miss.any() and np.array_equal(miss,abs(score.db(pairs['one'][0]/mode[0]))>3)
if __name__=='__main__':check()
