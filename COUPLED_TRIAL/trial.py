"""Reproduce step 1. No field, score or material calculation is performed."""
import argparse
import json
import math
from pathlib import Path

from mesh import NAMES, rebuild

HERE = Path(__file__).resolve().parent
CAP = 24_000_000_000
RHS = 2 * 724
PROBES = 3 * 192
CASES = [(name, g) for name in NAMES for g in (3, 6, 10)]


def whole(r):
    # fullwave.hierarchy.plan_factor_disk and fullwave.solver._preflight.
    mem = r["fw_incore"]
    seconds = r["fw_compute_s"] + r["preflight_s"]
    if r["fw_min"] <= CAP < mem:
        seconds += (mem-CAP)*(2+math.ceil(724/r["chunk"]))/450e6
        mem = CAP
    return sum(r["fw_sizes"]), seconds, mem, r["fw_disk"]


def work(n, sizes, rhs):
    """Leading complex multiply-add counts for one nonnegative order."""
    return n**3/3 + sum(n*(n+b)*(b+rhs) for b in sizes)


def assembly(r, n, m):
    # R18/R4 center and R19/R4 D7. Remove direct triangle fill and probes.
    a = 1066.159664888 - 517.655089686 - 44.160130344
    d = 945.721394155 - 520.376203099 - 30.4953224
    w0 = work(1464, [4938], 6)
    ratio_work = work(984, [4938], 6)/w0
    ratio_table = (16177*408)/(9942*410)
    dense = (a*ratio_table-d)/(ratio_table-ratio_work)
    assert 0 < dense < a

    sizes = r["band_sizes"]
    fill = 517.655089686*(r["triangles"]/13104)**2*4/len(sizes)
    table = (a-dense)*r["sources"]*(r["near_rows"]+r["far_rows"])/(9942*410)
    schur = dense*work(n, sizes, RHS)/w0
    probes = 44.160130344*(n/1464)*(sum(sizes)/4938)*(192/340)
    # Ideal four-way CPU scaling throughout. Count one update for each
    # +/- order pair, including both parities on the mirrored drawing.
    return (fill + (table+schur+probes)*(m+1)/41)/4


def coupled(r):
    # GHOST basis_mask leaves 2L-2 unknowns per order and one extra
    # tangential column at each axis end for each of m=+1,-1.
    m = max(24, math.ceil(2*math.pi*r["radius"]*r["GHz"]/.299792458 + 18))
    n = 2*r["intervals"]-2
    sizes = r["band_sizes"]
    total = sum(sizes) + (2*m+1)*n + 4
    width, squares = max(sizes), sum(b*b for b in sizes)
    rows = r["near_rows"] + r["far_rows"]
    # Peak models in complex doubles. G is common across parities.
    # Include one Schur update, two couplings and one solved copy, plus
    # the modal LU and original. Exclude transient Python/BLAS buffers.
    maps = sum(sizes)*(RHS+PROBES//len(sizes))
    green = 12*rows*r["sources"]
    elimination = squares + width**2 + green + 3*width*n + 2*n*n + maps
    fit = squares + width**2 + maps + width*(3*RHS+3*PROBES//len(sizes))
    mem = 16*max(elimination, fit)
    # Four-thread dense LU and substitution coefficients from
    # fullwave.forecast.surface_seconds, two solves plus probe adjoints.
    solve = sum(4.3e-11*b**3 + 8.e-11*b*b*(2*RHS+PROBES//len(sizes))
                for b in sizes)
    seconds = r["preflight_s"] + assembly(r, n, m) + solve
    return total, seconds, mem, 0


def screen(r, outboard=False):
    # Give all triangle storage, far rows and other workspaces away.
    return 16*12*r["near_rows"]*r["outboard_sources" if outboard else "sources"]


def fmt(cost):
    n, seconds, ram, disk = cost
    return f"{n:,} | {seconds/60:,.1f} | {ram/1e9:,.2f} | {disk/1e9:,.2f}"


def row(r):
    c, f = coupled(r), whole(r)
    name = "seven fins" if r["body"] == "seven" else "cad_"+r["body"]
    return (f'| {name} | {r["GHz"]} | bare | 0 | — | — | {fmt(c)} | {fmt(f)} |'
            f' {f[1]/c[1]:.2f}× | {screen(r)/1e9:.2f} |')


def verify(r):
    assert 3*r["triangles"]+r["rim"] == 2*sum(r["band_sizes"])
    assert 0 < r["outboard_sources"] <= r["sources"] <= 7*r["triangles"]
    assert 0 < r["outboard_triangles"] <= r["triangles"]
    assert 0 < r["near_rows"] <= r["near_rows"]+r["far_rows"] <= 5*r["intervals"]
    assert len(r["fw_sizes"]) == len(r["band_sizes"]) == 1+(r["body"] == "seven")
    assert 0 < r["fw_min"] <= r["fw_incore"]
    assert r["preflight_s"] > 0 and r["fw_compute_s"] > 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="remesh from pinned Git inputs")
    parser.add_argument("--case", nargs=2, metavar=("NAME", "GHZ"))
    parser.add_argument("--check", action="store_true", help="verify the archived handoff")
    args = parser.parse_args()
    data = json.loads((HERE/"plans.json").read_text())
    archive = {(r["body"], r["GHz"]): r for r in data}
    assert list(archive) == CASES and len(data) == len(CASES)
    cases = CASES
    if args.case:
        key = (args.case[0], int(args.case[1]))
        if key not in archive:
            parser.error(f"expected one of {NAMES} and 3, 6 or 10")
        cases = [key]
    records = rebuild(cases) if args.live else (archive[k] for k in cases)
    for r in records:
        verify(r)
        if args.live:
            saved = archive[r["body"], r["GHz"]]
            changed = [k for k in saved if k != "preflight_s" and r[k] != saved[k]]
            if changed:
                print("Changed from archive:", {k:(saved[k], r[k]) for k in changed})
        print(row(r), flush=True)
    if args.check:
        for r in data:
            verify(r)
        for name in NAMES:
            assert len({r["cad_sha256"] for r in data if r["body"] == name}) == 1
        handoff = (HERE/"HANDOFF.md").read_text().splitlines()
        assert [row(r) for r in data] == [s for s in handoff if " | bare | " in s]
        ten = [r for r in data if r["GHz"] == 10]
        fits = sum(coupled(r)[2] <= CAP for r in ten)
        survivors = sum(screen(r) <= CAP for r in ten)
        assert fits <= survivors <= sum(screen(r, True) <= CAP for r in ten) < 3
        assert sum(screen(r)/2 <= CAP for r in ten) < 3
        print(f"10 GHz: {fits}/5 fit, at most {survivors}/5 counting only near tables. Stop at step 1.")


if __name__ == "__main__":
    main()
