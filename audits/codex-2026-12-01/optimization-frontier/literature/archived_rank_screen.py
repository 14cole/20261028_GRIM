"""Read only the shipping exhaustive forward-operator inventory in Claude d633b9e."""
from pathlib import Path
import argparse
import json
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("results",type=Path)
p.add_argument("--out",type=Path,default=Path("archive_ranks.json"))
args=p.parse_args()
records={}
for fixture,name in [('mixed12','e_ship'),('mixed24','b_shipping'),('plain','xx_plain_shipping'),('shells','xx_shells_shipping')]:
    job=json.loads((args.results/(name+'.json')).read_text())
    assembly=job['assemblies'][0]
    groups=assembly['exhaustive']['lists']
    stats=[]
    for i in [0,1]:
        retained=target_bytes=0; qualifying=0; shapes=[]; ranks=[]; dense_small=0; wide_far=0
        rowsizes=[]; widths=[]
        for row in groups:
            m,n=row['m'],row['w']; k=row['t'+str(i)]['rank']
            entries=m*n if k is None else (m+n)*k
            retained+=entries
            if k is not None:ranks.append(k)
            else:dense_small+=min(m,n)<256
            if min(m,n)>=256:
                wide_far+=1
                if k is None or k>=48:
                    qualifying+=1; target_bytes+=16*entries; shapes.append([m,n,k])
            rowsizes.append(m);widths.append(n)
        stat=dict(unknowns=assembly['unknowns'],lists=len(groups),already_low_rank=len(ranks),
                  low_rank_mean=float(np.mean(ranks)),low_rank_max=max(ranks),
                  wide_far=wide_far,wide_high_rank=qualifying,small_dense_far=dense_small,
                  measured_forward_bytes=assembly['far_bytes'][i]+assembly['near_bytes'][i],
                  screen_payload_bytes=target_bytes,screen_payload_fraction_measured_forward=target_bytes/(assembly['far_bytes'][i]+assembly['near_bytes'][i]),
                  shapes=shapes)
        stats.append(stat)
    records[fixture]=stats
    print(fixture,[(s['wide_far'],s['wide_high_rank'],round(s['screen_payload_fraction_measured_forward'],3),s['small_dense_far']) for s in stats])
args.out.write_text(json.dumps(records,indent=2)+'\n')
