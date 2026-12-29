import sys, numpy as np, time
from isar_kit import *
from GRIM_Backend.plotting.modes import isar_mode as im
from GRIM_Backend.isar.masking import image_from_band, finish_cut
from GRIM_Backend.isar.geometry import aperture_bands
rng = np.random.default_rng(3)
def mask_image(d, az_ids=None, f_ids=None, **opt):
    az_ids = list(range(len(d.azimuths))) if az_ids is None else az_ids
    f_ids = list(range(len(d.frequencies))) if f_ids is None else f_ids
    bands, centers = aperture_bands(az_ids, np.asarray(d.azimuths))
    fh = np.asarray(d.frequencies)[f_ids]*1e9
    p = dict(dataset=d, bands=bands, freq_indices_sorted=f_ids, elev_idx=0, elevation_deg=float(d.elevations[0]), pol_idx=0,
             freq_hz=fh, df=float(np.mean(np.diff(fh))), unit_scale=1., az_target_deg=None, az_center_deg=None, band_centers=centers,
             window_name='Hanning', recon='auto', retain_complex=True, retain_mask_source=True, unit_name='m')
    p.update(opt)
    r = im.compute_bands(p)
    if isinstance(r, str): raise SystemExit(r)
    return image_from_band(r[0][0], p), r[0][0]
def level(F1, F0):
    """level of F1 relative to F0 in dB and phase difference, coherent projection"""
    ok = np.isfinite(F1) & np.isfinite(F0)
    c = np.vdot(F0[ok], F1[ok])/np.vdot(F0[ok], F0[ok])
    r = np.linalg.norm((F1-F0)[ok])/np.linalg.norm(F0[ok])
    return 20*np.log10(abs(c)), np.degrees(np.angle(c)), 20*np.log10(r)
f = np.arange(8, 12.0001, .04)
pts = [(0.3, -0.4, 0., .3), (-1.0, 0.7, -20., 1.), (1.2, 0.9, -30., 2.), (-0.7, -1.1, -40., -1.)]
def run(name, az, noise=None, el=0., veh=False, **opt):
    fld = field_vehicle if veh else field_canon
    each = [fld([p], az, f, el) for p in pts]
    F = sum(each)
    if noise is not None:
        F = F + 10**(noise/20)/np.sqrt(4*np.pi)*(rng.normal(size=F.shape)+1j*rng.normal(size=F.shape))/np.sqrt(2)
    d = grid(az, el, f, F, extra=VEH if veh else None)
    t0 = time.time()
    img, band = mask_image(d, **opt)
    con = band['image_contract']
    bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2])
    for i, (x, y, db, ph) in enumerate(pts):
        px, py = np.dot(bx, (x, y)), np.dot(by, (x, y))
        h = .3
        v = [(px-h, py-h), (px+h, py-h), (px+h, py+h), (px-h, py+h)]
        im_in, ds_in = finish_cut(img, v, include=True, name='in')
        im_ex, ds_ex = finish_cut(img, v, include=False, name='ex')
        order = np.argsort(np.asarray(az), kind='stable')
        Fi = np.asarray(ds_in.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); Fe = np.asarray(ds_ex.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi)
        if Fi.shape[0] != len(az): print('  looks', Fi.shape[0], 'of', len(az)); keep = slice(0, Fi.shape[0])
        E = [e[order][:Fi.shape[0]] for e in each]
        l, p, r = level(Fi, E[i])
        rest = [level(Fe - sum(E[j] for j in range(len(pts)) if j not in (i, m)), E[m])[:3] for m in range(len(pts)) if m != i]
        others = level(Fe, sum(E[j] for j in range(len(pts)) if j != i))
        print(f'{name:24s} cut {db:5.0f} dBsm: in {l:+6.2f} dB {p:+6.1f} deg err {r:6.1f} dB | exclude vs others {others[0]:+6.2f} dB {others[1]:+6.1f} deg err {others[2]:6.1f} | az same {np.allclose(ds_in.azimuths, np.sort(az)[:Fi.shape[0]])}', flush=True)
    print(f'{time.time()-t0:.1f} s; note: {band.get("isar_metadata_notes")}')
which = sys.argv[3] if len(sys.argv) > 3 else 'a'
if which == 'a':
    run('20 deg', np.arange(-10, 10.01, .2))
    run('20 deg vehicle at 30', np.arange(20, 40.01, .2), veh=True)
    run('20 deg vehicle seam', np.r_[np.arange(0, 10.01, .2), np.arange(350, 359.9, .2)], veh=True)
    run('20 deg noise -40 rms', np.arange(-10, 10.01, .2), noise=-40)
if which == 'b':
    run('60 deg composite', np.arange(0, 60.01, .4))
    run('120 deg veh composite', np.arange(-60, 60.01, .5), veh=True)
if which == 'c':
    run('40 deg coherent', np.arange(0, 40.01, .4), aperture_mode='coherent')
    run('el 30 deg', np.arange(-10, 10.01, .2), el=30.)
    run('el 30 deg veh', np.arange(-10, 10.01, .2), el=30., veh=True)
