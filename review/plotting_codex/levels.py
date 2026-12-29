from setup_grid import np, grid, request, C, point, db, RcsGrid
from GRIM_Backend.plotting import distribution_analysis as dist, sweep_analysis as sw, engineering_tools as et, iq_tools
from GRIM_Backend.plotting.modes import compare_mode as rf, common, sector_stats_mode as ss, delta_map_mode as delta
from GRIM_Backend.scripting.plotting import plot_datasets


def stats():
    a = np.array([0., 90., 180., 270., 360.])
    f = np.array([1e9,2e9])
    z = np.array([[0,np.nan],[1,1],[10,10],[np.nan,0],[20,0]],complex)
    d = grid(a,f,z)
    s = request(d).plans[0].selection
    cut = ss.SectorCut('case',d,a,s[0],0,s[2],0,tuple(f),common.Sector(0,360,360),'all')
    for mode,interp in [('mean',False),('median',False),('max',False),('percentile',False),('percentile',True)]:
        conf = dict(mode=mode,interpolate=interp,percentile=75)
        print(mode,interp,next(sw.iter_series('case',d,d,s,sweep_axis='frequency',scale='linear',config=conf))[1])
        if mode=='percentile':
            print('sector',ss.cut_statistics(cut,75,interp))
    from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
    for mode in ("mean","max","median","percentile"):
        result = band_statistics_dataset(d,statistic=mode,axes=["azimuth","frequency"],percentile=75,azimuth_band=(0.,360.))
        print("box data",mode,np.unique(result.power))
    print('angles',common.Sector(350,20,360).contains(np.array([0,10,11,349,350,360.])))
    for ag in (False,True):
        field = np.exp(1j*np.radians([[179.],[-179.]]))
        print('phase',sw.reduce_phase(field,sw.options(dict(mode='mean' if ag else 'median'))))
    env = common.StreamingEnvelope(phase_degrees=True)
    for v in (179., -179., np.nan):
        env.update([v])
    print('envelope',env.result())
    env.close()
    a = np.arange(3.)
    d = grid(a,f,np.array([[1,10],[0,1],[1,np.nan]]))
    d2 = grid(a,f,ghz=True,rad=True)
    res = delta.prepare([('A',d),('B',d2)],reference=d,selections=dict(azimuth=a,frequency=f,elevation=[0]),polarization='HH')
    print('delta',res.delta_db)
    d = grid([0],f,units=dict(rcs_log_unit='dBke',linear_quantity='sigma_2d'))
    print('width',d.linear_to_default_db([1,1],frequency_value=f),10*np.log10(2*np.pi*f/C))
    x = np.arange(11.)
    p = np.ones(len(x))
    print('identity',rf.rf_agreement_statistics(x,p,p).score)
    p[-1] = 1e3
    r = rf.rf_agreement_statistics(x,p,np.ones(len(x)))
    print('RF within', r.p95_db, 'actual %',100*np.mean(abs(10*np.log10(p))<=r.p95_db),
          'empirical bound',np.quantile(10*np.log10(p),.95,method='inverted_cdf'))
    for deg in ([60,60],[179,179],[0,180],[0,-180]):
        b = rf.phase_agreement_statistics([0,1],deg,[-179,-179] if deg[0]==179 else [0,0])
        print('phase',deg,'mean, consistency, score',b.mean_error,b.residual_coherence,b.score)


def phases():
    f = np.linspace(9e9,11e9,201)
    z = point([0],f,0,1.25)
    for sign,field in (('+jwt',z),('-jwt',z.conj())):
        delay = 2*1.25/C
        cut = et.dataset_cut(grid([0],f,field,ghz=True))
        print(sign,'delay error s',et.phase_slope_fit(f,field[0],time_sign=sign)['fits'][0]['apparent_delay_s']-delay)
        b = iq_tools.compensate_iq(cut,time_sign=sign,delay_ns=delay*1e9,phase_offset_deg=np.angle(field[0,100],deg=True))
        print('IQ max err',max(abs(b['compensated']['field']-1)))
    left = et.dataset_cut(grid([0],f,z*10))
    right = et.dataset_cut(grid([0],f,z,ghz=True))
    print('channel max error dB',max(abs(et.channel_comparison(left,right)['ratio_db']-20)))
    print('measure', et.measure_trace([1,2],[0,20],y_label='dBsm')['mean'])


def cdf():
    for n in range(2,102,2):
        a = np.arange(float(n))
        f = np.array([1e9])
        z = np.ones((n,1))
        z[n//2:] = 10
        d = grid(a,f,z)
        config = dist.options(dict(weighting='azimuth'))
        r = dist.prepare_curve('case',d,request(d).plans[0].selection,'all',config,scale='dbsm')
        if n==2:
            print('cdf ordinary',dist.prepare_curve('case',d,request(d).plans[0].selection,'all',dist.options(),scale='dbsm')['median'])
        if r['median']>1:
            print('first symmetric P50 failure',n,repr(r['cdf'][0]),r['median'])
            fig = plot_datasets([('case',d)],mode='cdf',azimuths=a,elevations=[0],frequencies=f,
                                polarization='HH',cdf_options=config)
            print('script',fig.axes[0].lines[0].get_label())
            break


if __name__ == '__main__':
    stats()
    phases()
    cdf()

    # Elevation x frequency grid. Both cuts use the same power population.
    power = np.array([[0,1,100,np.nan],[1,100,1,100]],float).T
    d = RcsGrid(np.arange(4.),[0.,5.],[1e9,2e9],['HH'],
                rcs_power=np.repeat(power[:,:,None,None],2,axis=2), units=dict(frequency='Hz'))
    for mode in ('mean','median'):
        fig = plot_datasets([('case',d)],mode='elevation_sweep',azimuths=d.azimuths,
            elevations=d.elevations,frequencies=[1e9],polarization='HH',sweep_options=dict(mode=mode))
        print('elevation',mode,fig.axes[0].lines[0].get_ydata())
