"""Generate the tile fault-injection lists. usage: tgen.py R CAMPAIGN"""
import sys
R, camp = sys.argv[1:3]
G = {'p62': R+'/t/p62/tools/GHOST', 'main': R+'/t/main/tools/GHOST', 'comb': R+'/t/comb/tools/GHOST'}
O = R+'/out/t'
CASE = {'rot': (R+'/geo/rotated80.geo', '1.46', ''), 'pec': (R+'/geo/new/w_type2_pec.geo', '10', 'ppw=200'),
        'sh': (R+'/geo/new/w_type1_dielectric_bridge.geo', '10', 'ppw=60'), 'rot2': (R+'/geo/rotated80.geo', '1.46', 'degree=2 ppw=60')}
def line(tag, rev, case, inj, extra='', method='compressed'):
    geo, f, opt = CASE[case]
    print(f"{tag} {G[rev]} {geo} {f} meters {method} OUT ref={O}/ref_{case}.npz same={O}/clean_{case}.npz env=GHOST_HMATRIX_MIN_UNKNOWNS:0 {opt} inj={inj} tmpdir={O}/tmp_{tag} {extra}".replace('  ', ' ').strip())
payload_stages = [('worker', ''), ('store', ''), ('prefinal', ''), ('postasm', ''), ('infactor', ''), ('postfactor', ''), ('solvecall', 'at=0'), ('solvecall', 'at=1'),
                  ('matmul', 'at=0'), ('matmul', 'at=3'), ('aftersolve', 'at=0'), ('aftersolve', 'at=5'), ('release', '')]
if camp == 'A':    # every stage x array kind, single coefficient 1% of tile RMS, both polarizations (inst 1 = spooled TM on rot)
    for rev in ('p62', 'main'):
        for stage, extra in payload_stages:
            for target in ('dense', 'left', 'right', 'diag'):
                for inst in (0, 1):
                    if rev == 'main' and (inst == 1 or target == 'diag') and stage not in ('postfactor', 'solvecall'): continue
                    line(f"A_{rev}_rot_{stage}{extra.replace('at=', '')}_{target}_i{inst}", rev, 'rot', f"{stage},{target},entry,1e-2,0", f"{extra} inst={inst}")
if camp == 'B':    # kinds of damage at four stages
    for stage, extra in (('worker', ''), ('postasm', ''), ('postfactor', ''), ('solvecall', 'at=1')):
        for target in ('dense', 'left', 'right'):
            for kind, mag in (('entry', '1e-9'), ('entry', '1e-14'), ('row', '1e-3'), ('col', '1e-3'), ('rank1', '1e-3'), ('nan', '0'), ('bitflip', '0'), ('bitflip', '30'), ('bitflip', '62'), ('scale', '1e-9'), ('zero', '0')):
                for seed in (1,):
                    line(f"B_p62_rot_{stage}_{target}_{kind}{mag}_{seed}", 'p62', 'rot', f"{stage},{target},{kind},{mag},{seed}", extra)
    for stage in ('postfactor',):   # same on main for the record
        for kind, mag in (('row', '1e-3'), ('rank1', '1e-3'), ('bitflip', '30'), ('entry', '1e-9')):
            line(f"B_main_rot_{stage}_dense_{kind}{mag}_1", 'main', 'rot', f"{stage},dense,{kind},{mag},1")
if camp == 'C':    # placement, order, grouping and other non-payload state
    for rev in ('p62', 'main'):
        for stage, extra in (('postasm', ''), ('postfactor', ''), ('solvecall', 'at=1')):
            for target, kind in (('order', 'x'), ('group_id', 'x'), ('local_id', 'x'), ('groups', 'x'), ('tileorder', 'x'), ('tileswap', 'plain'), ('tileswap', 'withcrc'), ('tiledrop', 'x'), ('checksum', 'x'),
                                 ('row_max', 'x'), ('row_error', 'x'), ('row_norm', 'x'), ('compression_rows', 'x')):
                if rev == 'main' and (stage != 'postfactor' or target == 'checksum' or kind == 'withcrc'): continue
                for seed in (0, 1):
                    line(f"C_{rev}_rot_{stage}_{target}{kind}_{seed}", rev, 'rot', f"{stage},{target},{kind},1e-2,{seed}", extra)
if camp == 'D':    # before the checksum exists
    for rev in ('p62', 'main'):
        for kind, mag in (('entry', '1e-2'), ('entry', '1e-6'), ('entry', '1e-10'), ('row', '1e-4'), ('rank1', '1e-4'), ('rank1', '1e-8')):
            for at in (0, 7, 30):
                for target in ('dense', 'diag'):
                    if rev == 'main' and at != 7: continue
                    line(f"D_{rev}_rot_precrc_{target}_{kind}{mag}_at{at}", rev, 'rot', f"precrc,{target},{kind},{mag},0", f"at={at}")
if camp == 'E':    # other formulations: PEC (native oracle), sheet + dielectric (sheet scaling), P2
    for case in ('pec', 'sh', 'rot2'):
        for stage, extra in (('worker', ''), ('store', ''), ('postasm', ''), ('infactor', ''), ('postfactor', ''), ('solvecall', 'at=1'), ('matmul', 'at=2'), ('aftersolve', 'at=0')):
            for target in ('dense', 'left', 'right'):
                for inst in (0, 1):
                    if inst == 1 and stage not in ('store', 'postfactor', 'solvecall'): continue
                    line(f"E_p62_{case}_{stage}_{target}_i{inst}", 'p62', case, f"{stage},{target},entry,1e-2,0", f"{extra} inst={inst}")
        for target in ('order', 'group_id', 'tileswap', 'scaling', 'row_max'):
            line(f"E_p62_{case}_postfactor_{target}", 'p62', case, f"postfactor,{target},x,1e-2,0")
        for target in ('dense', 'left'):
            line(f"E_main_{case}_postfactor_{target}", 'main', case, f"postfactor,{target},entry,1e-2,0")
AUTO = 'profile=1 ram=0.62 batch=24'
def auto(tag, rev, extra, env=''):
    geo, f, opt = CASE['rot']
    print(f"{tag} {G[rev]} {geo} {f} meters auto OUT ref={O}/ref_rot.npz same={O}/clean_rot.npz {('env=' + env) if env else ''} tmpdir={O}/tmp_{tag} save={R}/out/fi2/{tag}.npz {extra}".replace('  ', ' ').strip())
if camp == 'F':    # Automatic: hierarchical damage -> tiled replay; then damage or failure of the replay itself
    for rev in ('p62', 'main', 'comb'):
        for h in ('order', 'block'):
            auto(f"F_{rev}_auto_h{h}_cleanreplay", rev, f"{AUTO} hinj={h}")
            for stage, extra in (('worker', ''), ('store', ''), ('postasm', ''), ('infactor', ''), ('postfactor', ''), ('solvecall', 'at=1'), ('matmul', 'at=2'), ('aftersolve', 'at=0'), ('aftersolve', 'at=2')):
                for target in ('dense', 'left', 'right'):
                    if rev != 'p62' and (stage not in ('postfactor', 'worker', 'aftersolve') or h == 'block' or target == 'right'): continue
                    if h == 'block' and stage not in ('postfactor', 'store'): continue
                    auto(f"F_{rev}_auto_h{h}_{stage}{extra.replace('at=', '')}_{target}", rev, f"{AUTO} hinj={h} after_hinj=1 inj={stage},{target},entry,1e-2,0 {extra}")
        if rev == 'main': continue
        for mode in ('memerr', 'interrupt', 'reject'):
            auto(f"F_{rev}_auto_horder_replay{mode}", rev, f"{AUTO} hinj=order replayfault={mode}")
        for ram in ('0.30', '0.40'):
            auto(f"F_{rev}_auto_horder_ram{ram}", rev, f"profile=1 ram={ram} batch=24 hinj=order")
        # tiles are the first attempt (hierarchical disabled); damage, then the fresh tiled replay
        for stage in ('postfactor', 'solvecall', 'store'):
            auto(f"F_{rev}_auto_tilesfirst_{stage}_once", rev, f"{AUTO} inj={stage},dense,entry,1e-2,0", 'GHOST_HMATRIX_MIN_UNKNOWNS:0')
            auto(f"F_{rev}_auto_tilesfirst_{stage}_every", rev, f"{AUTO} inj={stage},dense,entry,1e-2,0 every=1", 'GHOST_HMATRIX_MIN_UNKNOWNS:0')
        auto(f"F_{rev}_auto_tilesfirst_postfactor_ram8", rev, "profile=1 ram=8 batch=24 inj=postfactor,dense,entry,1e-2,0 every=1", 'GHOST_HMATRIX_MIN_UNKNOWNS:0;GHOST_HIERARCHICAL_MIN_UNKNOWNS:100000')
        auto(f"F_{rev}_auto_pilot_dense", rev, f"{AUTO} inj=pilot,dense,entry,1e-2,0", 'GHOST_HMATRIX_MIN_UNKNOWNS:0')
        auto(f"F_{rev}_auto_pilot_left", rev, f"{AUTO} inj=pilot,left,entry,1e-2,0", 'GHOST_HMATRIX_MIN_UNKNOWNS:0')
        auto(f"F_{rev}_auto_clean_tilesfirst", rev, AUTO, 'GHOST_HMATRIX_MIN_UNKNOWNS:0')
        auto(f"F_{rev}_auto_clean", rev, AUTO)
if camp == 'G':    # workers, streaming bistatic output, two frequencies, combined branch
    for stage, extra in (('store', ''), ('postasm', ''), ('postfactor', ''), ('solvecall', 'at=1'), ('aftersolve', 'at=0')):
        for target in ('dense', 'left'):
            line(f"G_p62_rot_t4_{stage}_{target}", 'p62', 'rot', f"{stage},{target},entry,1e-2,0", f"{extra} threads=4")
            line(f"G_comb_rot_{stage}_{target}", 'comb', 'rot', f"{stage},{target},entry,1e-2,0", extra)
    line("G_p62_rot_t4_clean", 'p62', 'rot', "release,dense,entry,0,0", "threads=4")
    geo, f, opt = CASE['rot']
    for rev in ('p62', 'main'):
        for stage, extra in (('solvecall', 'at=0'), ('solvecall', 'at=2'), ('aftersolve', 'at=0'), ('aftersolve', 'at=1'), ('aftersolve', 'at=3'), ('matmul', 'at=5'), ('release', 'at=1')):
            print(f"G_{rev}_rot_bi_{stage}{extra.replace('at=', '')} {G[rev]} {geo} {f} meters compressed OUT env=GHOST_HMATRIX_MIN_UNKNOWNS:0 bistatic=15 step=90 batch=1 same={O}/clean_rot_bi.npz inj={stage},dense,entry,1e-2,0 {extra}")
        for stage, extra in (('solvecall', 'at=4'), ('aftersolve', 'at=5'), ('postfactor', 'inst=2'), ('store', 'inst=3')):
            print(f"G_{rev}_rot_2f_{stage}{extra.replace('at=', '').replace('inst=', 'i')} {G[rev]} {geo} 1.46,1.52 meters compressed OUT env=GHOST_HMATRIX_MIN_UNKNOWNS:0 same={O}/clean_rot_2f.npz inj={stage},dense,entry,1e-2,0 {extra} tmpdir={O}/tmp_G_{rev}_2f_{stage}")
