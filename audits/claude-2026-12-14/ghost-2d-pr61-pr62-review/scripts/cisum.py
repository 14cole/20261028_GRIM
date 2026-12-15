import re, sys, glob, os
for path in sorted(glob.glob(os.path.join(sys.argv[1], 'job_*.log'))):
    t = open(path, errors='replace').read(); lines = t.splitlines()
    def find(p, n=3): return [re.sub(r'^\S+Z ', '', l)[:230] for l in lines if re.search(p, l)][:n]
    print('==', os.path.basename(path))
    for label, p, n in (('image', r'Image: |Version: 2026|Runner Image', 3), ('merge', r'HEAD is now at|Merge [0-9a-f]{40} into', 2), ('python', r'Successfully set up CPython|Python 3\.\d+\.\d+', 2),
                        ('pkgs', r'^\S+ (numpy|scipy|psutil)\s+\d|numpy==|scipy==', 4), ('env', r'GHOST_HMATRIX_PROJECTION_CHECK|GHOST_2D_DIRECT_FLUX|GHOST_HMATRIX_SHEET_PAIR', 4),
                        ('dll', r'ghost_far\.dll|sha256|loaded|symbols', 6), ('ran', r'Ran \d+ tests|^\S+ OK|FAILED|skipped=', 4), ('direct', r'test_twod_direct_flux|DirectFlux', 8),
                        ('tile', r'test_twod_tile_integrity', 12), ('audit', r'relative_peak_error|peak_error|backward|sheet_pair|scratch|spooled|tile_integrity|"case"|dofs', 30)):
        for l in find(p, n): print('  ', label, '|', l)
