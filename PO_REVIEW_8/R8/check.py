"""Check stored estimates against independent dimension counts and the solved R2 records."""
from model import *
import model
from unittest.mock import patch

def check():
    def read(file):return pd.read_csv(HERE/(file+'.csv'),float_precision='round_trip')
    actual=read('projection')
    stages=read('stages').set_index('g')
    with patch.object(model,'measurements',wraps=measurements) as source:
        pred=predict(read('geometry'))
        source.assert_called_once_with([5,6])
    d=validate(pred)
    pd.testing.assert_frame_equal(d,actual,check_dtype=False)
    np.testing.assert_array_equal(d.g,np.arange(5,20))
    # A tube has 16g sectors and 3g+2 rows. Tip panels replace the
    # removed root patches one for one. Four sides per fin fill the gap.
    triangles=2*16*d.g*(3*d.g+2)+4*4*np.rint(1.5*d.g)*(3*d.g+d.g//2)
    np.testing.assert_array_equal(d.triangles,triangles)
    np.testing.assert_array_equal(d.ends,32*d.g)
    np.testing.assert_array_equal(d.root,8*(3*d.g+d.g//2))
    np.testing.assert_array_equal(3*d.triangles+d.ends,2*d.rows)
    np.testing.assert_array_equal(d.rows,4*d.sector)
    np.testing.assert_array_equal(d['rank']+368,d.meridian_rows)
    np.testing.assert_allclose(d.min_seam_mm,38.1)
    np.testing.assert_allclose(d.max_seam_mm,215.9)
    assert (d.audit<1e-9).all() and (d['rank']<=112).all()
    for row in d.iloc[:3].itertuples():
        with np.load(R2/f'fields_{row.g}_10_16_high.npz') as z:
            for name in ['unique','rows','triangles','ends','band_mm']:
                np.testing.assert_allclose(z[name],getattr(row,name))
            assert z['audit'][:,1].sum()==row.meridian_rows and len(z['root_xyz'])==row.root
            np.testing.assert_allclose(row.table_GB,row.actual_table_GB)
            # These rounded stage records describe the original runs. A new
            # R2 run may have different timings and a different peak.
            assert max(stages.loc[row.g,'projection_residual'],z['projection'])<2e-9
            assert stages.loc[row.g,'projected_MiB']>stages.loc[row.g,'start_MiB']
            print('assembly residual GB above 9D for g',row.g,
                round(stages.loc[row.g,'projected_MiB']*2**20/GB-9*row.sector_GB,6))
    assert (d.iloc[3:][['actual_cpu_s','actual_GB','actual_wall_s']].isna()).all().all()
    assert (d.stress_cpu_s>=d.pred_cpu_s).all()
    assert (d.stress_GB>=d.pred_GB).all() and (d.arrays_GB<=d.pred_GB).all()
    limits=read('budgets')
    pd.testing.assert_frame_equal(budgets(d),limits,check_dtype=False)
    for r in limits.itertuples():
        assert r.at_GB<=r.limit_GB<r.next_GB
        assert (d.loc[d.g<=r.last_g,r.scenario]<=r.limit_GB).all()
    assert (HERE/'capacity.png').stat().st_size>10000
    from levels import levels
    cuts=read('levels')
    pd.testing.assert_frame_equal(cuts,levels(),check_dtype=False)
    assert len(cuts)==432
    peak=cuts.groupby(['el_deg','pol']).ref_dBsm.transform('max')
    np.testing.assert_allclose(cuts.depth_dB,peak-cuts.ref_dBsm)
    depth=read('depth').set_index(['depth_from_dB','el_deg','pol'])
    for (dep,el,pol),part in cuts.groupby(['depth_from_dB','el_deg','pol']):
        misses=[]
        for g in [5,7]:
            delta=part[f'g{g}_dBsm']-part.ref_dBsm
            np.testing.assert_allclose(part[f'g{g}_dB'],delta)
            misses.append((abs(delta)>3).sum())
        assert depth.loc[(dep,el,pol)].tolist()==[len(part),*misses]
    assert (HERE/'band.png').stat().st_size>10000
    print('R8 verified 15 geometries, 3 measured runs and 16 budget crossings.')

if __name__=='__main__':check()
