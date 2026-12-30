"""Check complex normalization against the 60 mm blank without using the hybrid."""
from score import *
def field_checks():
    df=pd.read_csv(HERE/'levels.csv')
    pieces=[]
    for f in [3,5]:
        blank=array(HERE/'checks'/f'blank_{f}.npz')
        for key in CASES:
            s=df[(df.target==key)&(df.GHz==f)][['target','GHz','az_deg','el_deg','pol',
                    'reference_dBsm','depth_dB','range_dB','settled','bare_dBsm']].copy()
            ghost=array(R2/f'coupled_{key}_4_{f}_8_48.npz','bare')[-1]
            full=array(R2/f'direct_{key}_3_{f}.npz')
            identity=ghost+(full-blank)
            s['blank_EFIE_dBsm']=level(blank).flatten()
            s['blank_minus_GHOST_dB']=s.blank_EFIE_dBsm-s.bare_dBsm
            s['blank_minus_GHOST_deg']=np.angle(blank*ghost.conj(),deg=True).flatten()
            s['blank_difference_m']=abs(blank-ghost).flatten()
            s['full_length_dBsm']=level(identity).flatten()
            s['full_length_delta_dB']=s.full_length_dBsm-s.reference_dBsm
            pieces.append(s)
    save(pd.concat(pieces),'check.csv')
if __name__=='__main__':
    if len(sys.argv)>1:
        from short import generate,body,fx
        # This control retains both original ends.
        np.testing.assert_allclose(fx.body(3),body(3,60,0,False),atol=1.e-15)
        (HERE/'checks').mkdir(exist_ok=True)
        for f in [3,5]:
            np.savez(HERE/'checks'/f'blank_{f}.npz',**generate('bare',3,60,f))
    field_checks()
