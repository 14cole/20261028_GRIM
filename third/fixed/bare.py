"""Check the unmarked rectangle with no dielectric data and a common first point."""
from followup import draw,here,controls,angles,pair,save,score,np,freq
import sys
def bare(kind):
    text=draw('E','one' if kind=='one' else 'plain','meters')
    lines=text.splitlines()
    assert lines[-2]=='Dielectrics:'
    lines=lines[:-1]
    if kind=='cycle':
        lines[3:9]=lines[4:9]+lines[3:4]
    text='\n'.join(lines)+'\n'
    (here/f'E_bare_{kind}.geo').write_text(text)
    shape=pair.build_geometry_snapshot(*pair.parse_geometry(text))
    assert len(shape['segments'])==1
    assert len(shape['segments'][0]['point_pairs'])==(4 if kind=='one' else 6)
    result=pair.s.solve_monostatic_rcs_2d(shape,[freq],angles.tolist(),geometry_units='meters',
                                         execution_options=controls)
    meta=result['metadata']
    assert meta['quality_gate']['passed'] and not meta.get('mesh_convergence_certified')
    return pair.amplitudes(result),meta['panel_count']
def test():
    path=here/'no_material.npz'
    if not path.exists() or '--redo' in sys.argv:
        output={}
        for kind in ['one','plain','cycle']:
            output[kind],output[kind+'_panels']=bare(kind)
        np.savez(path,**output)
    d=np.load(path)
    m=np.load(here/'E_2.95_meters_1.npz')
    r,b,ok,theta,_=score.truth('E',freq)
    assert ok.all()
    rows=[]
    for kind in ['one','plain','cycle']:
        old='simple' if kind=='one' else 'intact'
        z=m['filled']-d[kind]
        baseline=m['filled']-m[old]
        for i,pol in enumerate(['HH','VV']):
            change=score.db(z[i]/baseline[i])
            error=score.db(z[i]/r[i])
            second=score.db(z[i]/b[i])
            j=np.argmax(abs(error))
            row=dict(kind=kind,pol=pol,panels=int(d[kind+'_panels']),
                     same_complex=np.array_equal(m[old][i],d[kind][i]),angle=theta[j],
                     max_change_db=max(abs(change)),error_db=error[j],mode_db=second[j],
                     misses=sum(abs(error)>3),mode_misses=sum(abs(second)>3))
            print('{kind} {pol} {panels} panels, max shift {max_change_db:.7g} dB, error {error_db:+.6f} dB, misses {misses}'.format(**row))
            rows.append(row)
    save('bare.csv',rows)
if __name__=='__main__':test()
