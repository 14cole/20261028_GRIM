"""Direct all-row dense references at reduced scale, same outlines and materials."""
import large,trial,sys
def control(key):
    s,path,u,f,p=large.shape(key)
    if key=='skew3750':
        return large.probe.sketch(750),path,u,f,p
    for seg in s['segments']:
        seg['properties'][1]=str(round(int(seg['properties'][1])*.135))
    return s,path,u,{'magnetic':1.6,'shield15':2.75,'cards':3.5}[key],p
if __name__=='__main__':
    key,arm=sys.argv[1:]
    assert key in large.keys and arm in ('base','radial','direct')
    if arm=='radial':
        import radial
        radial.install()
    d=large.here/'work'/('small'+key)
    d.mkdir(exist_ok=True)
    trial.specimen=control
    trial.entry(key,'dense' if arm=='direct' else 'stock',0,d,arm)
