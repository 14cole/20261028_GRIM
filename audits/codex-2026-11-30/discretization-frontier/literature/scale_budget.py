"""Count optimistic 2-D Yee resource requirements and homogeneous dispersion for a stated grid."""
import csv
import math
from pathlib import Path

from scipy.optimize import brentq


C = 299792458.
LENGTH = 20 * 0.3048
WIDTH = 0.3048
MARGIN = C / 2e9
SIDE_X, SIDE_Y = LENGTH + 2*MARGIN, WIDTH + 2*MARGIN
S = 1 / math.sqrt(2)
RESULTS = Path(__file__).resolve().parent / "results"


def dispersion(ppw, angle):
    theta = math.radians(angle)
    kh = 2*math.pi/ppw
    left = math.sin(S*kh/2)**2 / S**2
    def equation(q):
        return math.sin(q*math.cos(theta)/2)**2 + math.sin(q*math.sin(theta)/2)**2-left
    numerical = brentq(equation, 0, math.pi, xtol=1e-15)
    return numerical/kh - 1


def counts(h):
    nx, ny = math.ceil(SIDE_X/h), math.ceil(SIDE_Y/h)
    steps = math.ceil(LENGTH/(S*h))
    cells = nx*ny
    return dict(h_mm=h*1e3, nx=nx, ny=ny, cells=cells,
                three_f64_fields_gib=3*cells*8/2**30,
                dt_ps=S*h/C*1e12, one_L_over_c_steps=steps,
                two_pol_180_angle_direct_cell_steps=cells*steps*2*180)


if __name__ == '__main__':
    RESULTS.mkdir(exist_ok=True)
    recs = []
    for f in [2, 5, 10, 15, 18]:
        for ppw, index, feature_limit in [(20,1,None),(20,3,None),(20,3,0.1e-3)]:
            h = C/(f*1e9*ppw*index)
            if feature_limit:
                h = min(h, feature_limit)
            recs.append(dict(frequency_ghz=f,ppw_medium=ppw,index_assumed=index,
                             feature_limit_mm=feature_limit*1000 if feature_limit else None,**counts(h)))
    with (RESULTS/'box.csv').open('w',newline='') as out:
        writer = csv.DictWriter(out,fieldnames=list(recs[0]))
        writer.writeheader()
        writer.writerows(recs)
    with (RESULTS/'dispersion.csv').open('w',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['GHz','ppw_in_air','angle_deg','knum_over_k_minus_one','phase_error_deg_over_length'])
        for f in [2,5,15,18]:
            cycles = LENGTH*f*1e9/C
            for ppw in [12,20,40,80,160,320]:
                for angle in range(180):
                    rel = dispersion(ppw,angle)
                    writer.writerow([f,ppw,angle,rel,360*cycles*rel])
