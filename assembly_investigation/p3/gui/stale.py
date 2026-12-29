"""Can a save after a timestamp-preserving replacement certify a stale result?"""
from test_window import root,here,Path,np,QApplication,headless,FeatureAssemblyPanel,service,os,tempfile,time,csv
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe

def trial(d,keep):
    f=d/'body.grim'
    with np.load(root/'GRIM_Backend/assembly/example/rocket.grim') as x:
        data=dict(x)
    def write(scale):
        with f.open('wb') as out:
            np.savez(out,**{**data,'rcs_complex':scale*data['rcs_complex']})
    write(1.)
    stat=f.stat()
    output=d/'test.grim'
    recipe=d/'test.assembly.json'
    headless.Vehicle(f).build(output)
    p=FeatureAssemblyPanel()
    p._draft_path=d/'draft'/'test.assembly.json'
    p.set_service(service)
    p.show()
    def wait():
        deadline=time.monotonic()+30
        for _ in range(4):
            app.processEvents()
            while p.job_is_running() or p._geometry_preview_timer.isActive():
                time.sleep(.01)
                app.processEvents()
                assert time.monotonic()<deadline
    p.load_recipe_path(recipe)
    wait()
    assert p._result_files()
    write(2.)
    assert stat.st_size==f.stat().st_size
    os.utime(f,ns=(stat.st_atime_ns,stat.st_mtime_ns+(0 if keep else 10**9)))
    assert not read_feature_assembly_recipe(recipe).result_is_current
    before=bool(p._result_files())
    p.save_vehicle_action.trigger()
    wait()
    after=read_feature_assembly_recipe(recipe).result_is_current
    with np.load(output) as x:
        old=x['rcs_complex']
    headless.run_recipe(recipe)
    with np.load(output) as x:
        new=x['rcs_complex']
        assert np.allclose(new,2*old)
        print('kept timestamp, live current, reopened current, dB old-new',keep,before,after,20*np.log10(abs(old[0,0,0,0]/new[0,0,0,0])))
        if keep:
            with open(here/'stale.csv','w',newline='') as out:
                writer=csv.writer(out,lineterminator='\n')
                writer.writerow(['az_deg','el_deg','GHz','pol','old_dbsm','rebuilt_dbsm','old_minus_rebuilt_db','rebuilt_below_cut_peak_db'])
                for a,e,b,h in np.ndindex(old.shape):
                    pred,ref=abs(old[a,e,b,h]),abs(new[a,e,b,h])
                    if ref==0: continue
                    peak=abs(new[:,e,b,h]).max()
                    writer.writerow([x['azimuths'][a],x['elevations'][e],x['frequencies'][b],x['polarizations'][h],10*np.log10(4*np.pi*pred**2),10*np.log10(4*np.pi*ref**2),20*np.log10(pred/ref),20*np.log10(peak/ref)])
            import matplotlib
            matplotlib.use("Agg")
            from matplotlib import pyplot as plt
            fig,(top,bot)=plt.subplots(2,1,sharex=True,figsize=(8,5),height_ratios=(3,1),layout="constrained")
            for z,name in ((old,"Saved result, reported current"),(new,"Rebuilt result")):
                top.plot(x['azimuths'],10*np.log10(4*np.pi*abs(z[:,0,0,0])**2),label=name,linewidth=1.2)
            top.set_title("Body file replaced with unchanged size and date  •  2 GHz VV, elevation 0°")
            top.set_ylabel("RCS (dBsm)")
            top.legend()
            bot.plot(x['azimuths'],20*np.log10(abs(old[:,0,0,0]/new[:,0,0,0])))
            bot.axhspan(-3,3,color="green",alpha=.12)
            bot.set(xlim=(0,359),ylim=(-8,4),xlabel="Azimuth (degrees)",ylabel="Error (dB)")
            fig.savefig(here/'stale.png',dpi=130)
    p.close()
    p.deleteLater()
    app.processEvents()
    assert before==after==keep
if __name__=='__main__':
    app=QApplication([])
    for keep in (True,False):
        with tempfile.TemporaryDirectory() as tmp:
            trial(Path(tmp),keep)
