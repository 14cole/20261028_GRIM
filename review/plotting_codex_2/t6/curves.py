"""Digitize only left panels of DOI 10.3390/s20216023 Figs. 12, 13.
Input files outside this repository. Persist only error summaries.
"""
from pathlib import Path
import csv
import hashlib
import sys

import numpy as np
from PIL import Image

OUT = Path(__file__).parent
SOURCE = Path(sys.argv[1])
FIGURES = [(12,60,975,"6a9b23c709bb1067f6b91856f1459db01145a2dd7dbc1bb83305ff786c2ce726"),
           (13,56,970,"230087dc89b0a63811399520842ce50c3e4c6d5b55bad45fe038060d8b0a608a")]


def extract(fig,top,bottom,digest):
    path = SOURCE / f"f{fig}.png"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    rgb = np.asarray(Image.open(path).convert("RGB"))
    r,g,b = np.moveaxis(rgb,2,0)
    colored = (b>180) & (g<90) & (r<170)
    # Black in the data region. Exclude the legend and borders.
    black = rgb.max(axis=2)<20
    rows = np.arange(278,800)
    theta = np.arange(96)*2*np.pi/96
    u,v = np.rint(13*np.cos(theta)).astype(int),np.rint(13*np.sin(theta)).astype(int)
    result=[]
    scale = 70/(bottom-top)
    # 121 tick positions spaced 0.1 degree. Each ring has diameter ~26 px.
    for idx,x in enumerate(np.linspace(208,1291,121)):
        i = round(x)
        expected = rows[black[rows,i]]
        if not len(expected):
            continue
        # Marker scoring uses the fraction of circumference in blue or purple.
        votes = colored[rows[:,None]+v,i+u].mean(axis=1)
        y = rows[votes.argmax()]
        rival = np.max(votes[abs(rows-y)>8])
        if votes.max()<.55 or rival>=votes.max()-.1:
            continue
        # Compare against the black line at the same abscissa. Vary x ±2
        # pixels on that line and vary marker center y ±3 px as sensitivity.
        s = np.median(expected)
        trace = rows[black[rows,i-2:i+3].any(axis=1)]
        sim = -(s-top)*scale
        meas = -(y-top)*scale
        lower = max(0,trace.min()-y-3,y-trace.max()-3)*scale
        result.append((idx/10-6,sim,meas,lower))
    return np.array(result).T


def run():
    out=[]
    for item in FIGURES:
        fig=item[0]
        az,a,b,lower = extract(*item)
        diff=abs(b-a)
        print(fig,len(a),az[diff>3],diff[diff>3],lower[lower>3])
        from GRIM_Backend.plotting.modes.compare_mode import rf_agreement_statistics
        rf = rf_agreement_statistics(az,10**(b/10),10**(a/10),period=360)
        np.testing.assert_allclose(rf.mae_db,np.mean(diff))
        np.testing.assert_allclose(rf.p95_db,np.quantile(diff,.95,method="inverted_cdf"))
        out.append([fig,len(a),sum(diff>1),sum(diff>3),sum(diff>=5),sum(lower>3),sum(lower>=5),
                    round(float(az[lower.argmax()]),1),round(float(lower.max()),2),
                    round(rf.score,2),round(rf.mae_db,2),round(rf.p95_db,2)])
    with (OUT/"curves.csv").open("w",newline="") as h:
        w=csv.writer(h,lineterminator="\n")
        w.writerow("figure,readable,n_gt1,n_gt3,n_ge5,sensitivity_gt3,sensitivity_ge5,worst_az_deg,worst_lower_db,rf_score,mae_db,p95_db".split(","))
        w.writerows(out)


if __name__=="__main__":
    run()
